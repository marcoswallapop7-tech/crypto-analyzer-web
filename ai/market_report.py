"""
ai/market_report.py

"Asistente de analisis": interpreta en lenguaje sencillo los indicadores
ya calculados para un activo. Es un sistema experto BASADO EN REGLAS
(no conecta a ningun LLM externo ni genera predicciones): traduce
valores numericos de indicadores a explicaciones legibles, describe el
estado tecnico reciente y señala niveles/riesgos a vigilar.

Principios de diseño (importantes, no romper):
- NUNCA recomienda comprar/vender ni da objetivos de precio como si
  fueran una prediccion.
- Todo lo que dice se basa en datos ya visibles en los graficos; no
  añade informacion nueva, solo la resume y explica.
- Los "escenarios" son condicionales y descriptivos ("si X indicador
  hace Y, historicamente se interpreta como Z"), nunca afirmaciones
  sobre el futuro.
"""

from dataclasses import dataclass

import pandas as pd

from indicators.ta_indicators import detect_market_state, detect_support_resistance, calculate_pivot_points


@dataclass
class MarketReport:
    symbol: str
    estado_general: str
    tendencia: str
    fuerza_tendencia: str
    volatilidad: str
    indicadores_destacados: list
    niveles_clave: dict
    riesgos: list
    escenarios: list
    resumen_texto: str


def _describe_rsi(rsi: float) -> str | None:
    if pd.isna(rsi):
        return None
    if rsi >= 70:
        return f"El RSI esta en {rsi:.0f}, en zona de sobrecompra (>70): el activo ha subido con fuerza en poco tiempo."
    if rsi <= 30:
        return f"El RSI esta en {rsi:.0f}, en zona de sobreventa (<30): el activo ha caido con fuerza en poco tiempo."
    return None


def _describe_macd(macd: float, macd_signal: float) -> str | None:
    if pd.isna(macd) or pd.isna(macd_signal):
        return None
    if macd > macd_signal:
        return "El MACD esta por encima de su linea de señal, lo que suele leerse como momentum alcista a corto plazo."
    return "El MACD esta por debajo de su linea de señal, lo que suele leerse como momentum bajista a corto plazo."


def _describe_adx(adx: float) -> str | None:
    if pd.isna(adx):
        return None
    if adx > 40:
        return f"El ADX esta en {adx:.0f}, señal de tendencia muy fuerte (por encima de 40)."
    if adx > 25:
        return f"El ADX esta en {adx:.0f}, señal de tendencia moderada-fuerte."
    return f"El ADX esta en {adx:.0f}, por debajo de 25: no hay una tendencia direccional clara segun este indicador."


def _describe_bollinger(bb_width_percentile: float | None) -> str | None:
    if bb_width_percentile is None:
        return None
    if bb_width_percentile < 20:
        return "Las Bandas de Bollinger estan muy estrechas en comparacion con su historial reciente: suele preceder a movimientos de volatilidad mas fuertes (en cualquier direccion)."
    return None


def _describe_mfi(mfi: float) -> str | None:
    if pd.isna(mfi):
        return None
    if mfi >= 80:
        return f"El Money Flow Index esta en {mfi:.0f}, sugiriendo entrada fuerte de dinero reciente (posible sobrecompra de flujo)."
    if mfi <= 20:
        return f"El Money Flow Index esta en {mfi:.0f}, sugiriendo salida fuerte de dinero reciente (posible sobreventa de flujo)."
    return None


def generate_market_report(symbol: str, df: pd.DataFrame) -> MarketReport:
    """
    Construye un informe interpretativo a partir de un DataFrame ya
    enriquecido con indicadores (ver indicators/ta_indicators.py).
    """
    last = df.iloc[-1]
    state = detect_market_state(df)
    sr = detect_support_resistance(df)
    pivots = calculate_pivot_points(df)

    # --- Volatilidad, en terminos relativos al propio historial del activo ---
    returns_std = df["close"].pct_change().std() * 100
    atr_pct = (last.get("atr", 0) / last["close"] * 100) if last["close"] else 0
    if returns_std > 4:
        volatilidad = f"Alta (variacion diaria tipica de {returns_std:.1f}%, ATR ~{atr_pct:.1f}% del precio)."
    elif returns_std > 2:
        volatilidad = f"Media (variacion diaria tipica de {returns_std:.1f}%, ATR ~{atr_pct:.1f}% del precio)."
    else:
        volatilidad = f"Baja (variacion diaria tipica de {returns_std:.1f}%, ATR ~{atr_pct:.1f}% del precio)."

    # --- Indicadores destacados: solo se listan los que dicen algo notable ahora mismo ---
    bb_width = df["bb_width"].dropna()
    bb_percentile = float((bb_width < bb_width.iloc[-1]).mean() * 100) if len(bb_width) > 20 else None

    candidatos = [
        _describe_rsi(last.get("rsi")),
        _describe_macd(last.get("macd"), last.get("macd_signal")),
        _describe_adx(last.get("adx")),
        _describe_bollinger(bb_percentile),
        _describe_mfi(last.get("mfi")),
    ]
    indicadores_destacados = [c for c in candidatos if c]
    if not indicadores_destacados:
        indicadores_destacados = ["Ningun indicador esta en un extremo notable ahora mismo; lecturas dentro de rangos habituales."]

    # --- Niveles clave: soporte/resistencia mas cercanos + pivot points ---
    close = last["close"]
    resistencias_cercanas = [r for r in sr["resistances"] if r > close]
    soportes_cercanos = [s for s in sr["supports"] if s < close]
    niveles_clave = {
        "resistencia_mas_cercana": min(resistencias_cercanas) if resistencias_cercanas else None,
        "soporte_mas_cercano": max(soportes_cercanos) if soportes_cercanos else None,
        "pivot_point": pivots["Pivot"],
    }

    # --- Riesgos observados (descriptivos, no alarmistas) ---
    riesgos = []
    if state["is_consolidating"]:
        riesgos.append("El activo esta en una fase de consolidacion con rango estrecho: los movimientos de ruptura (en cualquier direccion) suelen ser mas bruscos de lo habitual.")
    if not pd.isna(last.get("rsi", float("nan"))) and last["rsi"] >= 75:
        riesgos.append("RSI en zona de sobrecompra extrema: historicamente aumenta la probabilidad de una correccion o pausa, aunque no la garantiza.")
    if not pd.isna(last.get("rsi", float("nan"))) and last["rsi"] <= 25:
        riesgos.append("RSI en zona de sobreventa extrema: historicamente puede preceder a un rebote, aunque tambien puede seguir cayendo.")
    if volatilidad.startswith("Alta"):
        riesgos.append("Volatilidad reciente elevada: los movimientos de precio pueden ser mas amplios y rapidos de lo habitual.")
    if not riesgos:
        riesgos.append("No se observan señales de riesgo tecnico destacado con los indicadores actuales.")

    # --- Escenarios: SIEMPRE condicionales, nunca una prediccion afirmativa ---
    escenarios = []
    if state["possible_breakout_up"]:
        escenarios.append("Si el precio supera con volumen la parte alta del rango de consolidacion actual, tecnicamente se interpretaria como una ruptura alcista.")
    if state["possible_breakout_down"]:
        escenarios.append("Si el precio pierde con volumen la parte baja del rango de consolidacion actual, tecnicamente se interpretaria como una ruptura bajista.")
    if state["is_trending"]:
        escenarios.append(f"Si la tendencia actual ({state['trend_label'].lower()}) se mantiene, los indicadores de seguimiento de tendencia (EMA/SMA, Supertrend) seguirian en su direccion actual.")
    if niveles_clave["resistencia_mas_cercana"]:
        escenarios.append(f"La resistencia tecnica mas cercana esta en torno a {niveles_clave['resistencia_mas_cercana']:.2f}; una reaccion del precio ahi seria un punto a vigilar.")
    if niveles_clave["soporte_mas_cercano"]:
        escenarios.append(f"El soporte tecnico mas cercano esta en torno a {niveles_clave['soporte_mas_cercano']:.2f}; una reaccion del precio ahi seria un punto a vigilar.")
    if not escenarios:
        escenarios.append("No hay niveles o patrones destacados que generen escenarios claros a vigilar ahora mismo.")

    # --- Resumen en texto plano ---
    resumen_texto = (
        f"{symbol}: {state['trend_label']}. Volatilidad: {volatilidad} "
        f"{'Se observan ' + str(len(indicadores_destacados)) + ' señales tecnicas destacadas.' if indicadores_destacados else ''} "
        "Este resumen interpreta datos historicos y no constituye una prediccion ni una recomendacion de inversion."
    )

    return MarketReport(
        symbol=symbol,
        estado_general=state["trend_label"],
        tendencia=state["trend_label"],
        fuerza_tendencia=f"ADX {state['adx_value']:.1f}" if state["adx_value"] is not None else "No disponible",
        volatilidad=volatilidad,
        indicadores_destacados=indicadores_destacados,
        niveles_clave=niveles_clave,
        riesgos=riesgos,
        escenarios=escenarios,
        resumen_texto=resumen_texto,
    )
