"""
tests/test_ui_integration.py

Tests de integracion de la interfaz completa (app.py + ui/sections/*)
usando streamlit.testing.AppTest. Hasta ahora esta verificacion se
hacia manualmente durante el desarrollo y no quedaba como test
persistente - este archivo cierra ese hueco (ver docs/AUDIT.md,
hallazgo #3).

Los datos de mercado se simulan (mock) porque estos tests deben poder
correr en CI sin depender de acceso a internet ni de que Binance este
disponible en el momento de la ejecucion.
"""

import sys
import os
from pathlib import Path
from unittest.mock import patch

import numpy as np
import pandas as pd
import pytest

sys.path.append(str(Path(__file__).resolve().parent.parent))

PROJECT_ROOT = Path(__file__).resolve().parent.parent


@pytest.fixture
def fake_ohlcv():
    np.random.seed(3)
    n = 300
    dates = pd.date_range("2024-01-01", periods=n, freq="D", tz="UTC")
    close = 40000 * (1 + np.random.normal(0.0004, 0.02, n)).cumprod()
    return pd.DataFrame({
        "open": close * 0.998, "high": close * 1.008, "low": close * 0.992,
        "close": close, "volume": np.random.uniform(1000, 5000, n),
    }, index=dates)


@pytest.fixture
def fake_tickers():
    return {
        "BTC/USDT": {"last": 65000, "percentage": 3.2, "quoteVolume": 9e8, "high": 66000, "low": 63000},
        "ETH/USDT": {"last": 3400, "percentage": -1.8, "quoteVolume": 4e8, "high": 3500, "low": 3350},
    }


@pytest.fixture
def isolated_data_dir(tmp_path, monkeypatch):
    """Aisla la DB/config de cada test en un directorio temporal (evita interferencias entre tests)."""
    monkeypatch.setenv("CRYPTO_ANALYZER_DATA_DIR", str(tmp_path))
    return tmp_path


class _AppSession:
    """Mantiene el mock de datos de mercado activo durante todo el test,
    para que las interacciones posteriores (set_value().run()) tambien
    usen datos simulados en vez de intentar red real."""

    def __init__(self, fake_ohlcv, fake_tickers):
        self._patchers = [
            patch("data.fetcher.fetch_ohlcv_cached", side_effect=lambda *a, **k: (fake_ohlcv, None, False)),
            patch("data.rankings.fetch_tickers_safe", side_effect=lambda *a, **k: (fake_tickers, None)),
        ]

    def __enter__(self):
        for p in self._patchers:
            p.start()
        from streamlit.testing.v1 import AppTest
        original_cwd = os.getcwd()
        os.chdir(PROJECT_ROOT)
        self._original_cwd = original_cwd
        at = AppTest.from_file("app.py", default_timeout=90)
        at.run()
        return at

    def __exit__(self, *exc_info):
        os.chdir(self._original_cwd)
        for p in self._patchers:
            p.stop()


def _run_app(fake_ohlcv, fake_tickers):
    """Ejecuta la app una sola vez y devuelve el resultado (para tests que no interactuan mas)."""
    with _AppSession(fake_ohlcv, fake_tickers) as at:
        return at


class TestAppStartsWithoutErrors:
    def test_no_exceptions_on_first_run(self, fake_ohlcv, fake_tickers, isolated_data_dir):
        at = _run_app(fake_ohlcv, fake_tickers)
        assert not at.exception, f"La app lanzo una excepcion: {[e.message for e in at.exception]}"

    def test_no_error_messages_on_screen(self, fake_ohlcv, fake_tickers, isolated_data_dir):
        at = _run_app(fake_ohlcv, fake_tickers)
        assert not at.error, f"La app mostro st.error: {[e.value for e in at.error]}"

    def test_all_tabs_render_for_default_level(self, fake_ohlcv, fake_tickers, isolated_data_dir):
        at = _run_app(fake_ohlcv, fake_tickers)
        # Nivel por defecto "intermedio": 6 pestañas principales + 3 sub-pestañas
        # del Laboratorio + 3 pestañas de la barra lateral (Datos/Indicadores/Config) = 12
        assert len(at.tabs) == 12

    def test_title_is_present(self, fake_ohlcv, fake_tickers, isolated_data_dir):
        at = _run_app(fake_ohlcv, fake_tickers)
        titles = [t.value for t in at.title]
        assert any("Crypto Analyzer" in t for t in titles)


class TestExperienceLevelChangesUI:
    def test_beginner_level_shows_fewer_tabs(self, fake_ohlcv, fake_tickers, isolated_data_dir):
        with _AppSession(fake_ohlcv, fake_tickers) as at:
            level_radio = at.sidebar.radio[0]
            level_radio.set_value("principiante").run()
            assert not at.exception
            # Principiante: 3 pestañas principales + 1 sub-pestaña del Laboratorio
            # (sin comparador/optimizador) + 3 de la barra lateral = 7
            assert len(at.tabs) == 7

    def test_advanced_level_shows_all_tabs(self, fake_ohlcv, fake_tickers, isolated_data_dir):
        with _AppSession(fake_ohlcv, fake_tickers) as at:
            level_radio = at.sidebar.radio[0]
            level_radio.set_value("avanzado").run()
            assert not at.exception
            assert len(at.tabs) == 12


class TestMetricsRenderWithData:
    def test_dashboard_shows_price_metrics(self, fake_ohlcv, fake_tickers, isolated_data_dir):
        at = _run_app(fake_ohlcv, fake_tickers)
        assert len(at.metric) > 0, "El dashboard deberia mostrar al menos una tarjeta de metrica"


class TestDatabasePersistsAcrossRerun:
    def test_running_twice_does_not_crash(self, fake_ohlcv, fake_tickers, isolated_data_dir):
        """Verifica que re-ejecutar la app (como al recargar la pagina) no rompe la inicializacion de la DB."""
        at1 = _run_app(fake_ohlcv, fake_tickers)
        assert not at1.exception
        at2 = _run_app(fake_ohlcv, fake_tickers)
        assert not at2.exception
