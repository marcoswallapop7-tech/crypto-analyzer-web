"""
ui/charts.py

Construccion de graficos Plotly reutilizables: panel principal de
indicadores, volume profile, comparativa multi-activo y curva de
capital de backtesting. Centralizar esto aqui mantiene app.py legible.
"""

import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots


def build_main_chart(
    df: pd.DataFrame,
    colors: dict,
    show_sma: bool = True,
    show_ema: bool = True,
    show_bollinger: bool = False,
    show_ichimoku: bool = False,
    show_vwap: bool = False,
    show_supertrend: bool = False,
    show_donchian: bool = False,
    show_keltner: bool = False,
    show_rsi: bool = True,
    show_macd: bool = True,
    show_adx: bool = False,
    show_stoch_rsi: bool = False,
    fibonacci_levels: dict | None = None,
    pivot_levels: dict | None = None,
    support_resistance: dict | None = None,
) -> go.Figure:
    """Construye el panel principal: precio + overlays + subpaneles activados por el usuario."""

    rows = 1 + int(show_rsi) + int(show_macd) + int(show_adx) + int(show_stoch_rsi)
    row_heights = [0.5] + [0.5 / max(rows - 1, 1)] * (rows - 1) if rows > 1 else [1.0]

    titles = ["Precio"]
    if show_rsi:
        titles.append("RSI")
    if show_macd:
        titles.append("MACD")
    if show_adx:
        titles.append("ADX")
    if show_stoch_rsi:
        titles.append("Stochastic RSI")

    fig = make_subplots(
        rows=rows, cols=1, shared_xaxes=True,
        row_heights=row_heights, vertical_spacing=0.03,
        subplot_titles=titles,
    )

    fig.add_trace(
        go.Candlestick(
            x=df.index, open=df["open"], high=df["high"], low=df["low"], close=df["close"],
            name="Precio", showlegend=False,
            increasing_line_color=colors["up"], decreasing_line_color=colors["down"],
        ),
        row=1, col=1,
    )

    if show_sma and "sma" in df.columns:
        fig.add_trace(go.Scatter(x=df.index, y=df["sma"], name="SMA", line=dict(width=1.3, color=colors["gold"])), row=1, col=1)
    if show_ema and "ema" in df.columns:
        fig.add_trace(go.Scatter(x=df.index, y=df["ema"], name="EMA", line=dict(width=1.3, color=colors["primary"])), row=1, col=1)

    if show_bollinger and "bb_upper" in df.columns:
        fig.add_trace(go.Scatter(x=df.index, y=df["bb_upper"], name="BB superior", line=dict(width=1, color=colors["grid"])), row=1, col=1)
        fig.add_trace(go.Scatter(x=df.index, y=df["bb_lower"], name="BB inferior", line=dict(width=1, color=colors["grid"]), fill="tonexty"), row=1, col=1)

    if show_ichimoku and "ichimoku_a" in df.columns:
        fig.add_trace(go.Scatter(x=df.index, y=df["ichimoku_a"], name="Ichimoku A", line=dict(width=1, color=colors["primary"])), row=1, col=1)
        fig.add_trace(go.Scatter(x=df.index, y=df["ichimoku_b"], name="Ichimoku B", line=dict(width=1, color=colors["danger"]), fill="tonexty"), row=1, col=1)

    if show_vwap and "vwap" in df.columns:
        fig.add_trace(go.Scatter(x=df.index, y=df["vwap"], name="VWAP", line=dict(width=1.3, dash="dot", color=colors["gold"])), row=1, col=1)

    if show_supertrend and "supertrend" in df.columns:
        fig.add_trace(go.Scatter(x=df.index, y=df["supertrend"], name="Supertrend", line=dict(width=1.3, color=colors["primary"])), row=1, col=1)

    if show_donchian and "donchian_upper" in df.columns:
        fig.add_trace(go.Scatter(x=df.index, y=df["donchian_upper"], name="Donchian sup.", line=dict(width=1, dash="dash", color=colors["gold"])), row=1, col=1)
        fig.add_trace(go.Scatter(x=df.index, y=df["donchian_lower"], name="Donchian inf.", line=dict(width=1, dash="dash", color=colors["gold"])), row=1, col=1)

    if show_keltner and "keltner_upper" in df.columns:
        fig.add_trace(go.Scatter(x=df.index, y=df["keltner_upper"], name="Keltner sup.", line=dict(width=1, dash="dot", color=colors["danger"])), row=1, col=1)
        fig.add_trace(go.Scatter(x=df.index, y=df["keltner_lower"], name="Keltner inf.", line=dict(width=1, dash="dot", color=colors["danger"])), row=1, col=1)

    if fibonacci_levels:
        for label, price in fibonacci_levels.items():
            fig.add_hline(
                y=price, line_dash="dot", line_color=colors["gold"], opacity=0.5,
                annotation_text=f"Fib {label}", annotation_position="right", row=1, col=1,
            )

    if pivot_levels:
        for label, price in pivot_levels.items():
            is_pivot = label == "Pivot"
            fig.add_hline(
                y=price, line_dash="solid" if is_pivot else "dot",
                line_color=colors["text"] if is_pivot else colors["grid"], opacity=0.5 if is_pivot else 0.3,
                annotation_text=label, annotation_position="left", row=1, col=1,
            )

    if support_resistance:
        for r in support_resistance.get("resistances", []):
            fig.add_hline(y=r, line_dash="dash", line_color=colors["danger"], opacity=0.4, row=1, col=1)
        for s in support_resistance.get("supports", []):
            fig.add_hline(y=s, line_dash="dash", line_color=colors["up"], opacity=0.4, row=1, col=1)

    current_row = 2
    if show_rsi and "rsi" in df.columns:
        fig.add_trace(go.Scatter(x=df.index, y=df["rsi"], name="RSI", line=dict(width=1.3, color=colors["primary"])), row=current_row, col=1)
        fig.add_hline(y=70, line_dash="dot", line_color=colors["danger"], row=current_row, col=1)
        fig.add_hline(y=30, line_dash="dot", line_color=colors["primary"], row=current_row, col=1)
        current_row += 1

    if show_macd and "macd" in df.columns:
        fig.add_trace(go.Scatter(x=df.index, y=df["macd"], name="MACD", line=dict(width=1.3, color=colors["primary"])), row=current_row, col=1)
        fig.add_trace(go.Scatter(x=df.index, y=df["macd_signal"], name="Señal", line=dict(width=1.3, color=colors["gold"])), row=current_row, col=1)
        fig.add_trace(go.Bar(x=df.index, y=df["macd_hist"], name="Histograma", marker_color=colors["grid"]), row=current_row, col=1)
        current_row += 1

    if show_adx and "adx" in df.columns:
        fig.add_trace(go.Scatter(x=df.index, y=df["adx"], name="ADX", line=dict(width=1.3, color=colors["text"])), row=current_row, col=1)
        fig.add_hline(y=25, line_dash="dot", line_color=colors["gold"], row=current_row, col=1)
        current_row += 1

    if show_stoch_rsi and "stoch_rsi_k" in df.columns:
        fig.add_trace(go.Scatter(x=df.index, y=df["stoch_rsi_k"], name="%K", line=dict(width=1.3, color=colors["primary"])), row=current_row, col=1)
        fig.add_trace(go.Scatter(x=df.index, y=df["stoch_rsi_d"], name="%D", line=dict(width=1.3, color=colors["gold"])), row=current_row, col=1)
        fig.add_hline(y=80, line_dash="dot", line_color=colors["danger"], row=current_row, col=1)
        fig.add_hline(y=20, line_dash="dot", line_color=colors["primary"], row=current_row, col=1)

    fig.update_layout(
        height=250 * rows + 250,
        margin=dict(t=40, b=10),
        paper_bgcolor=colors["bg"],
        plot_bgcolor=colors["bg"],
        font=dict(color=colors["text"]),
        legend=dict(orientation="h", yanchor="bottom", y=1.02),
        xaxis_rangeslider_visible=False,
    )
    fig.update_xaxes(
        gridcolor=colors["grid"],
        rangeselector=dict(
            buttons=[
                dict(count=7, label="7d", step="day", stepmode="backward"),
                dict(count=30, label="30d", step="day", stepmode="backward"),
                dict(count=90, label="90d", step="day", stepmode="backward"),
                dict(step="all", label="Todo"),
            ]
        ),
        row=1, col=1,
    )
    fig.update_yaxes(gridcolor=colors["grid"])
    return fig


def add_signal_markers(fig: go.Figure, df: pd.DataFrame, signal: pd.Series, colors: dict, row: int = 1) -> go.Figure:
    """
    Superpone marcadores de entrada/salida de una estrategia sobre el
    grafico de precio ya construido. Son señales de backtesting sobre
    datos historicos (no ordenes reales ni recomendaciones).
    """
    position = signal.reindex(df.index).fillna(0)
    entries = (position == 1) & (position.shift(1).fillna(0) == 0)
    exits = (position == 0) & (position.shift(1).fillna(0) == 1)

    if entries.any():
        fig.add_trace(
            go.Scatter(
                x=df.index[entries], y=df.loc[entries, "low"] * 0.99,
                mode="markers", name="Entrada (backtest)",
                marker=dict(symbol="triangle-up", size=10, color=colors["up"]),
            ),
            row=row, col=1,
        )
    if exits.any():
        fig.add_trace(
            go.Scatter(
                x=df.index[exits], y=df.loc[exits, "high"] * 1.01,
                mode="markers", name="Salida (backtest)",
                marker=dict(symbol="triangle-down", size=10, color=colors["down"]),
            ),
            row=row, col=1,
        )
    return fig


def build_volume_chart(df: pd.DataFrame, colors: dict) -> go.Figure:
    fig = go.Figure()
    fig.add_trace(go.Bar(x=df.index, y=df["volume"], name="Volumen", marker_color=colors["primary"]))
    if "volume_sma" in df.columns:
        fig.add_trace(go.Scatter(x=df.index, y=df["volume_sma"], name="Media volumen (20)", line=dict(color=colors["gold"])))
    fig.update_layout(
        height=280, margin=dict(t=20, b=10),
        paper_bgcolor=colors["bg"], plot_bgcolor=colors["bg"], font=dict(color=colors["text"]),
    )
    fig.update_xaxes(gridcolor=colors["grid"])
    fig.update_yaxes(gridcolor=colors["grid"])
    return fig


def build_volume_profile_chart(vp_df: pd.DataFrame, colors: dict) -> go.Figure:
    fig = go.Figure()
    fig.add_trace(go.Bar(
        y=vp_df["price"], x=vp_df["volume"], orientation="h",
        marker_color=colors["primary"], name="Volume Profile",
    ))
    fig.update_layout(
        height=500, margin=dict(t=20, b=10),
        paper_bgcolor=colors["bg"], plot_bgcolor=colors["bg"], font=dict(color=colors["text"]),
        yaxis_title="Precio", xaxis_title="Volumen acumulado",
    )
    fig.update_xaxes(gridcolor=colors["grid"])
    fig.update_yaxes(gridcolor=colors["grid"])
    return fig


def build_comparison_chart(price_series: dict, colors: dict) -> go.Figure:
    """
    Compara varios activos normalizando su precio a variacion porcentual
    desde el inicio del periodo cargado, para poder verlos en la misma escala.
    """
    fig = go.Figure()
    palette = [colors["primary"], colors["gold"], colors["danger"], "#6E8FA8", "#A87FC9", "#E0A458"]
    for i, (symbol, series) in enumerate(price_series.items()):
        normalized = (series / series.iloc[0] - 1) * 100
        fig.add_trace(go.Scatter(
            x=series.index, y=normalized, name=symbol,
            line=dict(width=2, color=palette[i % len(palette)]),
        ))
    fig.update_layout(
        height=450, margin=dict(t=30, b=10),
        paper_bgcolor=colors["bg"], plot_bgcolor=colors["bg"], font=dict(color=colors["text"]),
        yaxis_title="Variacion (%)",
        legend=dict(orientation="h", yanchor="bottom", y=1.02),
    )
    fig.update_xaxes(gridcolor=colors["grid"])
    fig.update_yaxes(gridcolor=colors["grid"])
    return fig


def build_heatmap_chart(heatmap_df: pd.DataFrame, colors: dict) -> go.Figure:
    """
    Heatmap de mercado: un rectangulo (treemap) por activo, tamaño segun
    volumen 24h y color segun variacion 24h (verde = sube, rojo = baja).
    """
    df = heatmap_df.copy()
    df["abs_volume"] = df["volume_24h_quote"].abs().fillna(1)
    fig = go.Figure(go.Treemap(
        labels=df["label"],
        parents=[""] * len(df),
        values=df["abs_volume"],
        marker=dict(
            colors=df["change_24h_pct"],
            colorscale=[[0, colors["down"]], [0.5, colors["grid"]], [1, colors["up"]]],
            cmid=0,
        ),
        text=[f"{c:+.2f}%" for c in df["change_24h_pct"]],
        textinfo="label+text",
    ))
    fig.update_layout(
        height=420, margin=dict(t=20, b=10, l=10, r=10),
        paper_bgcolor=colors["bg"], font=dict(color=colors["text"]),
    )
    return fig


def build_sentiment_chart(summary: dict, colors: dict) -> go.Figure:
    """Grafico de barras simple con el desglose de sentimiento de las noticias."""
    fig = go.Figure(go.Bar(
        x=["Alcista", "Neutral", "Bajista"],
        y=[summary["Alcista"], summary["Neutral"], summary["Bajista"]],
        marker_color=[colors["up"], colors["grid"], colors["down"]],
    ))
    fig.update_layout(
        height=260, margin=dict(t=20, b=10),
        paper_bgcolor=colors["bg"], plot_bgcolor=colors["bg"], font=dict(color=colors["text"]),
    )
    fig.update_xaxes(gridcolor=colors["grid"])
    fig.update_yaxes(gridcolor=colors["grid"])
    return fig


def build_equity_chart(result_df: pd.DataFrame, colors: dict) -> go.Figure:
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=result_df.index, y=result_df["equity"], name="Estrategia", line=dict(color=colors["primary"], width=2.2)))
    fig.add_trace(go.Scatter(x=result_df.index, y=result_df["buy_hold_equity"], name="Comprar y mantener", line=dict(color=colors["gold"], width=2, dash="dot")))
    fig.update_layout(
        height=380, margin=dict(t=30, b=10), title="Evolucion del capital simulado",
        paper_bgcolor=colors["bg"], plot_bgcolor=colors["bg"], font=dict(color=colors["text"]),
        legend=dict(orientation="h", yanchor="bottom", y=1.02),
    )
    fig.update_xaxes(gridcolor=colors["grid"])
    fig.update_yaxes(gridcolor=colors["grid"])
    return fig
