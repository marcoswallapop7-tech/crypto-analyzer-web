"""
ui/sections/sidebar.py

Barra lateral: seleccion de datos (activo, temporalidad, exchange),
selector de nivel de experiencia (siempre visible) e indicadores /
configuracion, cuya complejidad se adapta al nivel elegido:

- Principiante: sin checkboxes, solo los indicadores esenciales fijos,
  sin pestaña de configuracion avanzada. Menos decisiones = menos friccion.
- Intermedio: subconjunto curado de indicadores adicionales activables,
  configuracion basica.
- Avanzado: todo activable, configuracion completa de periodos y
  parametros, selector de exchange.

Devuelve un diccionario plano con todas las selecciones, que el resto
de la app consume sin preocuparse del nivel de experiencia.
"""

import streamlit as st

from config import AppConfig, save_config, TIMEFRAMES
from data.fetcher import AVAILABLE_SYMBOLS, SUPPORTED_EXCHANGES
from education.content import LEVEL_LABELS, GLOSSARY_INTRO, LEVEL_DEFAULT_INDICATORS


def render_sidebar(cfg: AppConfig) -> dict:
    st.sidebar.markdown("### 📊 Crypto Analyzer AI")
    st.sidebar.caption("Analisis, backtesting y aprendizaje. Nunca ejecuta operaciones reales.")

    # --- Nivel de experiencia: siempre visible, controla todo lo demas ---
    level = st.sidebar.radio(
        "Nivel de experiencia",
        ["principiante", "intermedio", "avanzado"],
        format_func=lambda x: LEVEL_LABELS[x],
        index=["principiante", "intermedio", "avanzado"].index(cfg.experience_level),
        horizontal=True,
    )
    st.sidebar.caption(GLOSSARY_INTRO[level])

    defaults = LEVEL_DEFAULT_INDICATORS[level]
    selections = {"experience_level": level}

    tab_datos, tab_indicadores, tab_config = st.sidebar.tabs(["Datos", "Indicadores", "⚙️ Config"])

    # --- Datos ---
    with tab_datos:
        if level == "avanzado":
            exchange_label = st.selectbox("Exchange", list(SUPPORTED_EXCHANGES.keys()), index=0)
            selections["exchange_id"] = SUPPORTED_EXCHANGES[exchange_label]
        else:
            selections["exchange_id"] = "binance"

        symbol = st.selectbox(
            "Criptomoneda", AVAILABLE_SYMBOLS,
            index=AVAILABLE_SYMBOLS.index(cfg.default_symbol) if cfg.default_symbol in AVAILABLE_SYMBOLS else 0,
        )
        timeframe_label = st.selectbox(
            "Temporalidad", list(TIMEFRAMES.keys()),
            index=list(TIMEFRAMES.keys()).index(cfg.default_timeframe_label) if cfg.default_timeframe_label in TIMEFRAMES else 4,
        )
        selections["symbol"] = symbol
        selections["timeframe_label"] = timeframe_label
        selections["timeframe"] = TIMEFRAMES[timeframe_label]

        if level == "avanzado":
            selections["limit"] = st.slider("Nº de velas historicas", 100, 1000, cfg.candle_limit, 50)
        else:
            selections["limit"] = cfg.candle_limit

        selections["force_refresh"] = st.button("🔄 Forzar actualizacion", width="stretch")

        if level in ("intermedio", "avanzado"):
            max_compare = 5 if level == "avanzado" else 2
            selections["compare_symbols"] = st.multiselect(
                "Comparar con otros activos",
                [s for s in AVAILABLE_SYMBOLS if s != symbol],
                default=[],
                max_selections=max_compare,
            )
        else:
            selections["compare_symbols"] = []

    # --- Indicadores ---
    with tab_indicadores:
        if level == "principiante":
            st.caption("En modo Principiante se muestran fijos: SMA, EMA, RSI y MACD, con explicaciones junto a cada grafico.")
            selections.update({
                "show_sma": True, "show_ema": True, "show_bollinger": False, "show_ichimoku": False,
                "show_vwap": False, "show_supertrend": False, "show_donchian": False, "show_keltner": False,
                "show_fibonacci": False, "show_pivots": False, "show_support_resistance": False,
                "show_rsi": True, "show_macd": True, "show_adx": False, "show_stoch_rsi": False,
                "show_volume_profile": False, "show_signals": False,
            })
        else:
            selections["show_sma"] = st.checkbox("SMA", value="sma" in defaults)
            selections["show_ema"] = st.checkbox("EMA", value="ema" in defaults)
            selections["show_bollinger"] = st.checkbox("Bollinger Bands", value="bollinger" in defaults)
            selections["show_rsi"] = st.checkbox("Panel RSI", value="rsi" in defaults)
            selections["show_macd"] = st.checkbox("Panel MACD", value="macd" in defaults)
            selections["show_adx"] = st.checkbox("Panel ADX", value="adx" in defaults)
            selections["show_volume_profile"] = st.checkbox("Volume Profile", value=False)
            selections["show_support_resistance"] = st.checkbox("Soportes/Resistencias", value=False)
            selections["show_signals"] = st.checkbox("Señales de la estrategia en el grafico", value=False)

            if level == "avanzado":
                st.markdown("---")
                selections["show_ichimoku"] = st.checkbox("Ichimoku", value=False)
                selections["show_vwap"] = st.checkbox("VWAP", value=False)
                selections["show_supertrend"] = st.checkbox("Supertrend", value=False)
                selections["show_donchian"] = st.checkbox("Donchian Channels", value=False)
                selections["show_keltner"] = st.checkbox("Keltner Channels", value=False)
                selections["show_stoch_rsi"] = st.checkbox("Stochastic RSI", value=False)
                selections["show_fibonacci"] = st.checkbox("Niveles de Fibonacci", value=False)
                selections["show_pivots"] = st.checkbox("Pivot Points", value=False)
            else:
                for key in ["show_ichimoku", "show_vwap", "show_supertrend", "show_donchian",
                            "show_keltner", "show_stoch_rsi", "show_fibonacci", "show_pivots"]:
                    selections[key] = False

    # --- Configuracion ---
    with tab_config:
        if level == "principiante":
            st.caption("La configuracion avanzada aparece en los niveles Intermedio y Avanzado.")
            selections["cfg_updates"] = {}
        else:
            new_theme = st.radio("Tema", ["dark", "light"], index=0 if cfg.theme == "dark" else 1, horizontal=True)
            fee_pct = st.number_input("Comision por operacion (%)", 0.0, 2.0, cfg.fee_pct, step=0.05)
            initial_capital = st.number_input("Capital inicial simulado", 100.0, 1_000_000.0, cfg.initial_capital, step=100.0)
            cache_ttl = st.number_input("Frescura de datos (segundos)", 10, 3600, cfg.cache_ttl_seconds, step=10)

            cfg_updates = {"theme": new_theme, "fee_pct": fee_pct, "initial_capital": initial_capital, "cache_ttl_seconds": cache_ttl}

            if level == "avanzado":
                st.markdown("##### Periodos de indicadores")
                cfg_updates["rsi_period"] = st.number_input("Periodo RSI", 2, 50, cfg.rsi_period)
                cfg_updates["sma_period"] = st.number_input("Periodo SMA", 5, 200, cfg.sma_period)
                cfg_updates["ema_period"] = st.number_input("Periodo EMA", 2, 100, cfg.ema_period)
                cfg_updates["atr_period"] = st.number_input("Periodo ATR", 2, 50, cfg.atr_period)
                cfg_updates["adx_period"] = st.number_input("Periodo ADX", 2, 50, cfg.adx_period)
                cfg_updates["bb_period"] = st.number_input("Periodo Bollinger", 5, 50, cfg.bb_period)
                cfg_updates["bb_std"] = st.number_input("Desviaciones Bollinger", 1.0, 4.0, cfg.bb_std, step=0.5)
                cfg_updates["supertrend_period"] = st.number_input("Periodo Supertrend", 2, 50, cfg.supertrend_period)
                cfg_updates["supertrend_multiplier"] = st.number_input("Multiplicador Supertrend", 1.0, 6.0, cfg.supertrend_multiplier, step=0.5)
                cfg_updates["donchian_period"] = st.number_input("Periodo Donchian", 5, 100, cfg.donchian_period)
                cfg_updates["keltner_period"] = st.number_input("Periodo Keltner", 5, 100, cfg.keltner_period)
                cfg_updates["mfi_period"] = st.number_input("Periodo MFI", 2, 50, cfg.mfi_period)
                cfg_updates["williams_r_period"] = st.number_input("Periodo Williams %R", 2, 50, cfg.williams_r_period)
            else:
                for key in ["rsi_period", "sma_period", "ema_period", "atr_period", "adx_period",
                            "bb_period", "bb_std", "supertrend_period", "supertrend_multiplier",
                            "donchian_period", "keltner_period", "mfi_period", "williams_r_period"]:
                    cfg_updates[key] = getattr(cfg, key)

            selections["cfg_updates"] = cfg_updates

            if st.button("💾 Guardar configuracion", width="stretch"):
                merged = {**cfg_updates, "experience_level": level, "default_symbol": selections["symbol"],
                          "default_timeframe_label": selections["timeframe_label"]}
                new_cfg = AppConfig(**{**cfg.__dict__, **merged})
                save_config(new_cfg)
                st.session_state.cfg = new_cfg
                st.success("Configuracion guardada.")

    return selections
