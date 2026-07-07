"""
config.py

Configuración de la aplicación. Los valores por defecto viven aquí, pero
el usuario puede cambiarlos desde la interfaz (barra lateral -> pestaña
"Configuración"), y se guardan en `user_config.json` para persistir
entre sesiones, sin tocar ningún archivo de código.
"""

import json
import os
from dataclasses import dataclass, asdict, field
from pathlib import Path

# Misma variable de entorno que db/database.py, para que config y DB
# vivan juntas en el mismo volumen persistente en un despliegue en servidor.
DATA_DIR = Path(os.environ.get("CRYPTO_ANALYZER_DATA_DIR", Path(__file__).resolve().parent))
DATA_DIR.mkdir(parents=True, exist_ok=True)
CONFIG_PATH = DATA_DIR / "user_config.json"

DEFAULT_SYMBOLS = [
    "BTC/USDT", "ETH/USDT", "SOL/USDT", "BNB/USDT",
    "XRP/USDT", "ADA/USDT", "DOGE/USDT", "AVAX/USDT",
]

TIMEFRAMES = {
    "5 min": "5m",
    "15 min": "15m",
    "1 hora": "1h",
    "4 horas": "4h",
    "1 día": "1d",
    "1 semana": "1w",
}


@dataclass
class AppConfig:
    theme: str = "dark"                 # "dark" | "light"
    default_symbol: str = "BTC/USDT"
    default_timeframe_label: str = "1 día"
    candle_limit: int = 500
    cache_ttl_seconds: int = 60         # frescura de datos antes de re-descargar
    rsi_period: int = 14
    sma_period: int = 50
    ema_period: int = 20
    atr_period: int = 14
    adx_period: int = 14
    bb_period: int = 20
    bb_std: float = 2.0
    supertrend_period: int = 10
    supertrend_multiplier: float = 3.0
    fee_pct: float = 0.1
    initial_capital: float = 1000.0
    watchlist: list = field(default_factory=lambda: list(DEFAULT_SYMBOLS))


def load_config() -> AppConfig:
    if CONFIG_PATH.exists():
        try:
            with open(CONFIG_PATH, encoding="utf-8") as f:
                data = json.load(f)
            return AppConfig(**{**asdict(AppConfig()), **data})
        except Exception:
            return AppConfig()
    return AppConfig()


def save_config(cfg: AppConfig) -> None:
    with open(CONFIG_PATH, "w", encoding="utf-8") as f:
        json.dump(asdict(cfg), f, indent=2, ensure_ascii=False)
