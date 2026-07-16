"""
app.py

Crypto Analyzer AI - punto de entrada. Orquesta las secciones de
ui/sections/*.py; la logica de negocio vive en sus modulos respectivos
(indicators/, strategies/, database/, export/, ai/, news/, alerts/,
education/, data/). Este archivo se mantiene deliberadamente delgado.

NUNCA ejecuta operaciones ni se conecta a ninguna cuenta de exchange.
Es una herramienta de estudio, analisis y backtesting.

Ejecutar con:
    streamlit run app.py
"""

import sys
from dataclasses import asdict
from pathlib import Path

import pandas as pd
import streamlit as st

sys.path.append(str(Path(__file__).resolve().parent))

from config import load_config, AppConfig
from data.fetcher import fetch_ohlcv_cached, cache_age_seconds
from indicators.ta_indicators import add_all_indicators, detect_support_resistance
from database.database import init_db
from ui.theme import inject_theme, chart_colors
from ui.charts import build_comparison_chart
from ui.sections.sidebar import render_sidebar
from ui.sections.dashboard import render_dashboard
from ui.sections.lab import render_lab
from ui.sections.report import render_report
from ui.sections.news_section import render_news
from ui.sections.rankings_section import render_rankings
from ui.sections.alerts_section import render_alerts
from logging_config import get_logger

logger = get_logger("app")

st.set_page_config(page_title="Crypto Analyzer AI", layout="wide", page_icon="📊")
init_db()
logger.info("Aplicacion iniciada")

if "cfg" not in st.session_state:
    st.session_state.cfg = load_config()
cfg: AppConfig = st.session_state.cfg

inject_theme(cfg.theme)
colors = chart_colors(cfg.theme)


@st.cache_data(show_spinner=False, ttl=300)
def cached_add_all_indicators(df: pd.DataFrame, cfg_dict: dict) -> pd.DataFrame:
    """Evita recalcular ~15 indicadores en cada interaccion si nada cambio."""
    cfg_for_calc = AppConfig(**{**asdict(AppConfig()), **cfg_dict})
    return add_all_indicators(df, cfg_for_calc)


@st.cache_data(show_spinner=False, ttl=300)
def cached_support_resistance(df: pd.DataFrame) -> dict:
    return detect_support_resistance(df)


selections = render_sidebar(cfg)
symbol = selections["symbol"]
timeframe = selections["timeframe"]
timeframe_label = selections["timeframe_label"]

st.title("📊 Crypto Analyzer AI")
st.caption(
    "Analisis tecnico, backtesting, IA interpretativa y noticias — nunca ejecuta operaciones "
    "ni se conecta a ninguna cuenta de exchange."
)

with st.spinner(f"Cargando {symbol} ({timeframe_label})..."):
    raw_df, error, from_cache = fetch_ohlcv_cached(
        symbol, timeframe, selections["limit"],
        ttl_seconds=cfg.cache_ttl_seconds, force_refresh=selections["force_refresh"],
    )

if error and raw_df is None:
    logger.error("Carga de datos fallida para %s (%s), la app se detiene en esta sesion: %s", symbol, timeframe, error)
    st.error(error)
    st.info("Comprueba tu conexion a internet. Esta app solo usa endpoints publicos de datos de mercado.")
    st.stop()
elif error:
    st.warning(error)

age = cache_age_seconds(symbol, timeframe, selections["limit"])
badge = "🟢 datos en vivo" if not from_cache else (f"🟡 en cache ({int(age)}s)" if age else "🟡 en cache")
st.markdown(f'<span class="mgp-badge">{badge}</span>', unsafe_allow_html=True)

df = cached_add_all_indicators(raw_df, asdict(cfg))
sr_levels = cached_support_resistance(df)

level = selections["experience_level"]
tab_labels = ["📊 Dashboard", "🧪 Laboratorio", "📋 Ficha completa"]
if level != "principiante":
    tab_labels += ["🏆 Rankings", "📰 Noticias", "🔔 Alertas"]

tabs = st.tabs(tab_labels)

with tabs[0]:
    signal_preview = None
    if selections.get("show_signals"):
        from strategies.strategies import STRATEGIES
        preview_strategy = st.selectbox("Estrategia a mostrar en el grafico", list(STRATEGIES.keys()), key="dashboard_signal_strategy")
        signal_preview = STRATEGIES[preview_strategy](df)
    render_dashboard(df, symbol, colors, selections, sr_levels, signal_to_plot=signal_preview)

    if selections.get("compare_symbols"):
        st.divider()
        st.subheader("🔀 Comparativa de activos")
        price_series = {symbol: df["close"]}
        for other_symbol in selections["compare_symbols"]:
            other_df, other_error, _ = fetch_ohlcv_cached(other_symbol, timeframe, selections["limit"], ttl_seconds=cfg.cache_ttl_seconds)
            if other_error and other_df is None:
                st.warning(f"No se pudo cargar {other_symbol}: {other_error}")
                continue
            price_series[other_symbol] = other_df["close"]
        st.plotly_chart(build_comparison_chart(price_series, colors), width="stretch")

with tabs[1]:
    render_lab(df, symbol, timeframe, timeframe_label, colors, cfg, level)

with tabs[2]:
    render_report(df, symbol, timeframe, colors, sr_levels)

if level != "principiante":
    with tabs[3]:
        render_rankings(colors, selections.get("exchange_id", "binance"))
    with tabs[4]:
        render_news(colors)
    with tabs[5]:
        render_alerts(df, symbol, sr_levels)
st.title("🚀 Crypto Analyzer")
st.caption("v1.1 Stable")