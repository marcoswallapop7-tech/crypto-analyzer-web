"""
alerts/rules.py

Motor de alertas: evalua un conjunto de reglas configurables sobre un
DataFrame con indicadores y devuelve una lista de alertas activas
(informativas). No envia notificaciones externas por si mismo (eso se
conecta en la capa de UI) ni ejecuta ninguna accion.
"""

from dataclasses import dataclass

import pandas as pd

from logging_config import get_logger

logger = get_logger("alerts")


@dataclass
class Alert:
    rule: str
    level: str            # "info" | "warning"
    message: str
    value: float | None = None


@dataclass
class AlertConfig:
    """Umbrales configurables desde la interfaz para cada tipo de alerta."""
    rsi_overbought: float = 70
    rsi_oversold: float = 30
    enable_rsi: bool = True

    enable_macd_cross: bool = True

    enable_ma_cross: bool = True

    enable_support_resistance_break: bool = True
    sr_break_tolerance_pct: float = 0.3

    volume_spike_multiplier: float = 2.5
    enable_volume_spike: bool = True

    volatility_spike_multiplier: float = 2.0
    enable_volatility_spike: bool = True


def _crossed_up(series_a: pd.Series, series_b: pd.Series) -> bool:
    if len(series_a) < 2:
        return False
    return series_a.iloc[-2] <= series_b.iloc[-2] and series_a.iloc[-1] > series_b.iloc[-1]


def _crossed_down(series_a: pd.Series, series_b: pd.Series) -> bool:
    if len(series_a) < 2:
        return False
    return series_a.iloc[-2] >= series_b.iloc[-2] and series_a.iloc[-1] < series_b.iloc[-1]


def evaluate_alerts(
    df: pd.DataFrame,
    symbol: str,
    cfg: AlertConfig,
    resistances: list | None = None,
    supports: list | None = None,
) -> list[Alert]:
    """
    Evalua todas las reglas activas sobre la ultima vela disponible y
    devuelve la lista de alertas que se disparan ahora mismo.
    """
    alerts: list[Alert] = []
    if len(df) < 2:
        return alerts

    last = df.iloc[-1]

    # --- RSI ---
    if cfg.enable_rsi and "rsi" in df.columns and not pd.isna(last["rsi"]):
        if last["rsi"] >= cfg.rsi_overbought:
            alerts.append(Alert("RSI", "warning", f"{symbol}: RSI en sobrecompra ({last['rsi']:.1f} ≥ {cfg.rsi_overbought})", last["rsi"]))
        elif last["rsi"] <= cfg.rsi_oversold:
            alerts.append(Alert("RSI", "warning", f"{symbol}: RSI en sobreventa ({last['rsi']:.1f} ≤ {cfg.rsi_oversold})", last["rsi"]))

    # --- Cruce MACD ---
    if cfg.enable_macd_cross and "macd" in df.columns:
        if _crossed_up(df["macd"], df["macd_signal"]):
            alerts.append(Alert("MACD", "info", f"{symbol}: cruce alcista de MACD sobre su señal."))
        elif _crossed_down(df["macd"], df["macd_signal"]):
            alerts.append(Alert("MACD", "info", f"{symbol}: cruce bajista de MACD bajo su señal."))

    # --- Cruce de medias EMA/SMA ---
    if cfg.enable_ma_cross and "ema" in df.columns and "sma" in df.columns:
        if _crossed_up(df["ema"], df["sma"]):
            alerts.append(Alert("Cruce de medias", "info", f"{symbol}: la EMA ha cruzado por encima de la SMA (cruce dorado)."))
        elif _crossed_down(df["ema"], df["sma"]):
            alerts.append(Alert("Cruce de medias", "info", f"{symbol}: la EMA ha cruzado por debajo de la SMA (cruce de la muerte)."))

    # --- Ruptura de soporte/resistencia ---
    if cfg.enable_support_resistance_break:
        close = last["close"]
        prev_close = df["close"].iloc[-2]
        tol = cfg.sr_break_tolerance_pct / 100
        for r in (resistances or []):
            if prev_close <= r * (1 + tol) and close > r * (1 + tol):
                alerts.append(Alert("Ruptura de resistencia", "warning", f"{symbol}: el precio ha superado la resistencia en {r:.2f}."))
        for s in (supports or []):
            if prev_close >= s * (1 - tol) and close < s * (1 - tol):
                alerts.append(Alert("Ruptura de soporte", "warning", f"{symbol}: el precio ha perdido el soporte en {s:.2f}."))

    # --- Volumen anomalo ---
    if cfg.enable_volume_spike and "volume_sma" in df.columns and not pd.isna(last["volume_sma"]) and last["volume_sma"] > 0:
        ratio = last["volume"] / last["volume_sma"]
        if ratio >= cfg.volume_spike_multiplier:
            alerts.append(Alert("Volumen anómalo", "info", f"{symbol}: volumen {ratio:.1f}x por encima de su media reciente.", ratio))

    # --- Cambio fuerte de volatilidad (ATR actual vs su propia media) ---
    if cfg.enable_volatility_spike and "atr" in df.columns:
        atr_sma = df["atr"].rolling(20).mean()
        if len(atr_sma) > 20 and not pd.isna(atr_sma.iloc[-1]) and atr_sma.iloc[-1] > 0:
            ratio = last["atr"] / atr_sma.iloc[-1]
            if ratio >= cfg.volatility_spike_multiplier:
                alerts.append(Alert("Volatilidad anómala", "warning", f"{symbol}: volatilidad (ATR) {ratio:.1f}x por encima de lo habitual reciente.", ratio))

    if alerts:
        logger.info("%s alerta(s) disparada(s) para %s: %s", len(alerts), symbol, [a.rule for a in alerts])

    return alerts

    return alerts
