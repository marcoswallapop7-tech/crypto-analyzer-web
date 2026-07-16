"""
ui/sections/report.py

"Ficha completa" de una criptomoneda: reune en una sola vista precio,
indicadores clave, interpretacion del asistente de analisis, noticias
relacionadas (si el modulo de noticias esta activo), riesgos y un
backtest rapido de referencia. Pensada como la vista "todo en uno" que
diferencia la app de un simple dashboard de graficos.
"""

import streamlit as st

from ai.market_report import generate_market_report
from alerts.rules import evaluate_alerts, AlertConfig
from strategies.strategies import STRATEGIES
from strategies.engine import run_backtest
from export.exporters import export_full_report_to_pdf
from news.fetcher import get_news_source
from news.sentiment import process_news


def render_report(df, symbol: str, timeframe: str, colors: dict, sr_levels: dict, news_source_name: str = "example"):
    st.header(f"📋 Ficha completa — {symbol}")
    st.caption("Vista unificada: precio, indicadores, interpretacion automatica, noticias relacionadas y riesgos.")

    last = df.iloc[-1]
    prev = df.iloc[-2]
    change_pct = (last["close"] - prev["close"]) / prev["close"] * 100

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Precio", f"{last['close']:,.2f}", f"{change_pct:+.2f}%")
    c2.metric("RSI", f"{last['rsi']:.1f}")
    c3.metric("ADX", f"{last['adx']:.1f}")
    c4.metric("MFI", f"{last['mfi']:.1f}")

    report = generate_market_report(symbol, df)

    st.subheader("🤖 Interpretacion del asistente de analisis")
    st.info(report.resumen_texto)

    col_a, col_b = st.columns(2)
    with col_a:
        st.markdown("**Indicadores destacados**")
        for line in report.indicadores_destacados:
            st.markdown(f"- {line}")
        st.markdown("**Niveles clave**")
        nk = report.niveles_clave
        if nk["resistencia_mas_cercana"]:
            st.markdown(f"- Resistencia cercana: `{nk['resistencia_mas_cercana']:.2f}`")
        if nk["soporte_mas_cercano"]:
            st.markdown(f"- Soporte cercano: `{nk['soporte_mas_cercano']:.2f}`")
        st.markdown(f"- Pivot point: `{nk['pivot_point']:.2f}`")
    with col_b:
        st.markdown("**Riesgos observados**")
        for line in report.riesgos:
            st.markdown(f"- {line}")
        st.markdown("**Escenarios a vigilar**")
        for line in report.escenarios:
            st.markdown(f"- {line}")

    st.divider()
    st.subheader("📰 Noticias relacionadas")
    source = get_news_source(news_source_name)
    items = source.fetch(limit=20)
    related = [i for i in items if symbol in i.related_symbols] or items[:3]
    scored = process_news(related)
    if news_source_name == "example":
        st.caption("Mostrando datos de ejemplo — conecta una fuente real en news/fetcher.py (ver comentarios del modulo).")
    for s in scored[:5]:
        icon = {"Alcista": "🟢", "Neutral": "⚪", "Bajista": "🔴"}[s.sentiment_label]
        st.markdown(f"{icon} **{s.item.title}** · _{s.item.source}_ · Importancia: {s.importance}")

    st.divider()
    st.subheader("⚡ Backtest rapido de referencia")
    quick_strategy = st.selectbox("Estrategia", list(STRATEGIES.keys()), key="report_quick_strategy")
    signal = STRATEGIES[quick_strategy](df)
    _, metrics = run_backtest(df, signal, initial_capital=1000, fee_pct=0.1, timeframe=timeframe)
    q1, q2, q3, q4 = st.columns(4)
    q1.metric("Rentabilidad", f"{metrics.total_return_pct:+.2f}%")
    q2.metric("Sharpe", f"{metrics.sharpe_ratio:.2f}")
    q3.metric("Max. drawdown", f"{metrics.max_drawdown_pct:.2f}%")
    q4.metric("Operaciones", metrics.num_trades)
    st.caption("Resultado historico de referencia rapida. Para un analisis completo, usa el Laboratorio de estrategias.")

    st.divider()
    alerts = evaluate_alerts(df, symbol, AlertConfig(), resistances=sr_levels.get("resistances"), supports=sr_levels.get("supports"))
    if alerts:
        st.subheader("🔔 Alertas activas")
        for a in alerts:
            (st.warning if a.level == "warning" else st.info)(a.message)

    pdf_bytes = export_full_report_to_pdf(symbol, timeframe, last["close"], report, alerts)
    st.download_button("⬇️ Descargar ficha completa en PDF", data=pdf_bytes,
                        file_name=f"ficha_{symbol.replace('/', '')}.pdf", mime="application/pdf")
