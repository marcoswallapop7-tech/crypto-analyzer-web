"""
ui/sections/alerts_section.py

Configuracion de umbrales de alertas y visualizacion de las alertas
activas ahora mismo para el activo cargado. Puramente informativo: no
envia notificaciones externas por si mismo ni ejecuta nada.
"""

import streamlit as st

from alerts.rules import evaluate_alerts, AlertConfig


def render_alerts(df, symbol: str, sr_levels: dict):
    st.header("🔔 Alertas")
    st.caption("Alertas informativas basadas en indicadores y niveles tecnicos. No envian ordenes ni ejecutan nada.")

    with st.expander("⚙️ Configurar umbrales", expanded=False):
        c1, c2 = st.columns(2)
        with c1:
            enable_rsi = st.checkbox("RSI", value=True)
            rsi_overbought = st.slider("RSI sobrecompra", 60, 90, 70)
            rsi_oversold = st.slider("RSI sobreventa", 10, 40, 30)
            enable_macd = st.checkbox("Cruce de MACD", value=True)
            enable_ma = st.checkbox("Cruce de medias", value=True)
        with c2:
            enable_sr = st.checkbox("Ruptura de soporte/resistencia", value=True)
            enable_volume = st.checkbox("Volumen anomalo", value=True)
            volume_mult = st.slider("Multiplicador de volumen", 1.5, 5.0, 2.5, 0.5)
            enable_volatility = st.checkbox("Cambios de volatilidad", value=True)
            volatility_mult = st.slider("Multiplicador de volatilidad (ATR)", 1.2, 4.0, 2.0, 0.2)

    cfg = AlertConfig(
        rsi_overbought=rsi_overbought, rsi_oversold=rsi_oversold, enable_rsi=enable_rsi,
        enable_macd_cross=enable_macd, enable_ma_cross=enable_ma,
        enable_support_resistance_break=enable_sr,
        volume_spike_multiplier=volume_mult, enable_volume_spike=enable_volume,
        volatility_spike_multiplier=volatility_mult, enable_volatility_spike=enable_volatility,
    )

    alerts = evaluate_alerts(df, symbol, cfg, resistances=sr_levels.get("resistances"), supports=sr_levels.get("supports"))

    st.markdown(f"##### {len(alerts)} alerta(s) activa(s) para {symbol} ahora mismo")
    if not alerts:
        st.success("No hay alertas activas con la configuracion actual.")
    for a in alerts:
        (st.warning if a.level == "warning" else st.info)(f"**{a.rule}** — {a.message}")
