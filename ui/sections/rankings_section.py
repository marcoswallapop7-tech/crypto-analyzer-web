"""
ui/sections/rankings_section.py

Rankings del mercado (variacion 24h, volumen) y heatmap visual, a
partir de tickers publicos del exchange seleccionado.
"""

import streamlit as st

from data.fetcher import AVAILABLE_SYMBOLS
from data.rankings import build_rankings, rank_by_change, rank_by_volume, build_heatmap_data
from ui.charts import build_heatmap_chart


def render_rankings(colors: dict, exchange_id: str = "binance"):
    st.header("🏆 Rankings y heatmap del mercado")
    st.caption(
        "Variacion y volumen en las ultimas 24h, segun datos publicos del exchange. "
        "El ranking por capitalizacion de mercado requiere una fuente adicional (ver nota abajo)."
    )

    with st.spinner("Cargando datos de mercado..."):
        df, error = build_rankings(AVAILABLE_SYMBOLS, exchange_id)

    if error or df.empty:
        st.error(error or "No se pudieron cargar los datos de ranking.")
        st.info("Comprueba tu conexion a internet. Este panel usa el endpoint publico de tickers del exchange seleccionado.")
        return

    st.markdown("##### 🗺️ Heatmap (tamaño = volumen 24h, color = variacion 24h)")
    heat_df = build_heatmap_data(df)
    st.plotly_chart(build_heatmap_chart(heat_df, colors), width="stretch")

    col1, col2 = st.columns(2)
    with col1:
        st.markdown("##### 📈 Top variacion 24h (mayores subidas)")
        st.dataframe(rank_by_change(df, top_n=10, ascending=False)[["symbol", "price", "change_24h_pct"]],
                     width="stretch", hide_index=True)
        st.markdown("##### 📉 Top variacion 24h (mayores caidas)")
        st.dataframe(rank_by_change(df, top_n=10, ascending=True)[["symbol", "price", "change_24h_pct"]],
                     width="stretch", hide_index=True)
    with col2:
        st.markdown("##### 💰 Top volumen 24h")
        st.dataframe(rank_by_volume(df, top_n=10)[["symbol", "price", "volume_24h_quote"]],
                     width="stretch", hide_index=True)

    st.caption(
        "Nota: el ranking por capitalizacion de mercado no esta disponible via datos de exchange "
        "(un exchange no conoce el supply circulante de cada activo). El modulo `data/rankings.py` "
        "ya incluye `attach_market_cap()`, listo para activar cuando se conecte una fuente como CoinGecko."
    )
