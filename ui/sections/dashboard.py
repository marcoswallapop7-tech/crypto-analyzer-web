"""
ui/sections/dashboard.py

Panel principal: tarjetas de metricas clave + grafico interactivo con
todos los overlays activados desde la barra lateral, adaptado al nivel
de experiencia (explicaciones visibles solo en modo Principiante).
"""

import streamlit as st

from indicators.ta_indicators import (
    calculate_fibonacci_levels, calculate_volume_profile, calculate_pivot_points,
)
from ui.charts import build_main_chart, build_volume_chart, build_volume_profile_chart, add_signal_markers
from education.content import get_explanation


def render_dashboard(df, symbol: str, colors: dict, selections: dict, sr_levels: dict, signal_to_plot=None):
    level = selections["experience_level"]

    last = df.iloc[-1]
    prev = df.iloc[-2]
    change_pct = (last["close"] - prev["close"]) / prev["close"] * 100

    cards = st.columns(5)
    cards[0].metric("Ultimo precio", f"{last['close']:,.2f}", f"{change_pct:+.2f}%")
    cards[1].metric("RSI", f"{last['rsi']:.1f}")
    cards[2].metric("ADX", f"{last['adx']:.1f}")
    cards[3].metric("ATR", f"{last['atr']:.2f}")
    cards[4].metric("Volatilidad (std %)", f"{df['close'].pct_change().std() * 100:.2f}%")

    if level == "principiante":
        with st.expander("ℹ️ ¿Qué significan estos indicadores?", expanded=False):
            st.markdown(f"**RSI** — {get_explanation('rsi', level)}")
            st.markdown(f"**MACD** — {get_explanation('macd', level)}")
            st.markdown(f"**ADX** — {get_explanation('adx', level)}")

    fib_levels = calculate_fibonacci_levels(df, lookback=min(100, len(df))) if selections.get("show_fibonacci") else None
    pivots = calculate_pivot_points(df) if selections.get("show_pivots") else None
    sr_for_chart = sr_levels if selections.get("show_support_resistance") else None

    fig = build_main_chart(
        df, colors,
        show_sma=selections["show_sma"], show_ema=selections["show_ema"],
        show_bollinger=selections["show_bollinger"], show_ichimoku=selections["show_ichimoku"],
        show_vwap=selections["show_vwap"], show_supertrend=selections["show_supertrend"],
        show_donchian=selections.get("show_donchian", False), show_keltner=selections.get("show_keltner", False),
        show_rsi=selections["show_rsi"], show_macd=selections["show_macd"], show_adx=selections["show_adx"],
        show_stoch_rsi=selections.get("show_stoch_rsi", False),
        fibonacci_levels=fib_levels, pivot_levels=pivots, support_resistance=sr_for_chart,
    )

    if selections.get("show_signals") and signal_to_plot is not None:
        fig = add_signal_markers(fig, df, signal_to_plot, colors)

    st.plotly_chart(fig, width="stretch", config={"scrollZoom": True})

    if level == "principiante" and selections.get("show_bollinger"):
        st.caption(f"📖 Bandas de Bollinger: {get_explanation('bollinger', level)}")

    vol_col, vp_col = (st.columns([2, 1]) if selections.get("show_volume_profile") else (st.container(), None))
    with vol_col:
        with st.expander("📶 Volumen", expanded=(level != "principiante")):
            st.plotly_chart(build_volume_chart(df, colors), width="stretch")

    if selections.get("show_volume_profile") and vp_col is not None:
        with vp_col:
            with st.expander("📊 Volume Profile", expanded=False):
                vp_df = calculate_volume_profile(df, bins=24)
                st.plotly_chart(build_volume_profile_chart(vp_df, colors), width="stretch")
