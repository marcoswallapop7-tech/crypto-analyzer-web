"""
tests/test_core.py

Suite de tests de regresion: agrupa las verificaciones manuales hechas
durante el desarrollo de v3 en tests repetibles con pytest, para poder
detectar roturas en fases futuras sin tener que volver a escribir
scripts sueltos cada vez.

Ejecutar con:
    pytest tests/ -v
"""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.append(str(Path(__file__).resolve().parent.parent))

from config import load_config, AppConfig
from indicators.ta_indicators import (
    add_all_indicators, calculate_fibonacci_levels, calculate_volume_profile,
    calculate_pivot_points, detect_support_resistance, detect_market_state,
)
from strategies.strategies import STRATEGIES, OPTIMIZABLE_PARAMS
from strategies.engine import run_backtest
from strategies.optimizer import compare_strategies, optimize_strategy
from ai.market_report import generate_market_report
from alerts.rules import evaluate_alerts, AlertConfig
from education.content import get_explanation, LEVEL_DEFAULT_INDICATORS


@pytest.fixture(scope="module")
def synthetic_df():
    """Datos OHLCV sinteticos deterministas (misma semilla) para todos los tests."""
    np.random.seed(42)
    n = 400
    dates = pd.date_range("2024-01-01", periods=n, freq="D", tz="UTC")
    close = 30000 * (1 + np.random.normal(0.0004, 0.02, n)).cumprod()
    return pd.DataFrame({
        "open": close * 0.998, "high": close * 1.008, "low": close * 0.992,
        "close": close, "volume": np.random.uniform(1000, 5000, n),
    }, index=dates)


@pytest.fixture(scope="module")
def df_with_indicators(synthetic_df):
    cfg = load_config()
    return add_all_indicators(synthetic_df, cfg)


class TestIndicators:
    def test_core_indicators_present(self, df_with_indicators):
        for col in ["rsi", "macd", "sma", "ema", "atr", "adx"]:
            assert col in df_with_indicators.columns
            assert df_with_indicators[col].notna().sum() > 0

    def test_v3_indicators_present(self, df_with_indicators):
        for col in ["donchian_upper", "keltner_upper", "stoch_rsi_k", "obv", "cmf", "mfi", "williams_r"]:
            assert col in df_with_indicators.columns
            assert df_with_indicators[col].notna().sum() > 0

    def test_fibonacci_levels_ordered(self, df_with_indicators):
        levels = calculate_fibonacci_levels(df_with_indicators)
        values = list(levels.values())
        assert values == sorted(values, reverse=True)

    def test_volume_profile_conserves_total_volume(self, df_with_indicators):
        vp = calculate_volume_profile(df_with_indicators, bins=20)
        assert abs(vp["volume"].sum() - df_with_indicators["volume"].sum()) < 1e-6

    def test_pivot_points_ordering(self, df_with_indicators):
        p = calculate_pivot_points(df_with_indicators)
        assert p["R3"] > p["R2"] > p["R1"] > p["Pivot"] > p["S1"] > p["S2"] > p["S3"]

    def test_support_resistance_relative_to_price(self, df_with_indicators):
        sr = detect_support_resistance(df_with_indicators)
        assert isinstance(sr["supports"], list)
        assert isinstance(sr["resistances"], list)

    def test_market_state_has_required_keys(self, df_with_indicators):
        state = detect_market_state(df_with_indicators)
        for key in ["trend_label", "is_trending", "is_consolidating", "possible_breakout_up", "possible_breakout_down"]:
            assert key in state


class TestConfigSanitization:
    def test_valid_config_is_untouched(self):
        cfg = AppConfig(rsi_period=21, theme="light", experience_level="avanzado")
        s = cfg.sanitized()
        assert s.rsi_period == 21
        assert s.theme == "light"
        assert s.experience_level == "avanzado"

    def test_corrupted_values_fall_back_to_defaults(self):
        bad = AppConfig(
            rsi_period=-5, bb_std=999, theme="purple", experience_level="dios",
            initial_capital=-100, watchlist="no-es-lista",
        )
        s = bad.sanitized()
        defaults = AppConfig()
        assert s.rsi_period == defaults.rsi_period
        assert s.bb_std == defaults.bb_std
        assert s.theme == defaults.theme
        assert s.experience_level == defaults.experience_level
        assert s.initial_capital == defaults.initial_capital
        assert s.watchlist == list(defaults.watchlist)

    def test_load_config_never_raises_on_corrupted_json(self, tmp_path, monkeypatch):
        monkeypatch.setenv("CRYPTO_ANALYZER_DATA_DIR", str(tmp_path))
        (tmp_path / "user_config.json").write_text("{esto no es json valido")
        import importlib
        import config as config_module
        importlib.reload(config_module)
        cfg = config_module.load_config()
        assert cfg.experience_level == "intermedio"
        importlib.reload(config_module)  # restaura el DATA_DIR normal para el resto de tests


class TestStrategies:
    def test_all_strategies_return_binary_signal(self, df_with_indicators):
        for name, fn in STRATEGIES.items():
            signal = fn(df_with_indicators)
            assert signal.isin([0, 1]).all(), f"{name} produce valores fuera de 0/1"

    def test_optimizable_params_reference_valid_strategies(self):
        for name in OPTIMIZABLE_PARAMS:
            assert name in STRATEGIES


class TestBacktestEngine:
    def test_metrics_are_finite(self, df_with_indicators):
        signal = STRATEGIES["Tendencia (MACD)"](df_with_indicators)
        _, metrics = run_backtest(df_with_indicators, signal, initial_capital=1000, fee_pct=0.1, timeframe="1d")
        for field_name in ["total_return_pct", "sharpe_ratio", "sortino_ratio", "calmar_ratio", "cagr_pct"]:
            value = getattr(metrics, field_name)
            assert value == value  # NaN check (NaN != NaN)

    def test_no_lookahead_bias_position_is_shifted(self, df_with_indicators):
        signal = pd.Series(1, index=df_with_indicators.index)
        result_df, _ = run_backtest(df_with_indicators, signal, initial_capital=1000, fee_pct=0, timeframe="1d")
        assert result_df["position"].iloc[0] == 0  # primera vela nunca puede estar "dentro"


class TestOptimizer:
    def test_compare_strategies_sorted_by_return(self, df_with_indicators):
        names = ["Cruce de medias (EMA/SMA)", "Tendencia (MACD)", "Supertrend"]
        result = compare_strategies(df_with_indicators, names, timeframe="1d")
        returns = result["total_return_pct"].tolist()
        assert returns == sorted(returns, reverse=True)

    def test_optimize_strategy_finds_best_params(self, df_with_indicators):
        grid, best = optimize_strategy(df_with_indicators, "Reversion a la media (RSI)", timeframe="1d")
        assert best is not None
        assert "lower" in best and "upper" in best
        assert len(grid) > 0


class TestAIReport:
    def test_report_never_recommends(self, df_with_indicators):
        report = generate_market_report("BTC/USDT", df_with_indicators)
        forbidden_terms = ["compra ahora", "vende ahora", "te recomiendo comprar", "te recomiendo vender", "garantizado"]
        full_text = " ".join(report.indicadores_destacados + report.riesgos + report.escenarios + [report.resumen_texto]).lower()
        for term in forbidden_terms:
            assert term not in full_text

    def test_report_has_disclaimer(self, df_with_indicators):
        report = generate_market_report("BTC/USDT", df_with_indicators)
        assert "no constituye una prediccion" in report.resumen_texto


class TestAlerts:
    def test_no_alerts_on_flat_market(self):
        dates = pd.date_range("2024-01-01", periods=100, freq="D", tz="UTC")
        flat_close = np.full(100, 30000.0)
        df = pd.DataFrame({
            "open": flat_close, "high": flat_close * 1.001, "low": flat_close * 0.999,
            "close": flat_close, "volume": np.full(100, 1000.0),
        }, index=dates)
        cfg = load_config()
        df_ind = add_all_indicators(df, cfg)
        alerts = evaluate_alerts(df_ind, "BTC/USDT", AlertConfig())
        # en un mercado perfectamente plano no deberian dispararse alertas de volumen/volatilidad
        assert all(a.rule not in ("Volumen anómalo", "Volatilidad anómala") for a in alerts)


class TestEducation:
    def test_all_levels_have_explanations(self):
        for level in ["principiante", "intermedio", "avanzado"]:
            explanation = get_explanation("rsi", level)
            assert len(explanation) > 10

    def test_beginner_sees_fewer_indicators_than_advanced(self):
        assert len(LEVEL_DEFAULT_INDICATORS["principiante"]) < len(LEVEL_DEFAULT_INDICATORS["avanzado"])
