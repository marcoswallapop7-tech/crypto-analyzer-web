"""
backtest/engine.py

Motor de backtesting: aplica una senal (0/1) sobre datos historicos y
calcula metricas de rendimiento completas. No ejecuta ninguna operacion
real ni se conecta a ningun exchange para operar; solo trabaja sobre
datos ya descargados en memoria.
"""

from dataclasses import dataclass
import numpy as np
import pandas as pd


@dataclass
class BacktestMetrics:
    total_return_pct: float
    buy_hold_return_pct: float
    win_rate_pct: float
    profit_factor: float
    max_drawdown_pct: float
    sharpe_ratio: float
    sortino_ratio: float
    calmar_ratio: float
    cagr_pct: float
    expectancy: float
    num_trades: int
    final_equity: float


def _periods_per_year(timeframe: str) -> float:
    """Numero aproximado de velas por año segun la temporalidad, para anualizar ratios."""
    mapping = {
        "5m": 365 * 24 * 12,
        "15m": 365 * 24 * 4,
        "1h": 365 * 24,
        "4h": 365 * 6,
        "1d": 365,
        "1w": 52,
    }
    return mapping.get(timeframe, 365)


def run_backtest(
    df: pd.DataFrame,
    signal: pd.Series,
    initial_capital: float = 1000.0,
    fee_pct: float = 0.1,
    timeframe: str = "1d",
) -> tuple:
    """
    Simula la evolucion del capital siguiendo la senal (1 = comprado,
    0 = en efectivo) sobre precios de cierre historicos.

    fee_pct: comision aproximada por operacion (entrada o salida), en %.
    """
    data = df.copy()
    data["signal"] = signal.reindex(data.index).fillna(0)
    data["returns"] = data["close"].pct_change().fillna(0)

    # Posicion efectiva del dia anterior (evita look-ahead bias)
    data["position"] = data["signal"].shift(1).fillna(0)

    data["trade"] = data["position"].diff().fillna(0).abs()
    fee = fee_pct / 100.0
    data["strategy_returns"] = data["position"] * data["returns"] - data["trade"] * fee

    data["equity"] = initial_capital * (1 + data["strategy_returns"]).cumprod()
    data["buy_hold_equity"] = initial_capital * (1 + data["returns"]).cumprod()

    final_equity = float(data["equity"].iloc[-1])
    total_return_pct = (final_equity / initial_capital - 1) * 100
    buy_hold_return_pct = (float(data["buy_hold_equity"].iloc[-1]) / initial_capital - 1) * 100

    running_max = data["equity"].cummax()
    drawdown = (data["equity"] - running_max) / running_max
    max_drawdown_pct = float(drawdown.min() * 100)

    # --- Operaciones individuales (entrada 0->1, salida 1->0) ---
    # Vectorizado: localizamos los indices de transicion en vez de iterar
    # fila a fila con .iloc (mucho mas rapido, relevante porque esta
    # funcion se llama una vez por cada combinacion en el optimizador).
    position_arr = data["position"].to_numpy()
    close_arr = data["close"].to_numpy()
    prev_position = np.concatenate(([0], position_arr[:-1]))

    entry_idx = np.where((position_arr == 1) & (prev_position == 0))[0]
    exit_idx = np.where((position_arr == 0) & (prev_position == 1))[0]

    # Empareja cada entrada con la siguiente salida que ocurra despues.
    trades = []
    exit_pointer = 0
    for entry_i in entry_idx:
        while exit_pointer < len(exit_idx) and exit_idx[exit_pointer] <= entry_i:
            exit_pointer += 1
        if exit_pointer < len(exit_idx):
            exit_i = exit_idx[exit_pointer]
            trades.append((close_arr[exit_i] - close_arr[entry_i]) / close_arr[entry_i])
            exit_pointer += 1

    num_trades = len(trades)
    wins = [t for t in trades if t > 0]
    losses = [t for t in trades if t <= 0]
    win_rate_pct = (len(wins) / num_trades * 100) if num_trades > 0 else 0.0

    gross_profit = sum(wins) if wins else 0.0
    gross_loss = abs(sum(losses)) if losses else 0.0
    if gross_loss > 0:
        profit_factor = gross_profit / gross_loss
    elif gross_profit > 0:
        profit_factor = 999.99
    else:
        profit_factor = 0.0

    daily_strategy_returns = data["strategy_returns"]
    periods_per_year = _periods_per_year(timeframe)

    # --- Sharpe ---
    sharpe_ratio = 0.0
    if daily_strategy_returns.std() > 0:
        sharpe_ratio = float(
            (daily_strategy_returns.mean() / daily_strategy_returns.std()) * np.sqrt(periods_per_year)
        )

    # --- Sortino (solo penaliza volatilidad negativa) ---
    downside_returns = daily_strategy_returns[daily_strategy_returns < 0]
    sortino_ratio = 0.0
    if len(downside_returns) > 0 and downside_returns.std() > 0:
        sortino_ratio = float(
            (daily_strategy_returns.mean() / downside_returns.std()) * np.sqrt(periods_per_year)
        )

    # --- CAGR ---
    num_periods = len(data)
    years = num_periods / periods_per_year if periods_per_year > 0 else 1
    cagr_pct = 0.0
    if years > 0 and final_equity > 0 and initial_capital > 0:
        cagr_pct = float(((final_equity / initial_capital) ** (1 / years) - 1) * 100)

    # --- Calmar (CAGR / |max drawdown|) ---
    calmar_ratio = 0.0
    if max_drawdown_pct != 0:
        calmar_ratio = float(cagr_pct / abs(max_drawdown_pct))

    # --- Expectancy: ganancia media esperada por operacion (en %) ---
    expectancy = float(np.mean(trades) * 100) if trades else 0.0

    metrics = BacktestMetrics(
        total_return_pct=round(total_return_pct, 2),
        buy_hold_return_pct=round(buy_hold_return_pct, 2),
        win_rate_pct=round(win_rate_pct, 2),
        profit_factor=round(profit_factor, 2),
        max_drawdown_pct=round(max_drawdown_pct, 2),
        sharpe_ratio=round(sharpe_ratio, 2),
        sortino_ratio=round(sortino_ratio, 2),
        calmar_ratio=round(calmar_ratio, 2),
        cagr_pct=round(cagr_pct, 2),
        expectancy=round(expectancy, 3),
        num_trades=num_trades,
        final_equity=round(final_equity, 2),
    )

    return data, metrics
