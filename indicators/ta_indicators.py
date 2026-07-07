"""
indicators/ta_indicators.py

Calcula los indicadores tecnicos sobre un DataFrame OHLCV:
RSI, MACD, SMA/EMA, ATR, ADX, Bollinger Bands, Ichimoku, VWAP,
Volume Profile, Fibonacci y Supertrend.

Usa la libreria `ta` para los indicadores estandar; Supertrend, Volume
Profile y Fibonacci se implementan manualmente porque no forman parte
de esa libreria.
"""

import numpy as np
import pandas as pd
from ta.momentum import RSIIndicator
from ta.trend import MACD, SMAIndicator, EMAIndicator, ADXIndicator, IchimokuIndicator
from ta.volatility import AverageTrueRange, BollingerBands
from ta.volume import VolumeWeightedAveragePrice


def add_core_indicators(
    df: pd.DataFrame,
    rsi_period: int = 14,
    macd_fast: int = 12,
    macd_slow: int = 26,
    macd_signal: int = 9,
    sma_period: int = 50,
    ema_period: int = 20,
) -> pd.DataFrame:
    """RSI, MACD, SMA, EMA y media de volumen (indicadores de la v1)."""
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
    """
    VWAP "rolling" sobre una ventana (no se reinicia cada dia como el VWAP
    intradiario clasico de bolsa). Util como referencia de precio medio
    ponderado por volumen reciente.
    """
    out = df.copy()
    vwap = VolumeWeightedAveragePrice(
        high=out["high"], low=out["low"], close=out["close"], volume=out["volume"], window=period
    )
    out["vwap"] = vwap.volume_weighted_average_price()
    return out


def add_supertrend(df: pd.DataFrame, period: int = 10, multiplier: float = 3.0) -> pd.DataFrame:
    """
    Supertrend clasico basado en ATR. No forma parte de la libreria `ta`,
    se calcula manualmente:
      banda_superior = (high+low)/2 + multiplier * ATR
      banda_inferior = (high+low)/2 - multiplier * ATR
    """
    out = df.copy()
    atr = AverageTrueRange(high=out["high"], low=out["low"], close=out["close"], window=period).average_true_range()
    hl2 = (out["high"] + out["low"]) / 2

    upperband = hl2 + multiplier * atr
    lowerband = hl2 - multiplier * atr

    supertrend = pd.Series(index=out.index, dtype=float)
    direction = pd.Series(index=out.index, dtype=int)  # 1 = alcista, -1 = bajista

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
    """
    Calcula niveles de retroceso de Fibonacci entre el maximo y minimo de
    las ultimas `lookback` velas. Devuelve un diccionario {nivel: precio}.
    """
    window = df.tail(lookback)
    high = window["high"].max()
    low = window["low"].min()
    diff = high - low

    levels = {
        "0.0%": high,
        "23.6%": high - diff * 0.236,
        "38.2%": high - diff * 0.382,
        "50.0%": high - diff * 0.5,
        "61.8%": high - diff * 0.618,
        "78.6%": high - diff * 0.786,
        "100.0%": low,
    }
    return levels


def calculate_volume_profile(df: pd.DataFrame, bins: int = 24) -> pd.DataFrame:
    """
    Calcula un Volume Profile simple: distribuye el volumen total del
    periodo cargado en `bins` franjas de precio, para ver en que rangos
    se ha concentrado mas actividad.
    """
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


def add_all_indicators(df: pd.DataFrame, cfg) -> pd.DataFrame:
    """Aplica todos los indicadores usando los periodos de la configuracion."""
    out = add_core_indicators(
        df,
        rsi_period=cfg.rsi_period,
        sma_period=cfg.sma_period,
        ema_period=cfg.ema_period,
    )
    out = add_atr(out, period=cfg.atr_period)
    out = add_adx(out, period=cfg.adx_period)
    out = add_bollinger(out, period=cfg.bb_period, std=cfg.bb_std)
    out = add_ichimoku(out)
    out = add_vwap(out)
    out = add_supertrend(out, period=cfg.supertrend_period, multiplier=cfg.supertrend_multiplier)
    return out
