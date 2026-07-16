"""
news/sentiment.py

Clasificacion de sentimiento y relevancia de noticias, y agrupado de
titulares repetidos/similares.

Implementacion actual: analisis de sentimiento por palabras clave
(lexico en español e ingles). Es deliberadamente simple y transparente
en vez de una caja negra; esta pensado como punto de partida razonable,
y queda facil de sustituir por un modelo de NLP mas sofisticado sin
tocar el resto de la app (misma firma de funcion, mismo NewsItem de
entrada).
"""

import re
from collections import Counter
from dataclasses import dataclass

from news.fetcher import NewsItem

BULLISH_WORDS = {
    "sube", "subida", "alcista", "rally", "maximo", "maximos", "record",
    "aumenta", "aumento", "crecimiento", "adopcion", "aprobacion", "aprueba",
    "surge", "rises", "rally", "bullish", "surge", "gains", "record high",
    "growth", "adoption", "approves", "approval", "institutional", "inflow",
    "inflows", "positive", "optimism", "recovery", "breakout",
}

BEARISH_WORDS = {
    "cae", "caida", "bajista", "minimo", "minimos", "crash", "liquidacion",
    "liquidaciones", "preocupacion", "riesgo", "prohibicion", "rechaza",
    "hackeo", "hackeado", "estafa", "investigacion", "multa", "sancion",
    "falls", "drop", "bearish", "crash", "liquidations", "concern", "risk",
    "ban", "rejects", "hack", "hacked", "scam", "investigation", "fine",
    "sanction", "sell-off", "selloff", "outflow", "outflows", "fear",
}

SENTIMENT_LABELS = {1: "Alcista", 0: "Neutral", -1: "Bajista"}


@dataclass
class ScoredNews:
    item: NewsItem
    sentiment_score: int          # -1, 0, 1
    sentiment_label: str
    importance: str               # "Alta" | "Media" | "Baja"
    group_size: int = 1           # cuantos titulares similares se agruparon en este


def _tokenize(text: str) -> set:
    return set(re.findall(r"[a-záéíóúñ]+", text.lower()))


def score_sentiment(item: NewsItem) -> tuple[int, str]:
    """Puntua un titular/resumen segun presencia de palabras clave alcistas/bajistas."""
    tokens = _tokenize(item.title + " " + item.summary)
    bullish_hits = len(tokens & BULLISH_WORDS)
    bearish_hits = len(tokens & BEARISH_WORDS)

    if bullish_hits > bearish_hits:
        score = 1
    elif bearish_hits > bullish_hits:
        score = -1
    else:
        score = 0
    return score, SENTIMENT_LABELS[score]


def score_importance(item: NewsItem, related_symbols_count: int) -> str:
    """
    Heuristica simple de importancia: mas simbolos relacionados y
    presencia de palabras de alto impacto (regulacion, hackeos,
    grandes fondos) sugieren mayor relevancia.
    """
    high_impact_terms = {"regulacion", "sec", "hackeo", "hack", "prohibicion",
                          "ban", "etf", "aprobacion", "approval", "fed", "quiebra", "bankruptcy"}
    tokens = _tokenize(item.title)
    has_high_impact = bool(tokens & high_impact_terms)

    if has_high_impact or related_symbols_count >= 2:
        return "Alta"
    if related_symbols_count == 1:
        return "Media"
    return "Baja"


def _similarity(title_a: str, title_b: str) -> float:
    """Similitud simple por solapamiento de palabras (Jaccard), para agrupar titulares repetidos."""
    tokens_a, tokens_b = _tokenize(title_a), _tokenize(title_b)
    if not tokens_a or not tokens_b:
        return 0.0
    intersection = len(tokens_a & tokens_b)
    union = len(tokens_a | tokens_b)
    return intersection / union if union else 0.0


def group_similar_news(items: list[NewsItem], similarity_threshold: float = 0.5) -> list[list[NewsItem]]:
    """Agrupa titulares muy similares entre si (posible cobertura duplicada del mismo evento)."""
    groups: list[list[NewsItem]] = []
    used = [False] * len(items)

    for i, item in enumerate(items):
        if used[i]:
            continue
        group = [item]
        used[i] = True
        for j in range(i + 1, len(items)):
            if used[j]:
                continue
            if _similarity(item.title, items[j].title) >= similarity_threshold:
                group.append(items[j])
                used[j] = True
        groups.append(group)

    return groups


def process_news(items: list[NewsItem]) -> list[ScoredNews]:
    """Pipeline completo: agrupa duplicados, puntua sentimiento e importancia."""
    groups = group_similar_news(items)
    results = []
    for group in groups:
        representative = group[0]
        score, label = score_sentiment(representative)
        importance = score_importance(representative, len(representative.related_symbols))
        results.append(ScoredNews(
            item=representative, sentiment_score=score, sentiment_label=label,
            importance=importance, group_size=len(group),
        ))
    return results


def sentiment_summary(scored_items: list[ScoredNews]) -> dict:
    """Resumen agregado de sentimiento (para el grafico de sentimiento del mercado)."""
    counts = Counter(s.sentiment_label for s in scored_items)
    total = len(scored_items) or 1
    return {
        "Alcista": counts.get("Alcista", 0),
        "Neutral": counts.get("Neutral", 0),
        "Bajista": counts.get("Bajista", 0),
        "total": len(scored_items),
        "alcista_pct": round(counts.get("Alcista", 0) / total * 100, 1),
        "bajista_pct": round(counts.get("Bajista", 0) / total * 100, 1),
    }
