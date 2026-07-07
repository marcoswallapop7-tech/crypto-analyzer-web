"""
app.py

Crypto Analyzer v2 - dashboard de analisis y backtesting.

- Descarga datos publicos de mercado (solo lectura, sin cuenta ni API keys)
- Indicadores tecnicos: RSI, MACD, SMA/EMA, ATR, ADX, Bollinger, Ichimoku,
  VWAP, Volume Profile, Fibonacci y Supertrend
- Comparacion de varios activos a la vez
- Backtesting con 9 estrategias de ejemplo y estadisticas completas
  (Sharpe, Sortino, Calmar, CAGR, Expectancy, Profit Factor, Drawdown)
- Exportacion a CSV, Excel y PDF
- Historial persistente en SQLite
- Configuracion editable desde la interfaz (sin tocar codigo)
- Modo oscuro / claro

Esta aplicacion NUNCA ejecuta operaciones ni se conecta a ninguna cuenta
de exchange. Es una herramienta de estudio y comparacion.

Ejecutar con:
    streamlit run app.py
"""

import sys
from dataclasses import asdict
from pathlib import Path

import pandas as pd
import streamlit as st

sys.path.append(str(Path(__file__).resolve().parent))

from config import load_config, save_config, AppConfig, TIMEFRAMES
from data.fetcher import AVAILABLE_SYMBOLS, fetch_ohlcv_cached, cache_age_seconds
from indicators.ta_indicators import add_all_indicators, calculate_fibonacci_levels, calculate_volume_profile
from backtest.strategies import STRATEGIES
from backtest.engine import run_backtest
from db.database import init_db, save_backtest_result, load_all_backtests, delete_backtest, clear_all_backtests
from export.exporters import export_to_csv, export_to_excel, export_to_pdf
from ui.theme import inject_theme, chart_colors
from ui.charts import (
    build_main_chart, build_volume_chart, build_volume_profile_chart,
    build_comparison_chart, build_equity_chart,
)


@st.cache_data(show_spinner=False, ttl=300)
def cached_add_all_indicators(df: pd.DataFrame, cfg_dict: dict) -> pd.DataFrame:
    """
    Envoltorio cacheado sobre add_all_indicators: recalcular ~10 indicadores
    en cada interaccion del usuario (cada vez que mueve un checkbox) es
    trabajo repetido e innecesario mientras los datos y la configuracion
    no cambien. Se pasa cfg_dict (en vez del dataclass) porque st.cache_data
    hashea mejor tipos simples (dict) que instancias de clases propias.
    """
    cfg_for_calc = AppConfig(**{**asdict(AppConfig()), **cfg_dict})
    return add_all_indicators(df, cfg_for_calc)

st.set_page_config(page_title="Crypto Analyzer", layout="wide", page_icon="📊")

init_db()

if "cfg" not in st.session_state:
    st.session_state.cfg = load_config()
cfg: AppConfig = st.session_state.cfg

inject_theme(cfg.theme)
colors = chart_colors(cfg.theme)

# ---------------------------------------------------------------
# Sidebar
# ---------------------------------------------------------------
st.sidebar.markdown("### 📊 Crypto Analyzer")
st.sidebar.caption("Analisis y backtesting historico. Nunca ejecuta operaciones reales.")

tab_datos, tab_indicadores, tab_config = st.sidebar.tabs(["Datos", "Indicadores", "⚙️ Config"])

with tab_datos:
    symbol = st.selectbox("Criptomoneda", AVAILABLE_SYMBOLS, index=AVAILABLE_SYMBOLS.index(cfg.default_symbol) if cfg.default_symbol in AVAILABLE_SYMBOLS else 0)
    timeframe_label = st.selectbox("Temporalidad", list(TIMEFRAMES.keys()), index=list(TIMEFRAMES.keys()).index(cfg.default_timeframe_label) if cfg.default_timeframe_label in TIMEFRAMES else 4)
    timeframe = TIMEFRAMES[timeframe_label]
    limit = st.slider("Nº de velas historicas", min_value=100, max_value=1000, value=cfg.candle_limit, step=50)
    force_refresh = st.button("🔄 Forzar actualizacion", use_container_width=True)

    compare_symbols = st.multiselect(
        "Comparar con otros activos (opcional)",
        [s for s in AVAILABLE_SYMBOLS if s != symbol],
        default=[],
        help="Selecciona hasta 5 activos adicionales para comparar su rendimiento normalizado.",
    )

with tab_indicadores:
    show_sma = st.checkbox("SMA", value=True)
    show_ema = st.checkbox("EMA", value=True)
    show_bollinger = st.checkbox("Bollinger Bands", value=False)
    show_ichimoku = st.checkbox("Ichimoku", value=False)
    show_vwap = st.checkbox("VWAP", value=False)
    show_supertrend = st.checkbox("Supertrend", value=False)
    show_fibonacci = st.checkbox("Niveles de Fibonacci", value=False)
    st.markdown("---")
    show_rsi = st.checkbox("Panel RSI", value=True)
    show_macd = st.checkbox("Panel MACD", value=True)
    show_adx = st.checkbox("Panel ADX", value=False)
    show_volume_profile = st.checkbox("Volume Profile", value=False)

with tab_config:
    st.caption("Se guarda en `user_config.json`, sin tocar codigo.")
    new_theme = st.radio("Tema", ["dark", "light"], index=0 if cfg.theme == "dark" else 1, horizontal=True)
    rsi_period = st.number_input("Periodo RSI", 2, 50, cfg.rsi_period)
    sma_period = st.number_input("Periodo SMA", 5, 200, cfg.sma_period)
    ema_period = st.number_input("Periodo EMA", 2, 100, cfg.ema_period)
    atr_period = st.number_input("Periodo ATR", 2, 50, cfg.atr_period)
    adx_period = st.number_input("Periodo ADX", 2, 50, cfg.adx_period)
    bb_period = st.number_input("Periodo Bollinger", 5, 50, cfg.bb_period)
    bb_std = st.number_input("Desviaciones Bollinger", 1.0, 4.0, cfg.bb_std, step=0.5)
    st_period = st.number_input("Periodo Supertrend", 2, 50, cfg.supertrend_period)
    st_mult = st.number_input("Multiplicador Supertrend", 1.0, 6.0, cfg.supertrend_multiplier, step=0.5)
    fee_pct = st.number_input("Comision por operacion (%)", 0.0, 2.0, cfg.fee_pct, step=0.05)
    initial_capital = st.number_input("Capital inicial simulado", 100.0, 1_000_000.0, cfg.initial_capital, step=100.0)
    cache_ttl = st.number_input("Frescura de datos antes de re-descargar (segundos)", 10, 3600, cfg.cache_ttl_seconds, step=10)

    if st.button("💾 Guardar configuracion", use_container_width=True):
        new_cfg = AppConfig(
            theme=new_theme, default_symbol=symbol, default_timeframe_label=timeframe_label,
            candle_limit=limit, cache_ttl_seconds=cache_ttl, rsi_period=rsi_period,
            sma_period=sma_period, ema_period=ema_period, atr_period=atr_period,
            adx_period=adx_period, bb_period=bb_period, bb_std=bb_std,
            supertrend_period=st_period, supertrend_multiplier=st_mult,
            fee_pct=fee_pct, initial_capital=initial_capital, watchlist=cfg.watchlist,
        )
        save_config(new_cfg)
        st.session_state.cfg = new_cfg
        st.success("Configuracion guardada. Recarga la pagina para aplicar el tema.")

# ---------------------------------------------------------------
# Cabecera + estado de datos
# ---------------------------------------------------------------
st.title("📊 Crypto Analyzer")
st.caption(
    "Datos de mercado, indicadores tecnicos y backtesting historico. "
    "Solo lectura de datos publicos — nunca ejecuta operaciones ni se conecta a ninguna cuenta de exchange."
)

with st.spinner(f"Cargando {symbol} ({timeframe_label})..."):
    raw_df, error, from_cache = fetch_ohlcv_cached(
        symbol, timeframe, limit, ttl_seconds=cfg.cache_ttl_seconds, force_refresh=force_refresh
    )

if error and raw_df is None:
    st.error(error)
    st.info("Comprueba tu conexion a internet. Esta app solo usa el endpoint publico de datos de mercado de Binance.")
    st.stop()
elif error:
    st.warning(error)

age = cache_age_seconds(symbol, timeframe, limit)
badge = "🟢 datos en vivo" if not from_cache else f"🟡 en cache ({int(age)}s)" if age else "🟡 en cache"
st.markdown(f'<span class="mgp-badge">{badge}</span>', unsafe_allow_html=True)

df = cached_add_all_indicators(raw_df, asdict(cfg))

last_close = df["close"].iloc[-1]
prev_close = df["close"].iloc[-2]
change_pct = (last_close - prev_close) / prev_close * 100

col1, col2, col3, col4, col5 = st.columns(5)
col1.metric("Ultimo precio", f"{last_close:,.2f}", f"{change_pct:+.2f}%")
col2.metric("RSI", f"{df['rsi'].iloc[-1]:.1f}")
col3.metric("ADX", f"{df['adx'].iloc[-1]:.1f}")
col4.metric("ATR", f"{df['atr'].iloc[-1]:.2f}")
col5.metric("Volatilidad (std retornos %)", f"{df['close'].pct_change().std() * 100:.2f}%")

# ---------------------------------------------------------------
# Grafico principal
# ---------------------------------------------------------------
fib_levels = calculate_fibonacci_levels(df, lookback=min(100, len(df))) if show_fibonacci else None

fig = build_main_chart(
    df, colors,
    show_sma=show_sma, show_ema=show_ema, show_bollinger=show_bollinger,
    show_ichimoku=show_ichimoku, show_vwap=show_vwap, show_supertrend=show_supertrend,
    show_rsi=show_rsi, show_macd=show_macd, show_adx=show_adx,
    fibonacci_levels=fib_levels,
)
st.plotly_chart(fig, use_container_width=True)

col_vol, col_vp = st.columns([2, 1]) if show_volume_profile else (st.container(), None)
with col_vol:
    with st.expander("📶 Volumen", expanded=False):
        st.plotly_chart(build_volume_chart(df, colors), use_container_width=True)

if show_volume_profile and col_vp is not None:
    with col_vp:
        with st.expander("📊 Volume Profile", expanded=True):
            vp_df = calculate_volume_profile(df, bins=24)
            st.plotly_chart(build_volume_profile_chart(vp_df, colors), use_container_width=True)

# ---------------------------------------------------------------
# Comparativa multi-activo
# ---------------------------------------------------------------
if compare_symbols:
    st.divider()
    st.header("🔀 Comparativa de activos")
    st.caption("Variacion porcentual normalizada desde el inicio del periodo cargado.")

    price_series = {symbol: df["close"]}
    for other_symbol in compare_symbols[:5]:
        other_df, other_error, _ = fetch_ohlcv_cached(other_symbol, timeframe, limit, ttl_seconds=cfg.cache_ttl_seconds)
        if other_error and other_df is None:
            st.warning(f"No se pudo cargar {other_symbol}: {other_error}")
            continue
        price_series[other_symbol] = other_df["close"]

    st.plotly_chart(build_comparison_chart(price_series, colors), use_container_width=True)

# ---------------------------------------------------------------
# Backtesting
# ---------------------------------------------------------------
st.divider()
st.header("🧪 Backtesting")
st.caption("Simulacion sobre datos historicos. No ejecuta ninguna operacion real.")

bt_col1, bt_col2, bt_col3 = st.columns(3)
strategy_name = bt_col1.selectbox("Estrategia", list(STRATEGIES.keys()))
bt_capital = bt_col2.number_input("Capital inicial (simulado)", min_value=100.0, value=float(cfg.initial_capital), step=100.0)
bt_fee = bt_col3.number_input("Comision por operacion (%)", min_value=0.0, value=float(cfg.fee_pct), step=0.05, key="bt_fee")

if "last_backtest" not in st.session_state:
    st.session_state.last_backtest = None

if st.button("▶️ Ejecutar backtest", type="primary"):
    strategy_fn = STRATEGIES[strategy_name]
    signal = strategy_fn(df)
    result_df, metrics = run_backtest(df, signal, initial_capital=bt_capital, fee_pct=bt_fee, timeframe=timeframe)

    params = {
        "rsi_period": cfg.rsi_period, "sma_period": cfg.sma_period, "ema_period": cfg.ema_period,
        "atr_period": cfg.atr_period, "adx_period": cfg.adx_period, "bb_period": cfg.bb_period,
        "supertrend_period": cfg.supertrend_period, "fee_pct": bt_fee, "initial_capital": bt_capital,
    }
    record_id = save_backtest_result(symbol, timeframe_label, strategy_name, params, metrics)

    st.session_state.last_backtest = {
        "result_df": result_df, "metrics": metrics, "symbol": symbol,
        "timeframe": timeframe_label, "strategy": strategy_name, "id": record_id,
    }

if st.session_state.last_backtest:
    lb = st.session_state.last_backtest
    metrics = lb["metrics"]
    result_df = lb["result_df"]

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Rentabilidad estrategia", f"{metrics.total_return_pct:+.2f}%")
    m2.metric("Rentabilidad Buy & Hold", f"{metrics.buy_hold_return_pct:+.2f}%")
    m3.metric("CAGR", f"{metrics.cagr_pct:+.2f}%")
    m4.metric("Nº operaciones", metrics.num_trades)

    m5, m6, m7, m8 = st.columns(4)
    m5.metric("Win rate", f"{metrics.win_rate_pct:.1f}%")
    m6.metric("Profit factor", f"{metrics.profit_factor:.2f}")
    m7.metric("Max. drawdown", f"{metrics.max_drawdown_pct:.2f}%")
    m8.metric("Expectancy", f"{metrics.expectancy:+.3f}%")

    m9, m10, m11 = st.columns(3)
    m9.metric("Sharpe ratio", f"{metrics.sharpe_ratio:.2f}")
    m10.metric("Sortino ratio", f"{metrics.sortino_ratio:.2f}")
    m11.metric("Calmar ratio", f"{metrics.calmar_ratio:.2f}")

    st.plotly_chart(build_equity_chart(result_df, colors), use_container_width=True)

    st.markdown("##### Exportar este resultado")
    exp_col1, exp_col2, exp_col3 = st.columns(3)
    exp_col1.download_button(
        "⬇️ CSV", data=export_to_csv(result_df),
        file_name=f"backtest_{lb['symbol'].replace('/', '')}_{lb['id']}.csv",
        mime="text/csv", use_container_width=True,
    )
    exp_col2.download_button(
        "⬇️ Excel", data=export_to_excel(result_df, metrics, lb["symbol"], lb["strategy"]),
        file_name=f"backtest_{lb['symbol'].replace('/', '')}_{lb['id']}.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", use_container_width=True,
    )
    exp_col3.download_button(
        "⬇️ PDF", data=export_to_pdf(result_df, metrics, lb["symbol"], lb["strategy"], lb["timeframe"]),
        file_name=f"backtest_{lb['symbol'].replace('/', '')}_{lb['id']}.pdf",
        mime="application/pdf", use_container_width=True,
    )

# ---------------------------------------------------------------
# Historial (SQLite)
# ---------------------------------------------------------------
st.divider()
st.header("📁 Historial de backtests")

hist_col1, hist_col2 = st.columns([3, 1])
filter_symbol = hist_col1.selectbox("Filtrar por activo", ["Todos"] + AVAILABLE_SYMBOLS)
if hist_col2.button("🗑️ Borrar historial", use_container_width=True):
    clear_all_backtests()
    st.rerun()

records = load_all_backtests(symbol=None if filter_symbol == "Todos" else filter_symbol)

if not records:
    st.info("Aun no hay backtests guardados. Ejecuta uno arriba.")
else:
    table_rows = []
    for r in records:
        table_rows.append({
            "Fecha": r["timestamp"][:19].replace("T", " "),
            "Activo": r["symbol"],
            "Temporalidad": r["timeframe"],
            "Estrategia": r["strategy"],
            "Rentabilidad": f"{r['metrics']['total_return_pct']:+.2f}%",
            "Buy & Hold": f"{r['metrics']['buy_hold_return_pct']:+.2f}%",
            "CAGR": f"{r['metrics'].get('cagr_pct', 0):+.2f}%",
            "Win rate": f"{r['metrics']['win_rate_pct']:.1f}%",
            "Drawdown": f"{r['metrics']['max_drawdown_pct']:.2f}%",
            "Sharpe": r["metrics"]["sharpe_ratio"],
            "Sortino": r["metrics"].get("sortino_ratio", "-"),
            "Calmar": r["metrics"].get("calmar_ratio", "-"),
            "Operaciones": r["metrics"]["num_trades"],
        })
    st.dataframe(pd.DataFrame(table_rows), use_container_width=True, hide_index=True)
