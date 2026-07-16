"""
strategies/strategies.py

Estrategias basadas en indicadores tecnicos. Cada estrategia recibe el
DataFrame ya enriquecido con indicadores y devuelve una columna 'signal'
con 1 (dentro del mercado) / 0 (fuera). Se usan UNICAMENTE dentro del
backtester sobre datos historicos: no generan ni ejecutan ninguna orden
real.

Nota de rendimiento (v3): las estrategias con estado (entra en X, sale
en Y) se vectorizan con la tecnica "entrada/salida + forward-fill" en
vez de bucles fila a fila en Python. Esto es varias veces mas rapido y
es imprescindible para el optimizador de parametros (strategies/optimizer.py),
que puede evaluar cientos de combinaciones.
"""

import numpy as np
import pandas as pd


def _stateful_signal(entry: pd.Series, exit_: pd.Series) -> pd.Series:
    """
    Construye una señal de posicion (0/1) a partir de condiciones de
    entrada y salida, de forma vectorizada.

    Equivalente a: "entra cuando `entry` es True y no estoy dentro; sale
    cuando `exit_` es True y estoy dentro", pero sin bucle Python.
    """
    raw = pd.Series(np.nan, index=entry.index)
    raw[entry] = 1.0
    raw[exit_] = 0.0
    return raw.ffill().fillna(0).astype(int)


def sma_crossover_strategy(df: pd.DataFrame, fast_col: str = "ema", slow_col: str = "sma") -> pd.Series:
    """Comprado cuando la media rapida (EMA) esta por encima de la lenta (SMA)."""
    return (df[fast_col] > df[slow_col]).astype(int)


def rsi_mean_reversion_strategy(df: pd.DataFrame, lower: int = 30, upper: int = 70) -> pd.Series:
    """Entra en sobreventa (RSI < lower), sale en sobrecompra (RSI > upper)."""
    valid = df["rsi"].notna()
    entry = valid & (df["rsi"] < lower)
    exit_ = valid & (df["rsi"] > upper)
    return _stateful_signal(entry, exit_)


def macd_trend_strategy(df: pd.DataFrame) -> pd.Series:
    """Comprado mientras la linea MACD este por encima de su señal."""
    return (df["macd"] > df["macd_signal"]).astype(int)


def bollinger_breakout_strategy(df: pd.DataFrame) -> pd.Series:
    """Entra cuando el precio rompe la banda superior (momentum), sale al volver a la media."""
    valid = df["bb_upper"].notna() & df["bb_mid"].notna()
    entry = valid & (df["close"] > df["bb_upper"])
    exit_ = valid & (df["close"] < df["bb_mid"])
    return _stateful_signal(entry, exit_)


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
    valid = df["vwap"].notna()
    lower_band = df["vwap"] * (1 - band_pct / 100)
    entry = valid & (df["close"] < lower_band)
    exit_ = valid & (df["close"] > df["vwap"])
    return _stateful_signal(entry, exit_)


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


def donchian_breakout_strategy(df: pd.DataFrame) -> pd.Series:
    """Comprado cuando el precio marca un nuevo maximo del canal de Donchian (ruptura alcista)."""
    valid = df["donchian_upper"].notna()
    return (valid & (df["close"] >= df["donchian_upper"])).astype(int)


def keltner_breakout_strategy(df: pd.DataFrame) -> pd.Series:
    """Entra cuando el precio rompe el canal de Keltner por arriba, sale al volver a la media."""
    valid = df["keltner_upper"].notna() & df["keltner_mid"].notna()
    entry = valid & (df["close"] > df["keltner_upper"])
    exit_ = valid & (df["close"] < df["keltner_mid"])
    return _stateful_signal(entry, exit_)


def stoch_rsi_strategy(df: pd.DataFrame, lower: int = 20, upper: int = 80) -> pd.Series:
    """Version del RSI estocastico: entra en sobreventa extrema, sale en sobrecompra extrema."""
    valid = df["stoch_rsi_k"].notna()
    entry = valid & (df["stoch_rsi_k"] < lower)
    exit_ = valid & (df["stoch_rsi_k"] > upper)
    return _stateful_signal(entry, exit_)


def mfi_strategy(df: pd.DataFrame, lower: int = 20, upper: int = 80) -> pd.Series:
    """Money Flow Index: entra en sobreventa de flujo de dinero, sale en sobrecompra."""
    valid = df["mfi"].notna()
    entry = valid & (df["mfi"] < lower)
    exit_ = valid & (df["mfi"] > upper)
    return _stateful_signal(entry, exit_)


def williams_r_strategy(df: pd.DataFrame, lower: int = -80, upper: int = -20) -> pd.Series:
    """Williams %R: entra en sobreventa, sale en sobrecompra."""
    valid = df["williams_r"].notna()
    entry = valid & (df["williams_r"] < lower)
    exit_ = valid & (df["williams_r"] > upper)
    return _stateful_signal(entry, exit_)


def obv_trend_strategy(df: pd.DataFrame, window: int = 20) -> pd.Series:
    """Comprado cuando el On Balance Volume esta en tendencia alcista (por encima de su media movil)."""
    obv_sma = df["obv"].rolling(window).mean()
    return (df["obv"] > obv_sma).astype(int)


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
    "Ruptura de Donchian": donchian_breakout_strategy,
    "Ruptura de Keltner": keltner_breakout_strategy,
    "Stochastic RSI": stoch_rsi_strategy,
    "Money Flow Index (MFI)": mfi_strategy,
    "Williams %R": williams_r_strategy,
    "Tendencia OBV": obv_trend_strategy,
}

# Estrategias y su rango de parametros optimizables (usado por
# strategies/optimizer.py). Solo se listan las que aceptan parametros.
OPTIMIZABLE_PARAMS = {
    "Reversion a la media (RSI)": {"lower": range(15, 40, 5), "upper": range(60, 85, 5)},
    "Reversion a VWAP": {"band_pct": [0.5, 1.0, 1.5, 2.0, 2.5, 3.0]},
    "Tendencia fuerte (ADX)": {"adx_threshold": range(15, 40, 5)},
    "Stochastic RSI": {"lower": range(10, 30, 5), "upper": range(70, 90, 5)},
    "Money Flow Index (MFI)": {"lower": range(10, 30, 5), "upper": range(70, 90, 5)},
    "Williams %R": {"lower": range(-90, -60, 10), "upper": range(-40, -10, 10)},
}
