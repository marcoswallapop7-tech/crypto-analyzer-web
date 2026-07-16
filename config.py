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

from logging_config import get_logger

logger = get_logger("config")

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
    donchian_period: int = 20
    keltner_period: int = 20
    cmf_period: int = 20
    mfi_period: int = 14
    williams_r_period: int = 14
    fee_pct: float = 0.1
    initial_capital: float = 1000.0
    experience_level: str = "intermedio"   # "principiante" | "intermedio" | "avanzado"
    watchlist: list = field(default_factory=lambda: list(DEFAULT_SYMBOLS))

    def sanitized(self) -> "AppConfig":
        """
        Devuelve una copia con cualquier valor fuera de rango o invalido
        corregido a su valor por defecto. Protege contra un
        user_config.json editado a mano (o corrupto de otra forma) con
        valores sintacticamente validos como JSON pero semanticamente
        absurdos (ej. un periodo negativo), que de otro modo llegarian
        sin control hasta las librerias de indicadores.
        """
        defaults = AppConfig()
        data = asdict(self)
        clean = {}

        period_fields = [
            "rsi_period", "sma_period", "ema_period", "atr_period", "adx_period",
            "bb_period", "supertrend_period", "donchian_period", "keltner_period",
            "cmf_period", "mfi_period", "williams_r_period", "candle_limit", "cache_ttl_seconds",
        ]
        for key in period_fields:
            value = data.get(key)
            clean[key] = value if isinstance(value, int) and value > 0 else getattr(defaults, key)

        for key, max_value in [("bb_std", 10), ("supertrend_multiplier", 10), ("fee_pct", 100)]:
            value = data.get(key)
            clean[key] = value if isinstance(value, (int, float)) and 0 <= value <= max_value else getattr(defaults, key)

        value = data.get("initial_capital")
        clean["initial_capital"] = value if isinstance(value, (int, float)) and value > 0 else defaults.initial_capital

        clean["theme"] = data.get("theme") if data.get("theme") in ("dark", "light") else defaults.theme
        clean["experience_level"] = (
            data.get("experience_level")
            if data.get("experience_level") in ("principiante", "intermedio", "avanzado")
            else defaults.experience_level
        )

        clean["default_symbol"] = data.get("default_symbol") if isinstance(data.get("default_symbol"), str) else defaults.default_symbol
        clean["default_timeframe_label"] = (
            data.get("default_timeframe_label") if isinstance(data.get("default_timeframe_label"), str) else defaults.default_timeframe_label
        )
        clean["watchlist"] = data.get("watchlist") if isinstance(data.get("watchlist"), list) else list(defaults.watchlist)

        return AppConfig(**clean)


def load_config() -> AppConfig:
    if CONFIG_PATH.exists():
        try:
            with open(CONFIG_PATH, encoding="utf-8") as f:
                data = json.load(f)
            return AppConfig(**{**asdict(AppConfig()), **data}).sanitized()
        except Exception:
            logger.warning(
                "No se pudo leer %s (archivo corrupto o con formato invalido). "
                "Usando configuracion por defecto.", CONFIG_PATH, exc_info=True,
            )
            return AppConfig()
    return AppConfig()


def save_config(cfg: AppConfig) -> None:
    with open(CONFIG_PATH, "w", encoding="utf-8") as f:
        json.dump(asdict(cfg), f, indent=2, ensure_ascii=False)
