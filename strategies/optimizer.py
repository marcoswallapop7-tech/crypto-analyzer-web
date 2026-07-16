"""
strategies/optimizer.py

"Laboratorio de estrategias": compara varias estrategias entre si sobre
los mismos datos, y optimiza automaticamente los parametros de una
estrategia probando una rejilla de combinaciones (grid search) sobre
datos historicos.

Todo esto es evaluacion retrospectiva (backtesting): no genera ni
ejecuta ninguna operacion real, y no garantiza que los parametros
"ganadores" en el pasado vayan a funcionar igual en el futuro (dejamos
esto explicito tambien en la interfaz).
"""

import itertools
from dataclasses import asdict

import pandas as pd

from strategies.strategies import STRATEGIES, OPTIMIZABLE_PARAMS
from strategies.engine import run_backtest


def compare_strategies(
    df: pd.DataFrame,
    strategy_names: list[str],
    initial_capital: float = 1000.0,
    fee_pct: float = 0.1,
    timeframe: str = "1d",
) -> pd.DataFrame:
    """
    Ejecuta varias estrategias sobre el mismo DataFrame y devuelve una
    tabla comparativa de metricas, ordenada por rentabilidad.
    """
    rows = []
    for name in strategy_names:
        if name not in STRATEGIES:
            continue
        fn = STRATEGIES[name]
        signal = fn(df)
        _, metrics = run_backtest(df, signal, initial_capital=initial_capital, fee_pct=fee_pct, timeframe=timeframe)
        row = {"Estrategia": name, **asdict(metrics)}
        rows.append(row)

    result = pd.DataFrame(rows)
    if not result.empty:
        result = result.sort_values("total_return_pct", ascending=False).reset_index(drop=True)
    return result


def _param_grid(param_ranges: dict) -> list[dict]:
    """Convierte {'a': range(1,3), 'b': [0.1, 0.2]} en todas las combinaciones posibles."""
    keys = list(param_ranges.keys())
    values_lists = [list(v) for v in param_ranges.values()]
    combos = []
    for values in itertools.product(*values_lists):
        combos.append(dict(zip(keys, values)))
    return combos


def optimize_strategy(
    df: pd.DataFrame,
    strategy_name: str,
    initial_capital: float = 1000.0,
    fee_pct: float = 0.1,
    timeframe: str = "1d",
    max_combinations: int = 200,
    optimize_for: str = "total_return_pct",
) -> tuple[pd.DataFrame, dict | None]:
    """
    Prueba todas las combinaciones de parametros definidas en
    OPTIMIZABLE_PARAMS para `strategy_name` y devuelve:
      - una tabla con el resultado de cada combinacion (ordenada por
        `optimize_for`, de mejor a peor)
      - la mejor combinacion de parametros encontrada (o None si la
        estrategia no tiene parametros optimizables)

    `optimize_for` puede ser cualquier campo numerico de BacktestMetrics:
    total_return_pct, sharpe_ratio, sortino_ratio, calmar_ratio,
    profit_factor, win_rate_pct, etc.
    """
    if strategy_name not in OPTIMIZABLE_PARAMS:
        return pd.DataFrame(), None

    fn = STRATEGIES[strategy_name]
    param_ranges = OPTIMIZABLE_PARAMS[strategy_name]
    combos = _param_grid(param_ranges)[:max_combinations]

    rows = []
    for params in combos:
        signal = fn(df, **params)
        _, metrics = run_backtest(df, signal, initial_capital=initial_capital, fee_pct=fee_pct, timeframe=timeframe)
        rows.append({**params, **asdict(metrics)})

    result = pd.DataFrame(rows)
    if result.empty:
        return result, None

    result = result.sort_values(optimize_for, ascending=False).reset_index(drop=True)
    best_row = result.iloc[0]
    best_params = {k: best_row[k] for k in param_ranges.keys()}

    return result, best_params
