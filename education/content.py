"""
education/content.py

Contenido educativo integrado: explicaciones de cada indicador y
concepto, adaptadas a 3 niveles de experiencia. Es contenido estatico
(no generado dinamicamente) para garantizar que sea siempre preciso.
"""

# Cada entrada: clave tecnica -> {nivel: explicacion}
INDICATOR_EXPLANATIONS = {
    "rsi": {
        "principiante": "El RSI mide si un activo ha subido o bajado \"demasiado rapido\" recientemente, en una escala de 0 a 100. Por encima de 70 se considera que puede haber subido mucho en poco tiempo; por debajo de 30, que puede haber bajado mucho.",
        "intermedio": "El RSI (Relative Strength Index) compara la magnitud de las subidas recientes frente a las bajadas en una ventana de tiempo (normalmente 14 periodos). Valores >70 indican sobrecompra, <30 sobreventa — aunque en tendencias fuertes puede mantenerse en esas zonas mucho tiempo.",
        "avanzado": "RSI = 100 - (100 / (1 + RS)), donde RS es la media de ganancias / media de perdidas en N periodos (suavizado de Wilder). Util para detectar divergencias precio-momentum, no solo niveles absolutos de sobrecompra/sobreventa.",
    },
    "macd": {
        "principiante": "El MACD compara dos medias del precio (una rapida y una lenta) para detectar cambios de dirección. Cuando la línea rápida cruza por encima de la lenta, se suele interpretar como una señal de fuerza alcista.",
        "intermedio": "MACD = EMA(12) - EMA(26). Se compara contra su propia media (línea de señal, EMA 9) para generar cruces. El histograma muestra la distancia entre ambas líneas — util para ver si el momentum se acelera o desacelera.",
        "avanzado": "Indicador de momentum basado en la convergencia/divergencia de dos EMAs. Las divergencias entre el histograma MACD y el precio (nuevos máximos de precio sin nuevos máximos de MACD) son mas relevantes que los simples cruces de líneas.",
    },
    "adx": {
        "principiante": "El ADX mide si hay una tendencia clara (arriba o abajo), no en qué dirección. Por encima de 25 suele indicar que sí hay una tendencia fuerte; por debajo, que el mercado se mueve más lateral.",
        "intermedio": "ADX (Average Directional Index) se calcula a partir de +DI y -DI (movimiento direccional positivo/negativo). Un ADX creciente por encima de 25 confirma fuerza de tendencia; no indica dirección por sí solo — para eso se usa junto a +DI/-DI.",
        "avanzado": "Deriva del rango direccional suavizado (Wilder). Valores >40 indican tendencia muy fuerte (cuidado con entradas tardías); el cruce de +DI/-DI junto a ADX creciente es una confirmación clásica de sistemas de seguimiento de tendencia.",
    },
    "bollinger": {
        "principiante": "Las Bandas de Bollinger forman un \"canal\" alrededor del precio que se ensancha cuando hay más volatilidad y se estrecha cuando hay menos. Un canal muy estrecho suele preceder a movimientos más fuertes.",
        "intermedio": "Banda media = SMA(20); bandas superior/inferior = media ± 2 desviaciones estándar. El \"squeeze\" (ancho de banda muy bajo respecto a su historial) es una señal clásica de que se aproxima un movimiento de volatilidad.",
        "avanzado": "El %B normaliza la posición del precio dentro de las bandas (0-1). El bandwidth ((upper-lower)/mid) permite comparar compresión de volatilidad entre activos y periodos de forma objetiva.",
    },
    "ichimoku": {
        "principiante": "Ichimoku es un sistema completo con varias líneas que muestran tendencia, momentum y zonas de soporte/resistencia (la \"nube\") a la vez. Precio por encima de la nube = sesgo alcista; por debajo = sesgo bajista.",
        "intermedio": "Compuesto por Tenkan-sen (conversión), Kijun-sen (base), Senkou Span A/B (la nube, proyectada 26 periodos adelante) y Chikou Span (rezagada). La nube actúa como soporte/resistencia dinámica.",
        "avanzado": "El grosor de la nube refleja volatilidad esperada; cruces Tenkan/Kijun dentro de la nube son señales más débiles que fuera de ella. Chikou Span cruzando el precio pasado confirma momentum.",
    },
    "vwap": {
        "principiante": "El VWAP es el precio medio al que se ha negociado un activo, ponderado por cuánto volumen se movió a cada precio. Sirve como referencia de \"precio justo\" reciente.",
        "intermedio": "VWAP = Σ(precio típico × volumen) / Σ(volumen) sobre una ventana. Muy usado por operadores institucionales como referencia de ejecución; el precio alejándose mucho del VWAP puede indicar sobreextensión.",
        "avanzado": "El VWAP clásico intradía se reinicia cada sesión; esta app usa una variante \"rolling\" sobre N periodos, más útil en temporalidades distintas a diario. Las bandas de desviación estándar sobre VWAP se usan como zonas de reversión.",
    },
    "supertrend": {
        "principiante": "Supertrend dibuja una línea por encima o por debajo del precio que cambia de lado cuando la tendencia cambia, ayudando a ver de forma visual si el mercado está \"a favor\" o \"en contra\".",
        "intermedio": "Se calcula a partir del ATR: banda = precio medio ± multiplicador × ATR. Cuando el precio cruza la banda, el indicador cambia de dirección — es un indicador de seguimiento de tendencia, no anticipatorio.",
        "avanzado": "Sensible a los parámetros (periodo ATR y multiplicador): periodos cortos generan más señales (y más falsas); es habitual combinarlo con un filtro de tendencia (ej. ADX) para reducir whipsaws en mercados laterales.",
    },
    "obv": {
        "principiante": "El OBV suma o resta el volumen de cada vela según si el precio subió o bajó, para ver si \"el dinero\" está entrando o saliendo de un activo en conjunto.",
        "intermedio": "On Balance Volume acumula volumen con signo. Divergencias entre OBV y precio (precio sube pero OBV no acompaña) pueden anticipar debilidad en el movimiento.",
        "avanzado": "Indicador acumulativo sensible al punto de partida; se usa mejor en su forma relativa (pendiente, cruces con su media móvil) que en su valor absoluto.",
    },
    "mfi": {
        "principiante": "El MFI es parecido al RSI pero teniendo en cuenta también el volumen, no solo el precio. Ayuda a ver si el dinero está entrando o saliendo con fuerza de un activo.",
        "intermedio": "Money Flow Index pondera el precio típico por volumen antes de calcular un oscilador tipo RSI. >80 sobrecompra de flujo, <20 sobreventa de flujo.",
        "avanzado": "Al incorporar volumen, el MFI puede divergir del RSI puro de precio; divergencias MFI-precio con volumen decreciente son una señal de agotamiento de tendencia más robusta que el RSI solo.",
    },
    "williams_r": {
        "principiante": "Williams %R mide qué tan cerca está el precio actual de los máximos o mínimos recientes, en una escala invertida de 0 a -100.",
        "intermedio": "Similar al Estocástico pero invertido: valores entre 0 y -20 indican cierre cerca del máximo del rango reciente (posible sobrecompra); entre -80 y -100, cerca del mínimo (posible sobreventa).",
        "avanzado": "Muy sensible y ruidoso en mercados laterales; se usa mejor combinado con un filtro de tendencia o en temporalidades más altas para reducir señales falsas.",
    },
    "donchian": {
        "principiante": "El Canal de Donchian marca el máximo y el mínimo de los últimos N periodos, mostrando el rango en el que se ha movido el precio recientemente.",
        "intermedio": "Base de los sistemas de \"ruptura de canal\" clásicos (turtle trading): comprar en nuevo máximo de N periodos, vender en nuevo mínimo. Sin filtro adicional, genera muchas señales falsas en rango.",
        "avanzado": "La anchura del canal es un proxy simple de volatilidad; combinarlo con ATR o ADX como filtro de tendencia reduce las rupturas falsas típicas en mercados laterales.",
    },
    "keltner": {
        "principiante": "El Canal de Keltner es similar a las Bandas de Bollinger pero usa el ATR (volatilidad media) en vez de la desviación estándar para definir su ancho.",
        "intermedio": "Banda media = EMA; bandas = EMA ± multiplicador × ATR. Al usar ATR en vez de desviación estándar, reacciona de forma distinta a Bollinger ante velas atípicas (outliers).",
        "avanzado": "La combinación Bollinger + Keltner (\"TTM Squeeze\") detecta compresión de volatilidad cuando Bollinger queda dentro de Keltner, un patrón clásico de anticipación de rupturas.",
    },
    "cmf": {
        "principiante": "El CMF mide si la presión de compra o de venta domina en un periodo reciente, combinando dónde cierra el precio dentro de su rango diario con el volumen.",
        "intermedio": "Chaikin Money Flow oscila entre -1 y 1. Valores sostenidos por encima de 0 sugieren presión compradora; por debajo de 0, presión vendedora.",
        "avanzado": "Sensible a la posición del cierre dentro del rango high-low de cada vela (Money Flow Multiplier); en velas con rango muy estrecho el CMF puede dar lecturas poco fiables.",
    },
}

LEVEL_LABELS = {
    "principiante": "🟢 Principiante",
    "intermedio": "🟡 Intermedio",
    "avanzado": "🔴 Avanzado",
}

# Que indicadores/paneles se muestran por defecto en cada nivel.
LEVEL_DEFAULT_INDICATORS = {
    "principiante": {"sma", "ema", "rsi", "macd"},
    "intermedio": {"sma", "ema", "rsi", "macd", "bollinger", "adx", "volume"},
    "avanzado": set(INDICATOR_EXPLANATIONS.keys()) | {"volume", "volume_profile", "fibonacci", "pivots", "support_resistance"},
}

GLOSSARY_INTRO = {
    "principiante": (
        "Estás en modo Principiante: verás solo los indicadores más comunes, con explicaciones "
        "sencillas junto a cada gráfico. Puedes cambiar de nivel en cualquier momento desde la barra lateral."
    ),
    "intermedio": (
        "Estás en modo Intermedio: tienes acceso a más indicadores, comparativas y estadísticas de "
        "backtesting, con explicaciones algo más técnicas."
    ),
    "avanzado": (
        "Estás en modo Avanzado: todos los indicadores, todas las estadísticas y configuración "
        "totalmente personalizable, sin explicaciones de por medio salvo que las pidas."
    ),
}


def get_explanation(indicator_key: str, level: str = "intermedio") -> str:
    """Devuelve la explicacion de un indicador para el nivel de experiencia dado."""
    entry = INDICATOR_EXPLANATIONS.get(indicator_key)
    if not entry:
        return ""
    return entry.get(level, entry.get("intermedio", ""))
