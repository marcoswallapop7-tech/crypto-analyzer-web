"""
database/database.py

Capa de base de datos SQLite para el historial de backtests. Reemplaza
los archivos JSON sueltos de la v1 por una tabla consultable y ordenable.

No almacena ni gestiona ninguna credencial de exchange: solo guarda
resultados de simulaciones sobre datos históricos.
"""

import json
import os
import sqlite3
import uuid
from contextlib import contextmanager
from dataclasses import asdict
from datetime import datetime, timezone
from pathlib import Path

from logging_config import get_logger

logger = get_logger("database")

# En despliegue en servidor, DATA_DIR deberia apuntar a un volumen
# persistente (ver docker-compose.yml). Si no se define, usa la carpeta
# del proyecto, igual que en local.
DATA_DIR = Path(os.environ.get("CRYPTO_ANALYZER_DATA_DIR", Path(__file__).resolve().parent.parent))
DATA_DIR.mkdir(parents=True, exist_ok=True)
DB_PATH = DATA_DIR / "crypto_analyzer.db"

SCHEMA = """
CREATE TABLE IF NOT EXISTS backtest_results (
    id TEXT PRIMARY KEY,
    timestamp TEXT NOT NULL,
    symbol TEXT NOT NULL,
    timeframe TEXT NOT NULL,
    strategy TEXT NOT NULL,
    params_json TEXT NOT NULL,
    metrics_json TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_backtest_symbol ON backtest_results(symbol);
CREATE INDEX IF NOT EXISTS idx_backtest_timestamp ON backtest_results(timestamp);
"""


@contextmanager
def get_connection():
    conn = sqlite3.connect(DB_PATH, timeout=10)
    conn.row_factory = sqlite3.Row
    # WAL permite lecturas concurrentes mientras se escribe, importante
    # en un despliegue web con varios usuarios accediendo a la vez.
    conn.execute("PRAGMA journal_mode=WAL;")
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db() -> None:
    try:
        with get_connection() as conn:
            conn.executescript(SCHEMA)
        logger.info("Base de datos inicializada en %s", DB_PATH)
    except Exception:
        logger.error("Fallo al inicializar la base de datos en %s", DB_PATH, exc_info=True)
        raise


def save_backtest_result(symbol: str, timeframe: str, strategy_name: str, params: dict, metrics) -> str:
    """Guarda un resultado de backtest en SQLite. Devuelve el id generado."""
    record_id = str(uuid.uuid4())[:8]
    metrics_dict = asdict(metrics) if not isinstance(metrics, dict) else metrics
    try:
        with get_connection() as conn:
            conn.execute(
                """INSERT INTO backtest_results
                   (id, timestamp, symbol, timeframe, strategy, params_json, metrics_json)
                   VALUES (?, ?, ?, ?, ?, ?, ?)""",
                (
                    record_id,
                    datetime.now(timezone.utc).isoformat(),
                    symbol,
                    timeframe,
                    strategy_name,
                    json.dumps(params, ensure_ascii=False),
                    json.dumps(metrics_dict, ensure_ascii=False),
                ),
            )
        logger.info("Backtest guardado: id=%s symbol=%s strategy=%s", record_id, symbol, strategy_name)
        return record_id
    except Exception:
        logger.error("Fallo al guardar backtest (symbol=%s, strategy=%s)", symbol, strategy_name, exc_info=True)
        raise


def load_all_backtests(symbol: str | None = None, limit: int = 200) -> list[dict]:
    query = "SELECT * FROM backtest_results"
    args: tuple = ()
    if symbol:
        query += " WHERE symbol = ?"
        args = (symbol,)
    query += " ORDER BY timestamp DESC LIMIT ?"
    args = (*args, limit)

    with get_connection() as conn:
        rows = conn.execute(query, args).fetchall()

    results = []
    for row in rows:
        results.append({
            "id": row["id"],
            "timestamp": row["timestamp"],
            "symbol": row["symbol"],
            "timeframe": row["timeframe"],
            "strategy": row["strategy"],
            "params": json.loads(row["params_json"]),
            "metrics": json.loads(row["metrics_json"]),
        })
    return results


def delete_backtest(record_id: str) -> None:
    with get_connection() as conn:
        conn.execute("DELETE FROM backtest_results WHERE id = ?", (record_id,))


def clear_all_backtests() -> None:
    with get_connection() as conn:
        conn.execute("DELETE FROM backtest_results")
