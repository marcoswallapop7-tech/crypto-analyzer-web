"""
export/exporters.py

Exportacion de resultados de backtesting a CSV, Excel y PDF.
Todo trabaja sobre datos ya calculados en memoria (equity curve +
metricas); no descarga ni consulta nada externo.
"""

import io
from dataclasses import asdict
from datetime import datetime

import pandas as pd
from fpdf import FPDF


def export_to_csv(result_df: pd.DataFrame) -> bytes:
    """Exporta la curva de capital (equity) y precios a CSV."""
    buffer = io.StringIO()
    result_df.to_csv(buffer)
    return buffer.getvalue().encode("utf-8")


def export_to_excel(result_df: pd.DataFrame, metrics, symbol: str, strategy_name: str) -> bytes:
    """Exporta metricas + curva de capital a un archivo Excel con dos hojas."""
    buffer = io.BytesIO()
    metrics_dict = asdict(metrics) if not isinstance(metrics, dict) else metrics
    metrics_df = pd.DataFrame(list(metrics_dict.items()), columns=["Metrica", "Valor"])

    with pd.ExcelWriter(buffer, engine="openpyxl") as writer:
        info_df = pd.DataFrame({
            "Campo": ["Activo", "Estrategia", "Fecha de exportacion"],
            "Valor": [symbol, strategy_name, datetime.now().strftime("%Y-%m-%d %H:%M")],
        })
        info_df.to_excel(writer, sheet_name="Resumen", index=False, startrow=0)
        metrics_df.to_excel(writer, sheet_name="Resumen", index=False, startrow=len(info_df) + 2)
        export_df = result_df.reset_index()
        # Excel no admite datetimes con timezone: se convierten a naive.
        for col in export_df.columns:
            if pd.api.types.is_datetime64_any_dtype(export_df[col]):
                export_df[col] = export_df[col].dt.tz_localize(None)
        export_df.to_excel(writer, sheet_name="Datos y curva de capital", index=False)

    return buffer.getvalue()


def export_full_report_to_pdf(symbol: str, timeframe: str, last_price: float, market_report, alerts: list) -> bytes:
    """
    Genera un informe PDF de "ficha completa": precio, interpretacion
    del asistente de analisis, niveles clave, riesgos y alertas activas.
    No incluye recomendaciones de inversion.
    """
    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Helvetica", "B", 16)
    pdf.cell(0, 10, f"Ficha completa - {symbol}", new_x="LMARGIN", new_y="NEXT")

    pdf.set_font("Helvetica", "", 11)
    pdf.cell(0, 8, f"Temporalidad: {timeframe}", new_x="LMARGIN", new_y="NEXT")
    pdf.cell(0, 8, f"Precio actual: {last_price:,.2f}", new_x="LMARGIN", new_y="NEXT")
    pdf.cell(0, 8, f"Fecha de generacion: {datetime.now().strftime('%Y-%m-%d %H:%M')}", new_x="LMARGIN", new_y="NEXT")
    pdf.ln(4)

    pdf.set_font("Helvetica", "B", 13)
    pdf.cell(0, 10, "Estado del mercado (interpretacion automatica)", new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 10)
    pdf.multi_cell(0, 6, f"Tendencia: {market_report.tendencia} | Fuerza: {market_report.fuerza_tendencia} | Volatilidad: {market_report.volatilidad}", new_x="LMARGIN", new_y="NEXT")
    pdf.ln(2)

    pdf.set_font("Helvetica", "B", 12)
    pdf.cell(0, 8, "Indicadores destacados", new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 10)
    for line in market_report.indicadores_destacados:
        pdf.multi_cell(0, 6, f"- {line}", new_x="LMARGIN", new_y="NEXT")
    pdf.ln(2)

    pdf.set_font("Helvetica", "B", 12)
    pdf.cell(0, 8, "Riesgos observados", new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 10)
    for line in market_report.riesgos:
        pdf.multi_cell(0, 6, f"- {line}", new_x="LMARGIN", new_y="NEXT")
    pdf.ln(2)

    pdf.set_font("Helvetica", "B", 12)
    pdf.cell(0, 8, "Escenarios a vigilar", new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 10)
    for line in market_report.escenarios:
        pdf.multi_cell(0, 6, f"- {line}", new_x="LMARGIN", new_y="NEXT")
    pdf.ln(2)

    if alerts:
        pdf.set_font("Helvetica", "B", 12)
        pdf.cell(0, 8, "Alertas activas", new_x="LMARGIN", new_y="NEXT")
        pdf.set_font("Helvetica", "", 10)
        for a in alerts:
            pdf.multi_cell(0, 6, f"- [{a.level}] {a.message}", new_x="LMARGIN", new_y="NEXT")
        pdf.ln(2)

    pdf.set_font("Helvetica", "I", 9)
    pdf.multi_cell(
        0, 5,
        "Este informe interpreta datos historicos y de mercado de forma automatica. "
        "No constituye asesoramiento financiero, no da garantias, y no es una recomendacion "
        "de compra o venta. Generado por Crypto Analyzer AI."
    )

    output = pdf.output()
    return bytes(output)


def export_to_pdf(result_df: pd.DataFrame, metrics, symbol: str, strategy_name: str, timeframe: str) -> bytes:
    """
    Genera un informe PDF sencillo con las metricas principales y un
    resumen de la evolucion del capital simulado.
    """
    metrics_dict = asdict(metrics) if not isinstance(metrics, dict) else metrics

    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Helvetica", "B", 16)
    pdf.cell(0, 10, "Informe de Backtesting - Crypto Analyzer", new_x="LMARGIN", new_y="NEXT")

    pdf.set_font("Helvetica", "", 11)
    pdf.cell(0, 8, f"Activo: {symbol}", new_x="LMARGIN", new_y="NEXT")
    pdf.cell(0, 8, f"Temporalidad: {timeframe}", new_x="LMARGIN", new_y="NEXT")
    pdf.cell(0, 8, f"Estrategia: {strategy_name}", new_x="LMARGIN", new_y="NEXT")
    pdf.cell(0, 8, f"Fecha de generacion: {datetime.now().strftime('%Y-%m-%d %H:%M')}", new_x="LMARGIN", new_y="NEXT")
    pdf.ln(4)

    pdf.set_font("Helvetica", "B", 13)
    pdf.cell(0, 10, "Metricas de rendimiento", new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 11)

    label_map = {
        "total_return_pct": "Rentabilidad de la estrategia (%)",
        "buy_hold_return_pct": "Rentabilidad Buy & Hold (%)",
        "win_rate_pct": "Win rate (%)",
        "profit_factor": "Profit factor",
        "max_drawdown_pct": "Drawdown maximo (%)",
        "sharpe_ratio": "Sharpe ratio",
        "sortino_ratio": "Sortino ratio",
        "calmar_ratio": "Calmar ratio",
        "cagr_pct": "CAGR (%)",
        "expectancy": "Expectancy (% por operacion)",
        "num_trades": "Numero de operaciones",
        "final_equity": "Capital final simulado",
    }

    for key, label in label_map.items():
        value = metrics_dict.get(key, "-")
        pdf.cell(100, 8, label)
        pdf.cell(0, 8, str(value), new_x="LMARGIN", new_y="NEXT")

    pdf.ln(4)
    pdf.set_font("Helvetica", "I", 9)
    pdf.multi_cell(
        0, 5,
        "Este informe es el resultado de una simulacion historica (backtest) y no "
        "constituye asesoramiento financiero ni garantiza resultados futuros. "
        "Generado automaticamente por Crypto Analyzer."
    )

    output = pdf.output()
    return bytes(output)
