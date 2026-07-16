"""
news/fetcher.py

Obtencion de noticias de mercado. Diseñado con una interfaz de "fuente"
intercambiable (NewsSource) para poder conectar RSS/APIs reales sin
tocar el resto de la aplicacion.

ESTADO ACTUAL: incluye un `ExampleNewsSource` con datos de muestra
(para poder probar el resto del pipeline: agrupado, sentimiento,
importancia) y una implementacion de referencia `RSSNewsSource` lista
para activar en un entorno con acceso a internet (no probada en este
entorno de desarrollo por restriccion de red del sandbox).

Para activar noticias reales:
    1. pip install feedparser  (ya incluido en requirements.txt)
    2. En config.py / la UI, cambiar NEWS_SOURCE a "rss"
    3. Ajustar RSS_FEEDS con las URLs de las fuentes que quieras usar
No hace falta tocar ningun otro modulo (news/sentiment.py, alerts,
ai/market_report.py ya consumen la lista de NewsItem sin importar de
donde vino).
"""

from dataclasses import dataclass
from datetime import datetime, timezone
from abc import ABC, abstractmethod

from logging_config import get_logger

logger = get_logger("news.fetcher")


@dataclass
class NewsItem:
    title: str
    source: str
    published_at: datetime
    url: str
    summary: str = ""
    related_symbols: list = None

    def __post_init__(self):
        if self.related_symbols is None:
            self.related_symbols = []


# Fuentes RSS publicas de referencia (activar cuando haya acceso a red).
RSS_FEEDS = {
    "CoinDesk": "https://www.coindesk.com/arc/outboundfeeds/rss/",
    "Cointelegraph": "https://cointelegraph.com/rss",
    "The Block": "https://www.theblock.co/rss.xml",
}


class NewsSource(ABC):
    """Interfaz comun para cualquier proveedor de noticias."""

    @abstractmethod
    def fetch(self, limit: int = 30) -> list[NewsItem]:
        ...


class RSSNewsSource(NewsSource):
    """
    Implementacion de referencia usando feeds RSS publicos. Requiere
    `feedparser` y acceso de red a los dominios en RSS_FEEDS. No
    ejecutada en este entorno (sin acceso de red a esos dominios), pero
    lista para funcionar tal cual en un despliegue real.
    """

    def __init__(self, feeds: dict | None = None):
        self.feeds = feeds or RSS_FEEDS

    def fetch(self, limit: int = 30) -> list[NewsItem]:
        try:
            import feedparser
        except ImportError as exc:
            raise RuntimeError(
                "feedparser no esta instalado. Ejecuta: pip install feedparser"
            ) from exc

        items: list[NewsItem] = []
        for source_name, url in self.feeds.items():
            try:
                parsed = feedparser.parse(url)
                for entry in parsed.entries[:limit]:
                    published = datetime.now(timezone.utc)
                    if getattr(entry, "published_parsed", None):
                        published = datetime(*entry.published_parsed[:6], tzinfo=timezone.utc)
                    items.append(NewsItem(
                        title=entry.get("title", ""),
                        source=source_name,
                        published_at=published,
                        url=entry.get("link", ""),
                        summary=entry.get("summary", "")[:300],
                    ))
            except Exception:
                # Un fallo en una fuente no debe tumbar el resto de la app,
                # pero si debe quedar registrado para poder diagnosticarlo.
                logger.warning("Fallo al leer el feed RSS de '%s' (%s)", source_name, url, exc_info=True)
                continue

        items.sort(key=lambda i: i.published_at, reverse=True)
        return items[:limit]


class ExampleNewsSource(NewsSource):
    """
    Datos de muestra para poder desarrollar y probar el resto del
    pipeline (agrupado, sentimiento, relevancia) sin depender de red.
    NO son noticias reales - se marcan claramente como ejemplo en la UI.
    """

    def fetch(self, limit: int = 30) -> list[NewsItem]:
        now = datetime.now(timezone.utc)
        sample = [
            NewsItem(
                title="[Ejemplo] Grandes fondos aumentan posiciones en Bitcoin segun datos on-chain",
                source="Ejemplo", published_at=now, url="#",
                summary="Datos de muestra para probar el pipeline de noticias.",
                related_symbols=["BTC/USDT"],
            ),
            NewsItem(
                title="[Ejemplo] Reguladores europeos publican nuevas directrices sobre stablecoins",
                source="Ejemplo", published_at=now, url="#",
                summary="Datos de muestra para probar el pipeline de noticias.",
                related_symbols=["ETH/USDT"],
            ),
            NewsItem(
                title="[Ejemplo] Actividad de red de Ethereum alcanza maximos del trimestre",
                source="Ejemplo", published_at=now, url="#",
                summary="Datos de muestra para probar el pipeline de noticias.",
                related_symbols=["ETH/USDT"],
            ),
            NewsItem(
                title="[Ejemplo] Preocupacion en el mercado por posible caida tras liquidaciones en derivados",
                source="Ejemplo", published_at=now, url="#",
                summary="Datos de muestra para probar el pipeline de noticias.",
                related_symbols=["BTC/USDT", "ETH/USDT"],
            ),
        ]
        return sample[:limit]


def get_news_source(source_name: str = "example") -> NewsSource:
    """Factory: devuelve la fuente de noticias activa segun configuracion."""
    if source_name == "rss":
        return RSSNewsSource()
    return ExampleNewsSource()
