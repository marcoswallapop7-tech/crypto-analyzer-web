"""
backtest/strategies.py

Estrategias de ejemplo basadas en indicadores tecnicos. Cada estrategia
recibe el DataFrame ya enriquecido con indicadores y devuelve una
columna 'signal' con 1 (dentro del mercado) / 0 (fuera). Se usan
UNICAMENTE dentro del backtester sobre datos historicos: no generan ni
ejecutan ninguna orden real.
"""

import pandas as pd


def sma_crossover_strategy(df: pd.DataFrame, fast_col: str = "ema", slow_col: str = "sma") -> pd.Series:
    """Comprado cuando la media rapida (EMA) esta por encima de la lenta (SMA)."""
    return (df[fast_col] > df[slow_col]).astype(int)


def rsi_mean_reversion_strategy(df: pd.DataFrame, lower: int = 30, upper: int = 70) -> pd.Series:
    """Entra en sobreventa (RSI < lower), sale en sobrecompra (RSI > upper)."""
    signal = pd.Series(0, index=df.index)
    in_position = False
    for i in range(len(df)):
        rsi = df["rsi"].iloc[i]
        if pd.isna(rsi):
            signal.iloc[i] = 0
            continue
        if not in_position and rsi < lower:
            in_position = True
        elif in_position and rsi > upper:
            in_position = False
        signal.iloc[i] = 1 if in_position else 0
    return signal


def macd_trend_strategy(df: pd.DataFrame) -> pd.Series:
    """Comprado mientras la linea MACD este por encima de su señal."""
    return (df["macd"] > df["macd_signal"]).astype(int)


def bollinger_breakout_strategy(df: pd.DataFrame) -> pd.Series:
    """Entra cuando el precio rompe la banda superior (momentum), sale al volver a la media."""
    signal = pd.Series(0, index=df.index)
    in_position = False
    for i in range(len(df)):
        close = df["close"].iloc[i]
        upper = df["bb_upper"].iloc[i]
        mid = df["bb_mid"].iloc[i]
        if pd.isna(upper) or pd.isna(mid):
            signal.iloc[i] = 0
            continue
        if not in_position and close > upper:
            in_position = True
        elif in_position and close < mid:
            in_position = False
        signal.iloc[i] = 1 if in_position else 0
    return signal


def adx_trend_strength_strategy(df: pd.DataFrame, adx_threshold: int = 25) -> pd.Series:
    """Solo sigue la tendencia (EMA>SMA) cuando el ADX confirma que hay tendencia fuerte."""
    trend_up = df["ema"] > df["sma"]
    strong_trend = df["adx"] > adx_threshold
    return (trend_up & strong_trend).astype(int)


def supertrend_strategy(df: pd.DataFrame) -> pd.Series:
    """Comprado mientras el Supertrend este en direccion alcista."""
    return (df["supertrend_direction"] == 1).astype(int)


def ichimoku_cloud_strategy(df: pd.DataFrame) -> pd.Series:
    """Comprado cuando el precio esta por encima de la nube de Ichimoku."""
    cloud_top = df[["ichimoku_a", "ichimoku_b"]].max(axis=1)
    return (df["close"] > cloud_top).astype(int)


def vwap_reversion_strategy(df: pd.DataFrame, band_pct: float = 1.5) -> pd.Series:
    """Entra cuando el precio cae bastante por debajo del VWAP, sale al recuperarlo."""
    signal = pd.Series(0, index=df.index)
    in_position = False
    for i in range(len(df)):
        close = df["close"].iloc[i]
        vwap = df["vwap"].iloc[i]
        if pd.isna(vwap):
            signal.iloc[i] = 0
            continue
        lower_band = vwap * (1 - band_pct / 100)
        if not in_position and close < lower_band:
            in_position = True
        elif in_position and close > vwap:
            in_position = False
        signal.iloc[i] = 1 if in_position else 0
    return signal


def confluence_strategy(df: pd.DataFrame) -> pd.Series:
    """
    Combina 3 señales de tendencia (EMA/SMA, MACD, Supertrend): solo entra
    cuando al menos 2 de las 3 coinciden en alcista (voto por mayoria).
    """
    s1 = (df["ema"] > df["sma"]).astype(int)
    s2 = (df["macd"] > df["macd_signal"]).astype(int)
    s3 = (df["supertrend_direction"] == 1).astype(int)
    votes = s1 + s2 + s3
    return (votes >= 2).astype(int)


STRATEGIES = {
    "Cruce de medias (EMA/SMA)": sma_crossover_strategy,
    "Reversion a la media (RSI)": rsi_mean_reversion_strategy,
    "Tendencia (MACD)": macd_trend_strategy,
    "Ruptura de Bollinger": bollinger_breakout_strategy,
    "Tendencia fuerte (ADX)": adx_trend_strength_strategy,
    "Supertrend": supertrend_strategy,
    "Nube de Ichimoku": ichimoku_cloud_strategy,
    "Reversion a VWAP": vwap_reversion_strategy,
    "Confluencia (voto mayoritario)": confluence_strategy,
}
