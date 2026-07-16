"""
logging_config.py

Configuracion centralizada de logging para toda la aplicacion. Un solo
punto de entrada (`get_logger`) para que cualquier modulo obtenga un
logger consistente, con el mismo formato y el mismo destino.

Uso en cualquier modulo:
    from logging_config import get_logger
    logger = get_logger(__name__)
    logger.warning("Algo fallo pero la app sigue funcionando: %s", detalle)

Por que un modulo propio en vez de logging.basicConfig disperso: evita
que cada modulo configure el logging a su manera (formato distinto,
niveles distintos), y centraliza donde cambiar el comportamiento
(ej. escribir a archivo en produccion) sin tocar el resto del codigo.
"""

import logging
import os
import sys

_LOG_LEVEL = os.environ.get("CRYPTO_ANALYZER_LOG_LEVEL", "INFO").upper()
_configured = False


def _configure_root_logger() -> None:
    global _configured
    if _configured:
        return

    root = logging.getLogger("crypto_analyzer")
    root.setLevel(_LOG_LEVEL)

    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(logging.Formatter(
        fmt="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    ))
    root.addHandler(handler)
    root.propagate = False
    _configured = True


def get_logger(module_name: str) -> logging.Logger:
    """Devuelve un logger con formato y nivel consistentes para el modulo dado."""
    _configure_root_logger()
    return logging.getLogger(f"crypto_analyzer.{module_name}")
