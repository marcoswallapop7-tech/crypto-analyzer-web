"""
data/rankings.py

Construye tablas de ranking (variacion 24h, volumen) y datos de heatmap
a partir de tickers publicos de mercado. No incluye ranking por
capitalizacion de mercado real (eso requeriria una fuente adicional
tipo CoinGecko/CoinMarketCap, no disponible via ccxt) - se deja el
punto de extension preparado y documentado.
"""

import pandas as pd

from data.fetcher import fetch_tickers_safe, AVAILABLE_SYMBOLS


def build_rankings(symbols: list[str] | None = None, exchange_id: str = "binance") -> tuple:
    """
    Devuelve (DataFrame de ranking, error o None). Columnas:
    symbol, price, change_24h_pct, volume_24h_quote.

    Nota sobre capitalizacion de mercado: no esta disponible via datos
    de exchange (ccxt) porque un exchange no conoce el supply circulante
    de cada activo. Para un ranking real por market cap haria falta
    integrar una fuente adicional (ej. API publica de CoinGecko). Se dejan
    la columna y el punto de extension preparados en
    `attach_market_cap()` para activarlo facilmente cuando se conecte esa fuente.
    """
    symbols = symbols or AVAILABLE_SYMBOLS
    tickers, error = fetch_tickers_safe(symbols, exchange_id)
    if error or not tickers:
        return pd.DataFrame(), error

    rows = []
    for symbol, t in tickers.items():
        rows.append({
            "symbol": symbol,
            "price": t.get("last"),
            "change_24h_pct": t.get("percentage"),
            "volume_24h_quote": t.get("quoteVolume"),
            "high_24h": t.get("high"),
            "low_24h": t.get("low"),
        })

    df = pd.DataFrame(rows).dropna(subset=["price"])
    return df, None


def attach_market_cap(rankings_df: pd.DataFrame, market_caps: dict) -> pd.DataFrame:
    """
    Punto de extension: una vez conectada una fuente de capitalizacion
    de mercado (ej. CoinGecko), se le pasa aqui un dict {symbol: market_cap}
    y se añade como columna, lista para ordenar/mostrar en el ranking.
    """
    out = rankings_df.copy()
    out["market_cap"] = out["symbol"].map(market_caps)
    return out


def rank_by_change(df: pd.DataFrame, top_n: int = 10, ascending: bool = False) -> pd.DataFrame:
    return df.sort_values("change_24h_pct", ascending=ascending).head(top_n)


def rank_by_volume(df: pd.DataFrame, top_n: int = 10) -> pd.DataFrame:
    return df.sort_values("volume_24h_quote", ascending=False).head(top_n)


def build_heatmap_data(df: pd.DataFrame) -> pd.DataFrame:
    """
    Prepara los datos para un heatmap simple: un simbolo por celda,
    coloreado por variacion 24h y con tamaño proporcional al volumen.
    """
    if df.empty:
        return df
    out = df.copy()
    out["label"] = out["symbol"].str.replace("/USDT", "", regex=False)
    return out[["symbol", "label", "change_24h_pct", "volume_24h_quote", "price"]]
