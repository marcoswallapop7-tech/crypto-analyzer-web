"""
data/fetcher.py

Obtiene datos historicos de precios (OHLCV) usando unicamente endpoints
PUBLICOS de mercado (sin cuenta, sin API key, sin capacidad de operar).

Incluye una capa de cache con expiracion (TTL) para evitar peticiones
repetidas innecesarias: actua como "actualizacion automatica" - cuando
el cache expira, la proxima interaccion del usuario vuelve a descargar
datos frescos automaticamente.
"""

import threading
import time

import pandas as pd
import ccxt

from logging_config import get_logger

logger = get_logger("data.fetcher")

AVAILABLE_SYMBOLS = [
    "BTC/USDT", "ETH/USDT", "SOL/USDT", "BNB/USDT",
    "XRP/USDT", "ADA/USDT", "DOGE/USDT", "AVAX/USDT",
    "LINK/USDT", "DOT/USDT",
]

TIMEFRAMES = {
    "5 min": "5m",
    "15 min": "15m",
    "1 hora": "1h",
    "4 horas": "4h",
    "1 dia": "1d",
    "1 semana": "1w",
}
# Nota: la version "canonica" de TIMEFRAMES que usa la interfaz vive en
# config.py (AppConfig). Se mantiene aqui tambien por si se usa fetcher.py
# de forma independiente (scripts, notebooks) sin importar config.py.

_exchange_instance = None
_exchange_lock = threading.Lock()
_cache: dict[str, tuple[float, pd.DataFrame]] = {}
_cache_lock = threading.Lock()


def get_exchange():
    """
    Cliente de solo lectura de datos publicos de mercado (reutilizado
    entre llamadas). No se configura apiKey/secret: nunca puede colocar
    ni cancelar ordenes, solo leer precios publicos.
    """
    global _exchange_instance
    if _exchange_instance is None:
        with _exchange_lock:
            if _exchange_instance is None:  # doble check tras adquirir el lock
                _exchange_instance = ccxt.binance({"enableRateLimit": True})
    return _exchange_instance


def _cache_key(symbol: str, timeframe: str, limit: int) -> str:
    return f"{symbol}|{timeframe}|{limit}"


def fetch_ohlcv(symbol: str = "BTC/USDT", timeframe: str = "1d", limit: int = 500) -> pd.DataFrame:
    """Descarga velas OHLCV publicas (sin cache, siempre en vivo)."""
    exchange = get_exchange()
    raw = exchange.fetch_ohlcv(symbol, timeframe=timeframe, limit=limit)
    df = pd.DataFrame(raw, columns=["timestamp", "open", "high", "low", "close", "volume"])
    df["timestamp"] = pd.to_datetime(df["timestamp"], unit="ms", utc=True)
    df.set_index("timestamp", inplace=True)
    return df


def fetch_ohlcv_cached(
    symbol: str,
    timeframe: str,
    limit: int = 500,
    ttl_seconds: int = 60,
    force_refresh: bool = False,
) -> tuple:
    """
    Igual que fetch_ohlcv pero con cache en memoria de duracion ttl_seconds.
    Devuelve (DataFrame o None, error o None, from_cache: bool).

    Esto implementa la "actualizacion automatica de datos": mientras el
    cache sea valido se sirve al instante; en cuanto expira (o se fuerza
    con force_refresh), se vuelve a descargar de Binance automaticamente
    en la siguiente interaccion.
    """
    key = _cache_key(symbol, timeframe, limit)
    now = time.time()

    if not force_refresh:
        with _cache_lock:
            cached = _cache.get(key)
        if cached:
            cached_at, df = cached
            if now - cached_at < ttl_seconds:
                return df, None, True

    try:
        df = fetch_ohlcv(symbol, timeframe, limit)
        if df.empty:
            return None, f"No se recibieron datos para {symbol}.", False
        with _cache_lock:
            _cache[key] = (now, df)
        return df, None, False
    except Exception as exc:  # noqa: BLE001 - cualquier fallo de red/exchange debe mostrarse, no romper la app
        logger.warning("Fallo al descargar OHLCV de %s (%s, limit=%s): %s", symbol, timeframe, limit, exc)
        with _cache_lock:
            cached = _cache.get(key)
        if cached:
            _, df = cached
            return df, f"No se pudo actualizar ({exc}). Mostrando el ultimo dato disponible.", True
        return None, f"No se pudieron obtener datos de mercado: {exc}", False


def cache_age_seconds(symbol: str, timeframe: str, limit: int = 500):
    key = _cache_key(symbol, timeframe, limit)
    with _cache_lock:
        cached = _cache.get(key)
    if cached:
        cached_at, _ = cached
        return time.time() - cached_at
    return None


# ---------------------------------------------------------------
# Preparacion multi-exchange (v3)
# ---------------------------------------------------------------
# Registro de exchanges soportados. Todos via ccxt, en modo publico
# (sin API key, sin capacidad de operar). Añadir uno nuevo es tan
# sencillo como agregar una linea aqui, siempre que ccxt lo soporte.
SUPPORTED_EXCHANGES = {
    "Binance": "binance",
    "Kraken": "kraken",
    "Coinbase": "coinbase",
    "Bybit": "bybit",
    "KuCoin": "kucoin",
}

_exchange_instances: dict[str, "ccxt.Exchange"] = {}
_exchange_instances_lock = threading.Lock()


def get_exchange_by_id(exchange_id: str = "binance"):
    """
    Devuelve (y reutiliza) un cliente de solo lectura para el exchange
    indicado. Igual que get_exchange(), nunca configura credenciales:
    solo puede leer datos publicos de mercado.
    """
    with _exchange_instances_lock:
        if exchange_id not in _exchange_instances:
            exchange_class = getattr(ccxt, exchange_id)
            _exchange_instances[exchange_id] = exchange_class({"enableRateLimit": True})
        return _exchange_instances[exchange_id]


def fetch_tickers_safe(symbols: list[str], exchange_id: str = "binance") -> tuple:
    """
    Descarga tickers (precio, variacion 24h, volumen 24h) para varios
    simbolos a la vez - base de datos para rankings y heatmap.
    Devuelve (dict simbolo->ticker o None, error o None).
    """
    try:
        exchange = get_exchange_by_id(exchange_id)
        tickers = exchange.fetch_tickers(symbols)
        return tickers, None
    except Exception as exc:  # noqa: BLE001
        logger.warning("Fallo al descargar tickers (%s simbolos, primeros: %s, exchange=%s): %s", len(symbols), symbols[:3], exchange_id, exc)
        return None, f"No se pudieron obtener los tickers: {exc}"
