"""
indicators/ta_indicators.py

Calcula los indicadores tecnicos sobre un DataFrame OHLCV.

v1/v2: RSI, MACD, SMA/EMA, ATR, ADX, Bollinger, Ichimoku, VWAP,
Supertrend, Volume Profile, Fibonacci.

v3 añade: Donchian Channels, Keltner Channels, Stochastic RSI, OBV,
CMF, MFI, Williams %R, Pivot Points, soportes/resistencias automaticos,
y deteccion de tendencia/consolidacion/ruptura.

Los indicadores no estandar en la libreria `ta` (Supertrend, Donchian,
Pivot Points, S/R automaticos, deteccion de patrones) se implementan
manualmente.
"""

import numpy as np
import pandas as pd
from ta.momentum import RSIIndicator, StochRSIIndicator, WilliamsRIndicator
from ta.trend import MACD, SMAIndicator, EMAIndicator, ADXIndicator, IchimokuIndicator
from ta.volatility import AverageTrueRange, BollingerBands, KeltnerChannel, DonchianChannel
from ta.volume import VolumeWeightedAveragePrice, OnBalanceVolumeIndicator, ChaikinMoneyFlowIndicator, MFIIndicator


# ---------------------------------------------------------------
# Indicadores "core" (v1/v2)
# ---------------------------------------------------------------

def add_core_indicators(
    df: pd.DataFrame,
    rsi_period: int = 14,
    macd_fast: int = 12,
    macd_slow: int = 26,
    macd_signal: int = 9,
    sma_period: int = 50,
    ema_period: int = 20,
) -> pd.DataFrame:
    """RSI, MACD, SMA, EMA y media de volumen."""
    out = df.copy()

    out["rsi"] = RSIIndicator(close=out["close"], window=rsi_period).rsi()

    macd = MACD(close=out["close"], window_fast=macd_fast, window_slow=macd_slow, window_sign=macd_signal)
    out["macd"] = macd.macd()
    out["macd_signal"] = macd.macd_signal()
    out["macd_hist"] = macd.macd_diff()

    out["sma"] = SMAIndicator(close=out["close"], window=sma_period).sma_indicator()
    out["ema"] = EMAIndicator(close=out["close"], window=ema_period).ema_indicator()
    out["volume_sma"] = out["volume"].rolling(window=20).mean()

    return out


def add_atr(df: pd.DataFrame, period: int = 14) -> pd.DataFrame:
    out = df.copy()
    atr = AverageTrueRange(high=out["high"], low=out["low"], close=out["close"], window=period)
    out["atr"] = atr.average_true_range()
    return out


def add_adx(df: pd.DataFrame, period: int = 14) -> pd.DataFrame:
    out = df.copy()
    adx = ADXIndicator(high=out["high"], low=out["low"], close=out["close"], window=period)
    out["adx"] = adx.adx()
    out["adx_pos"] = adx.adx_pos()
    out["adx_neg"] = adx.adx_neg()
    return out


def add_bollinger(df: pd.DataFrame, period: int = 20, std: float = 2.0) -> pd.DataFrame:
    out = df.copy()
    bb = BollingerBands(close=out["close"], window=period, window_dev=std)
    out["bb_upper"] = bb.bollinger_hband()
    out["bb_lower"] = bb.bollinger_lband()
    out["bb_mid"] = bb.bollinger_mavg()
    out["bb_width"] = (out["bb_upper"] - out["bb_lower"]) / out["bb_mid"]
    return out


def add_ichimoku(df: pd.DataFrame, window1: int = 9, window2: int = 26, window3: int = 52) -> pd.DataFrame:
    out = df.copy()
    ichi = IchimokuIndicator(high=out["high"], low=out["low"], window1=window1, window2=window2, window3=window3)
    out["ichimoku_a"] = ichi.ichimoku_a()
    out["ichimoku_b"] = ichi.ichimoku_b()
    out["ichimoku_base"] = ichi.ichimoku_base_line()
    out["ichimoku_conversion"] = ichi.ichimoku_conversion_line()
    return out


def add_vwap(df: pd.DataFrame, period: int = 14) -> pd.DataFrame:
    """VWAP "rolling" sobre una ventana (no se reinicia cada dia)."""
    out = df.copy()
    vwap = VolumeWeightedAveragePrice(
        high=out["high"], low=out["low"], close=out["close"], volume=out["volume"], window=period
    )
    out["vwap"] = vwap.volume_weighted_average_price()
    return out


def add_supertrend(df: pd.DataFrame, period: int = 10, multiplier: float = 3.0) -> pd.DataFrame:
    """Supertrend clasico basado en ATR (no forma parte de la libreria `ta`)."""
    out = df.copy()
    atr = AverageTrueRange(high=out["high"], low=out["low"], close=out["close"], window=period).average_true_range()
    hl2 = (out["high"] + out["low"]) / 2

    upperband = hl2 + multiplier * atr
    lowerband = hl2 - multiplier * atr

    supertrend = pd.Series(index=out.index, dtype=float)
    direction = pd.Series(index=out.index, dtype=int)

    for i in range(len(out)):
        if i == 0 or pd.isna(atr.iloc[i]):
            supertrend.iloc[i] = upperband.iloc[i]
            direction.iloc[i] = 1
            continue

        prev_supertrend = supertrend.iloc[i - 1]
        close = out["close"].iloc[i]
        prev_close = out["close"].iloc[i - 1]

        curr_upper = upperband.iloc[i] if (upperband.iloc[i] < prev_supertrend or prev_close > prev_supertrend) else prev_supertrend
        curr_lower = lowerband.iloc[i] if (lowerband.iloc[i] > prev_supertrend or prev_close < prev_supertrend) else prev_supertrend

        if prev_supertrend == upperband.iloc[i - 1] and close <= curr_upper:
            supertrend.iloc[i] = curr_upper
            direction.iloc[i] = -1
        elif prev_supertrend == upperband.iloc[i - 1] and close > curr_upper:
            supertrend.iloc[i] = curr_lower
            direction.iloc[i] = 1
        elif prev_supertrend == lowerband.iloc[i - 1] and close >= curr_lower:
            supertrend.iloc[i] = curr_lower
            direction.iloc[i] = 1
        else:
            supertrend.iloc[i] = curr_upper
            direction.iloc[i] = -1

    out["supertrend"] = supertrend
    out["supertrend_direction"] = direction
    return out


def calculate_fibonacci_levels(df: pd.DataFrame, lookback: int = 100) -> dict:
    """Niveles de retroceso de Fibonacci entre el maximo y minimo de las ultimas `lookback` velas."""
    window = df.tail(lookback)
    high = window["high"].max()
    low = window["low"].min()
    diff = high - low
    return {
        "0.0%": high,
        "23.6%": high - diff * 0.236,
        "38.2%": high - diff * 0.382,
        "50.0%": high - diff * 0.5,
        "61.8%": high - diff * 0.618,
        "78.6%": high - diff * 0.786,
        "100.0%": low,
    }


def calculate_volume_profile(df: pd.DataFrame, bins: int = 24) -> pd.DataFrame:
    """Distribuye el volumen del periodo cargado en `bins` franjas de precio."""
    price_min = df["low"].min()
    price_max = df["high"].max()
    edges = np.linspace(price_min, price_max, bins + 1)

    volume_per_bin = np.zeros(bins)
    typical_price = (df["high"] + df["low"] + df["close"]) / 3

    bin_indices = np.clip(np.digitize(typical_price, edges) - 1, 0, bins - 1)
    for idx, vol in zip(bin_indices, df["volume"]):
        volume_per_bin[idx] += vol

    bin_centers = (edges[:-1] + edges[1:]) / 2
    return pd.DataFrame({"price": bin_centers, "volume": volume_per_bin})


# ---------------------------------------------------------------
# Indicadores nuevos (v3)
# ---------------------------------------------------------------

def add_donchian(df: pd.DataFrame, period: int = 20) -> pd.DataFrame:
    out = df.copy()
    dc = DonchianChannel(high=out["high"], low=out["low"], close=out["close"], window=period)
    out["donchian_upper"] = dc.donchian_channel_hband()
    out["donchian_lower"] = dc.donchian_channel_lband()
    out["donchian_mid"] = dc.donchian_channel_mband()
    return out


def add_keltner(df: pd.DataFrame, period: int = 20, atr_mult: float = 2.0) -> pd.DataFrame:
    out = df.copy()
    kc = KeltnerChannel(high=out["high"], low=out["low"], close=out["close"], window=period, window_atr=period)
    out["keltner_upper"] = kc.keltner_channel_hband()
    out["keltner_lower"] = kc.keltner_channel_lband()
    out["keltner_mid"] = kc.keltner_channel_mband()
    return out


def add_stoch_rsi(df: pd.DataFrame, period: int = 14, smooth1: int = 3, smooth2: int = 3) -> pd.DataFrame:
    out = df.copy()
    stoch = StochRSIIndicator(close=out["close"], window=period, smooth1=smooth1, smooth2=smooth2)
    out["stoch_rsi_k"] = stoch.stochrsi_k() * 100
    out["stoch_rsi_d"] = stoch.stochrsi_d() * 100
    return out


def add_obv(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    out["obv"] = OnBalanceVolumeIndicator(close=out["close"], volume=out["volume"]).on_balance_volume()
    return out


def add_cmf(df: pd.DataFrame, period: int = 20) -> pd.DataFrame:
    out = df.copy()
    cmf = ChaikinMoneyFlowIndicator(high=out["high"], low=out["low"], close=out["close"], volume=out["volume"], window=period)
    out["cmf"] = cmf.chaikin_money_flow()
    return out


def add_mfi(df: pd.DataFrame, period: int = 14) -> pd.DataFrame:
    out = df.copy()
    mfi = MFIIndicator(high=out["high"], low=out["low"], close=out["close"], volume=out["volume"], window=period)
    out["mfi"] = mfi.money_flow_index()
    return out


def add_williams_r(df: pd.DataFrame, period: int = 14) -> pd.DataFrame:
    out = df.copy()
    wr = WilliamsRIndicator(high=out["high"], low=out["low"], close=out["close"], lbp=period)
    out["williams_r"] = wr.williams_r()
    return out


def calculate_pivot_points(df: pd.DataFrame) -> dict:
    """
    Pivot Points clasicos calculados sobre la ultima vela cerrada
    (metodo estandar: P, S1-S3, R1-R3).
    """
    last = df.iloc[-2] if len(df) > 1 else df.iloc[-1]  # ultima vela completa
    high, low, close = last["high"], last["low"], last["close"]
    pivot = (high + low + close) / 3

    r1 = 2 * pivot - low
    s1 = 2 * pivot - high
    r2 = pivot + (high - low)
    s2 = pivot - (high - low)
    r3 = high + 2 * (pivot - low)
    s3 = low - 2 * (high - pivot)

    return {
        "R3": r3, "R2": r2, "R1": r1,
        "Pivot": pivot,
        "S1": s1, "S2": s2, "S3": s3,
    }


def detect_support_resistance(df: pd.DataFrame, lookback: int = 100, window: int = 5, tolerance_pct: float = 0.5) -> dict:
    """
    Deteccion automatica de soportes/resistencias: busca maximos y minimos
    locales (pivotes de `window` velas a cada lado) en las ultimas
    `lookback` velas, y agrupa los que estan muy cerca entre si
    (dentro de `tolerance_pct`) para quedarse con los niveles mas relevantes.
    """
    data = df.tail(lookback).reset_index(drop=True)
    highs, lows = data["high"], data["low"]

    resistance_points, support_points = [], []
    for i in range(window, len(data) - window):
        local_high = highs.iloc[i - window:i + window + 1]
        local_low = lows.iloc[i - window:i + window + 1]
        if highs.iloc[i] == local_high.max():
            resistance_points.append(highs.iloc[i])
        if lows.iloc[i] == local_low.min():
            support_points.append(lows.iloc[i])

    def _cluster(points: list, tolerance_pct: float) -> list:
        if not points:
            return []
        points = sorted(points)
        clusters = [[points[0]]]
        for p in points[1:]:
            if abs(p - clusters[-1][-1]) / clusters[-1][-1] * 100 <= tolerance_pct:
                clusters[-1].append(p)
            else:
                clusters.append([p])
        return [float(np.mean(c)) for c in clusters]

    return {
        "resistances": sorted(_cluster(resistance_points, tolerance_pct), reverse=True)[:5],
        "supports": sorted(_cluster(support_points, tolerance_pct), reverse=True)[:5],
    }


def detect_market_state(df: pd.DataFrame, adx_threshold: float = 20, bb_width_percentile: float = 30) -> dict:
    """
    Clasificacion descriptiva y basada en reglas (no una prediccion) del
    estado reciente del mercado: tendencia / consolidacion / posible
    ruptura, a partir de indicadores ya calculados (ADX, ancho de
    Bollinger, distancia a maximos/minimos recientes).
    """
    last = df.iloc[-1]
    adx = last.get("adx", np.nan)
    bb_width = df["bb_width"].dropna()

    is_trending = bool(adx is not np.nan and not pd.isna(adx) and adx > adx_threshold)

    is_consolidating = False
    if len(bb_width) > 20:
        current_width = bb_width.iloc[-1]
        width_percentile = (bb_width < current_width).mean() * 100
        is_consolidating = width_percentile < bb_width_percentile

    recent_high = df["high"].tail(20).max()
    recent_low = df["low"].tail(20).min()
    close = last["close"]
    near_high = close >= recent_high * 0.995
    near_low = close <= recent_low * 1.005

    possible_breakout_up = bool(is_consolidating and near_high)
    possible_breakout_down = bool(is_consolidating and near_low)

    if is_trending and last.get("ema", 0) > last.get("sma", 0):
        trend_label = "Tendencia alcista"
    elif is_trending:
        trend_label = "Tendencia bajista"
    elif is_consolidating:
        trend_label = "Consolidacion / rango lateral"
    else:
        trend_label = "Sin tendencia clara"

    return {
        "trend_label": trend_label,
        "is_trending": is_trending,
        "is_consolidating": is_consolidating,
        "possible_breakout_up": possible_breakout_up,
        "possible_breakout_down": possible_breakout_down,
        "adx_value": float(adx) if adx is not None and not pd.isna(adx) else None,
    }


def add_all_indicators(df: pd.DataFrame, cfg) -> pd.DataFrame:
    """Aplica todos los indicadores usando los periodos de la configuracion."""
    out = add_core_indicators(df, rsi_period=cfg.rsi_period, sma_period=cfg.sma_period, ema_period=cfg.ema_period)
    out = add_atr(out, period=cfg.atr_period)
    out = add_adx(out, period=cfg.adx_period)
    out = add_bollinger(out, period=cfg.bb_period, std=cfg.bb_std)
    out = add_ichimoku(out)
    out = add_vwap(out)
    out = add_supertrend(out, period=cfg.supertrend_period, multiplier=cfg.supertrend_multiplier)
    out = add_donchian(out, period=getattr(cfg, "donchian_period", 20))
    out = add_keltner(out, period=getattr(cfg, "keltner_period", 20))
    out = add_stoch_rsi(out, period=cfg.rsi_period)
    out = add_obv(out)
    out = add_cmf(out, period=getattr(cfg, "cmf_period", 20))
    out = add_mfi(out, period=getattr(cfg, "mfi_period", 14))
    out = add_williams_r(out, period=getattr(cfg, "williams_r_period", 14))
    return out
