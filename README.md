# 📊 Crypto Analyzer AI

Plataforma profesional de análisis de criptomonedas: indicadores técnicos
avanzados, backtesting con laboratorio de estrategias, un asistente de
análisis basado en reglas, noticias con sentimiento, alertas inteligentes,
rankings/heatmap de mercado y una ficha completa por activo — todo
adaptado a 3 niveles de experiencia (principiante / intermedio / avanzado).

**Esta app nunca ejecuta operaciones ni se conecta a ninguna cuenta de
exchange.** Solo lee datos públicos de mercado y analiza/simula sobre
datos históricos. Ningún informe generado (ni el del asistente de
análisis, ni las alertas, ni las noticias) constituye asesoramiento
financiero ni una recomendación de inversión.

---

## Funciones

### 📈 Análisis y gráficos
- Velas japonesas con zoom, selector rápido de rango y comparación entre activos
- 17 indicadores: RSI, MACD, SMA/EMA, ATR, ADX, Bollinger, Ichimoku, VWAP,
  Supertrend, Donchian, Keltner, Stochastic RSI, OBV, CMF, MFI, Williams %R,
  Volume Profile
- Fibonacci automático, Pivot Points, soportes/resistencias automáticos
- Detección de estado de mercado (tendencia / consolidación / posible ruptura)
- Señales visuales de entrada/salida de estrategias superpuestas en el gráfico

### 🧪 Laboratorio de estrategias
- 15 estrategias basadas en indicadores
- Backtest individual con estadísticas completas (Sharpe, Sortino, Calmar,
  CAGR, Profit Factor, Expectancy, Drawdown, Win Rate)
- Comparador multi-estrategia
- Optimizador automático de parámetros (grid search)

### 🤖 Asistente de análisis
Sistema experto **basado en reglas** (no un LLM externo) que interpreta los
indicadores ya calculados: tendencia, fuerza, volatilidad, niveles clave y
riesgos — siempre en formato descriptivo/condicional, nunca como
recomendación de compra/venta ni garantía de resultado.

### 📚 Modo educativo
Explicaciones de 11 indicadores en 3 niveles de profundidad, integradas
en la propia interfaz.

### 📰 Noticias y sentimiento
Clasificación automática (alcista/neutral/bajista), agrupado de titulares
similares y puntuación de importancia. Incluye una fuente de ejemplo para
poder probar el pipeline ya mismo, y una implementación de referencia por
RSS lista para activar en un despliegue con acceso a internet.

### 🔔 Alertas
RSI, cruce de MACD, cruce de medias, ruptura de soporte/resistencia,
volumen anómalo y cambios fuertes de volatilidad. Puramente informativas.

### 🏆 Rankings y heatmap
Variación y volumen 24h de todo el watchlist, con heatmap visual.

### 📋 Ficha completa
Vista única por activo: precio, indicadores, interpretación del asistente,
noticias relacionadas, riesgos, backtest rápido de referencia y
exportación a PDF.

### 🟢🟡🔴 Niveles de experiencia
El nivel elegido (Principiante / Intermedio / Avanzado) cambia
automáticamente qué indicadores, pestañas y opciones de configuración se
muestran — pensado para reducir la complejidad, no para limitar
artificialmente las funciones.

### 📤 Exportación
CSV, Excel y PDF para resultados de backtesting; PDF para la ficha completa.

---

## Arquitectura

```
crypto-analyzer-v3/
  app.py                       Orquestador delgado (~130 lineas)
  config.py                     Configuracion editable (ruta configurable por entorno)
  Dockerfile / docker-compose.yml / .dockerignore
  .streamlit/config.toml        Ajustes de servidor/tema para produccion
  .gitignore
  requirements.txt               Dependencias de produccion
  requirements-dev.txt           + pytest, pyflakes (desarrollo/CI)

  data/
    fetcher.py                    Datos publicos + cache TTL con lock + registro multi-exchange
    rankings.py                    Rankings y datos de heatmap

  indicators/
    ta_indicators.py               17 indicadores + deteccion de S/R y estado de mercado

  strategies/
    strategies.py                  15 estrategias (señales 0/1), vectorizadas
    engine.py                      Motor de backtesting + 8 estadisticas (vectorizado)
    optimizer.py                   Comparador multi-estrategia + optimizador de parametros

  ai/
    market_report.py               Asistente de analisis (reglas, no LLM externo)

  education/
    content.py                     Explicaciones de indicadores por nivel

  news/
    fetcher.py                     Fuente de noticias intercambiable (ejemplo + RSS de referencia)
    sentiment.py                   Sentimiento, importancia y agrupado de titulares

  alerts/
    rules.py                       Motor de alertas configurable

  database/
    database.py                    SQLite en modo WAL, ruta configurable por entorno

  export/
    exporters.py                   CSV, Excel, PDF (backtest + ficha completa)

  ui/
    theme.py                       Modo oscuro/claro + CSS responsive
    charts.py                      Todos los graficos Plotly reutilizables
    sections/
      sidebar.py                    Seleccion de datos + nivel de experiencia + config
      dashboard.py                  Panel principal
      lab.py                        Laboratorio de estrategias
      report.py                     Ficha completa
      news_section.py               Noticias
      rankings_section.py           Rankings y heatmap
      alerts_section.py             Alertas

  tests/
    test_core.py                   18 tests de regresion (pytest)
```

---

## Instalación local

```bash
python3 -m venv venv
source venv/bin/activate      # En Windows: venv\Scripts\activate
pip install -r requirements-dev.txt   # incluye requirements.txt + pytest
streamlit run app.py
```

## Tests

```bash
pytest tests/ -v
```

## Despliegue

### Docker (recomendado)
```bash
docker compose up -d --build
```
Accesible en `http://IP_DEL_SERVIDOR:8501`. Ver comentarios en
`docker-compose.yml` para volumen persistente y `Dockerfile` para el
hardening de seguridad aplicado (usuario no-root, healthcheck).

### Streamlit Community Cloud
Sube el repo a GitHub → [share.streamlit.io](https://share.streamlit.io) →
"New app" → archivo principal `app.py`.

### Railway / Render
Ambos detectan el `Dockerfile` automáticamente ("Deploy from Dockerfile").
Añade un volumen persistente en `/app/storage` para conservar historial y
configuración entre despliegues.

## Variables de entorno

| Variable | Por defecto | Descripción |
|---|---|---|
| `CRYPTO_ANALYZER_DATA_DIR` | carpeta del proyecto | Dónde se guardan `crypto_analyzer.db` y `user_config.json` |

## Activar noticias reales

El módulo `news/fetcher.py` ya incluye `RSSNewsSource`, una implementación
de referencia con feeds públicos (CoinDesk, Cointelegraph, The Block).
Para activarla en un despliegue con acceso a internet, cambia
`get_news_source("example")` por `get_news_source("rss")` en
`ui/sections/report.py` y `ui/sections/news_section.py`. No requiere
tocar ningún otro módulo.

## Añadir un exchange nuevo

`data/fetcher.py` → añade una entrada a `SUPPORTED_EXCHANGES` (cualquier
id soportado por [ccxt](https://github.com/ccxt/ccxt)).

## Añadir una estrategia nueva

`strategies/strategies.py`: cualquier función `(df, **params) -> pd.Series`
de 0/1, registrada en el diccionario `STRATEGIES`. Si tiene parámetros
optimizables, añádela también a `OPTIMIZABLE_PARAMS`.
