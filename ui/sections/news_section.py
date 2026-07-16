"""
ui/sections/news_section.py

Apartado de noticias: lista clasificada por sentimiento e importancia,
titulares agrupados, y grafico agregado de sentimiento del mercado.
"""

import streamlit as st

from news.fetcher import get_news_source
from news.sentiment import process_news, sentiment_summary
from ui.charts import build_sentiment_chart


def render_news(colors: dict, news_source_name: str = "example"):
    st.header("📰 Noticias y sentimiento")
    st.caption(
        "Clasificacion automatica por palabras clave (alcista/neutral/bajista) e importancia. "
        "No es asesoramiento financiero, es contexto informativo."
    )

    if news_source_name == "example":
        st.warning(
            "Mostrando **datos de ejemplo**. El modulo esta listo para conectarse a fuentes RSS reales "
            "(CoinDesk, Cointelegraph, The Block) — cambia la fuente en Configuracion cuando la app "
            "este desplegada con acceso a internet.",
            icon="ℹ️",
        )

    source = get_news_source(news_source_name)
    items = source.fetch(limit=30)
    scored = process_news(items)

    summary = sentiment_summary(scored)
    col1, col2 = st.columns([1, 2])
    with col1:
        st.metric("Noticias analizadas", summary["total"])
        st.metric("% Alcista", f"{summary['alcista_pct']}%")
        st.metric("% Bajista", f"{summary['bajista_pct']}%")
    with col2:
        st.plotly_chart(build_sentiment_chart(summary, colors), width="stretch")

    st.markdown("##### Titulares")
    filter_sentiment = st.multiselect("Filtrar por sentimiento", ["Alcista", "Neutral", "Bajista"],
                                       default=["Alcista", "Neutral", "Bajista"])
    for s in scored:
        if s.sentiment_label not in filter_sentiment:
            continue
        icon = {"Alcista": "🟢", "Neutral": "⚪", "Bajista": "🔴"}[s.sentiment_label]
        group_note = f" _(+{s.group_size - 1} fuentes similares)_" if s.group_size > 1 else ""
        with st.container(border=True):
            st.markdown(f"{icon} **{s.item.title}**{group_note}")
            st.caption(f"{s.item.source} · Importancia: {s.importance} · {', '.join(s.item.related_symbols) or 'General'}")
            if s.item.summary:
                st.caption(s.item.summary)
