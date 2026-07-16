# Documentación técnica — Crypto Analyzer AI

## 1. Arquitectura general

Crypto Analyzer AI sigue una **arquitectura en capas** sobre una
aplicación Streamlit monolítica (un solo proceso, sin microservicios):

```
┌─────────────────────────────────────────────────┐
│  ui/sections/*.py   (presentacion, Streamlit)    │
├─────────────────────────────────────────────────┤
│  ai/  news/  alerts/  strategies/  education/    │  <- logica de dominio
├─────────────────────────────────────────────────┤
│  indicators/  data/                              │  <- calculo y datos
├─────────────────────────────────────────────────┤
│  database/  export/  config.py                   │  <- persistencia/IO
└─────────────────────────────────────────────────┘
```

Cada capa solo depende de las de abajo, nunca al revés. `app.py` es el
único punto que conoce todas las capas a la vez (orquestador).

**Por qué Streamlit y no un frontend separado + API:** para el tamaño y
objetivo de este proyecto (herramienta de análisis personal/pequeño
equipo, no una plataforma SaaS con miles de usuarios concurrentes),
una arquitectura de dos proyectos (frontend + backend API) añadiría
complejidad de mantenimiento sin aportar valor proporcional. Streamlit
ya sirve por HTTP, ya es "web", y permite que una sola persona mantenga
todo el producto. Ver `docs/ROADMAP.md` (v2.0) para cuándo tendría
sentido reconsiderar esto.

## 2. Estructura completa de carpetas

```
crypto-analyzer-v3/
  app.py                        Orquestador principal
  config.py                     Configuracion (defaults + persistencia)
  Dockerfile
  docker-compose.yml
  .dockerignore
  .streamlit/config.toml
  .gitignore
  requirements.txt               Dependencias de produccion
  requirements-dev.txt           + pytest, pyflakes
  README.md

  docs/
    AUDIT.md                     Auditoria tecnica (este documento hermano)
    ARCHITECTURE.md              Este documento
    ROADMAP.md                   Plan de versiones futuras

  data/
    fetcher.py                    Datos publicos de mercado (ccxt, solo lectura)
    rankings.py                   Rankings y datos de heatmap

  indicators/
    ta_indicators.py               17 indicadores + deteccion S/R y estado de mercado

  strategies/
    strategies.py                  15 estrategias (funciones puras df->Series)
    engine.py                      Motor de backtesting (vectorizado)
    optimizer.py                   Comparador + optimizador de parametros

  ai/
    market_report.py               Interpretacion basada en reglas

  education/
    content.py                     Contenido educativo estatico por nivel

  news/
    fetcher.py                     Fuente de noticias (interfaz + implementaciones)
    sentiment.py                   Sentimiento, importancia, agrupado

  alerts/
    rules.py                       Motor de alertas configurable

  database/
    database.py                    Persistencia SQLite (WAL)

  export/
    exporters.py                   CSV / Excel / PDF

  ui/
    theme.py                       Temas + CSS responsive
    charts.py                      Constructores de graficos Plotly
    sections/
      sidebar.py / dashboard.py / lab.py / report.py
      news_section.py / rankings_section.py / alerts_section.py

  tests/
    test_core.py                   18 tests de regresion (logica de dominio)
```

## 3. Explicación de cada módulo

| Módulo | Responsabilidad | No hace |
|---|---|---|
| `data/fetcher.py` | Descarga OHLCV públicos, caché TTL con lock, registro multi-exchange | No opera, no guarda credenciales |
| `data/rankings.py` | Construye tablas de ranking/heatmap desde tickers | No calcula capitalización de mercado (requiere fuente externa) |
| `indicators/ta_indicators.py` | Calcula los 17 indicadores + detección de S/R y estado de mercado | No decide señales de compra/venta (eso es `strategies/`) |
| `strategies/strategies.py` | Traduce indicadores en señales 0/1 | No ejecuta backtesting (eso es `engine.py`) |
| `strategies/engine.py` | Simula una señal sobre precios históricos, calcula 8 métricas | No compara estrategias entre sí (eso es `optimizer.py`) |
| `strategies/optimizer.py` | Compara estrategias y prueba combinaciones de parámetros | No decide automáticamente qué usar "en real" |
| `ai/market_report.py` | Traduce indicadores a lenguaje llano, basado en reglas | No predice precios, no recomienda operaciones |
| `education/content.py` | Explicaciones estáticas por nivel | No genera contenido dinámicamente |
| `news/fetcher.py` | Obtiene noticias (interfaz intercambiable) | Fuente RSS real no probada en este entorno |
| `news/sentiment.py` | Sentimiento por palabras clave, agrupado, importancia | No usa NLP/modelos de lenguaje |
| `alerts/rules.py` | Evalúa condiciones y genera alertas informativas | No envía notificaciones externas (Telegram/email) |
| `database/database.py` | Persistencia del historial de backtests (SQLite WAL) | No guarda datos de mercado ni credenciales |
| `export/exporters.py` | Genera CSV/Excel/PDF a partir de datos ya calculados | No hace scraping ni llamadas externas |
| `config.py` | Configuración con valores por defecto + persistencia en JSON | No valida exhaustivamente la entrada del usuario |
| `ui/theme.py` | Paletas de color, CSS inyectado, responsive | No cambia el tema nativo de Streamlit en caliente (limitación de la plataforma) |
| `ui/charts.py` | Construye figuras Plotly reutilizables | No contiene lógica de negocio |
| `ui/sections/*.py` | Presentación: arma widgets de Streamlit a partir de datos ya calculados | No calculan indicadores ni estrategias directamente |
| `app.py` | Orquesta: sidebar → fetch → indicadores → tabs → secciones | No contiene lógica de dominio propia |

## 4. Flujo completo de funcionamiento

1. `app.py` inicializa la base de datos (`init_db()`) y carga la
   configuración (`load_config()` → `st.session_state.cfg`).
2. Se inyecta el tema (`inject_theme`) y se calculan los colores para
   los gráficos (`chart_colors`).
3. `render_sidebar(cfg)` dibuja la barra lateral y devuelve un
   diccionario `selections` con todo lo elegido por el usuario
   (símbolo, temporalidad, nivel de experiencia, indicadores activos,
   cambios de configuración).
4. Se descargan los datos OHLCV (`fetch_ohlcv_cached`, con caché TTL y
   lock) y se calculan los indicadores (`cached_add_all_indicators`,
   cacheado con `st.cache_data`).
5. Se detectan soportes/resistencias (`cached_support_resistance`).
6. Según `selections["experience_level"]`, se decide qué pestañas
   mostrar (Principiante ve 3, Intermedio/Avanzado ven 6).
7. Cada pestaña delega en su función `render_*()` correspondiente de
   `ui/sections/`, pasándole el DataFrame ya enriquecido — ninguna
   sección vuelve a descargar ni recalcular datos base.
8. Dentro de cada sección, las acciones del usuario (ej. "Ejecutar
   backtest") llaman directamente a los módulos de dominio
   (`strategies.engine.run_backtest`, `database.database.save_backtest_result`, etc.).

## 5. Dependencias utilizadas

| Paquete | Para qué |
|---|---|
| `streamlit` | Framework de la interfaz web |
| `pandas` / `numpy` | Manipulación de datos y cálculo vectorizado |
| `ccxt` | Cliente de datos públicos de exchanges |
| `ta` | Indicadores técnicos estándar (base sobre la que se construyen los custom) |
| `plotly` | Gráficos interactivos |
| `fpdf2` | Generación de PDF (informes) |
| `openpyxl` | Generación de Excel |
| `feedparser` | Lectura de feeds RSS (fuente de noticias real) |

Dev-only (`requirements-dev.txt`): `pytest`, `pyflakes`.

## 6. Cómo ejecutar el proyecto desde cero

```bash
git clone <tu-repositorio>
cd crypto-analyzer-v3
python3 -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate
pip install -r requirements-dev.txt
pytest tests/ -v                  # opcional pero recomendado: confirma que todo esta sano
streamlit run app.py
```

Abre `http://localhost:8501`.

## 7. Cómo desplegarlo en Internet

Ver `README.md` para el detalle completo. Resumen de las 3 rutas:

1. **Streamlit Community Cloud** (gratis, sin servidor propio) — conectar
   el repo de GitHub, desplegar `app.py`.
2. **Docker en un VPS** — `docker compose up -d --build`, con proxy
   inverso (Caddy) para HTTPS con dominio propio.
3. **Railway/Render** — detectan el `Dockerfile` automáticamente,
   configurar volumen persistente en `/app/storage`.

## 8. Cómo añadir nuevas funcionalidades sin romper la arquitectura

**Regla general: añade en la capa que corresponde, nunca saltes capas.**

- **Nuevo indicador** → función en `indicators/ta_indicators.py` que
  reciba y devuelva un DataFrame; añadir su llamada en `add_all_indicators()`
  si debe calcularse siempre, o dejarlo opcional si es pesado.
- **Nueva estrategia** → función en `strategies/strategies.py` con
  firma `(df, **params) -> pd.Series` de 0/1; registrarla en el dict
  `STRATEGIES`. Si tiene parámetros, añadirla también a
  `OPTIMIZABLE_PARAMS`.
- **Nuevo tipo de alerta** → añadir el campo de configuración a
  `AlertConfig` y la lógica de evaluación en `evaluate_alerts()`
  (`alerts/rules.py`).
- **Nueva fuente de datos externa** (noticias, capitalización de
  mercado, etc.) → implementar una nueva clase que siga la interfaz
  existente (ver `NewsSource` en `news/fetcher.py` como ejemplo) en vez
  de modificar las que consumen esos datos.
- **Nueva sección de UI** → archivo nuevo en `ui/sections/`, con una
  única función `render_algo(...)` que reciba los datos ya calculados
  como parámetros (nunca que la sección descargue o recalcule datos
  por su cuenta — eso rompe la separación de capas y duplica cómputo).
  Registrar la pestaña en `app.py`.
- **Siempre**: añadir al menos un test en `tests/test_core.py` para la
  lógica de dominio nueva (no hace falta para código de UI puro, pero
  sí para cualquier función en `indicators/`, `strategies/`, `ai/`,
  `alerts/`, `news/sentiment.py`).

## 9. Qué partes podrían reutilizarse en otros proyectos

- **`indicators/ta_indicators.py`** — es agnóstico de la app; cualquier
  proyecto que trabaje con OHLCV en pandas puede importarlo tal cual.
- **`strategies/engine.py`** — motor de backtesting genérico: recibe
  cualquier señal 0/1 y cualquier DataFrame con columna `close`, no
  depende de nada específico de cripto.
- **`ui/theme.py`** — el patrón de inyección de CSS para modo
  oscuro/claro en Streamlit es reutilizable en cualquier app Streamlit.
- **`news/sentiment.py`** — el clasificador por palabras clave y el
  agrupador de titulares similares son independientes del dominio
  cripto, sirven para cualquier pipeline de noticias.
- **El patrón de `ui/sections/`** (secciones como funciones puras que
  reciben datos ya calculados) es reutilizable como plantilla para
  cualquier dashboard Streamlit que crezca más allá de un solo archivo.

## 10. Recomendaciones para futuras versiones

Ver `docs/ROADMAP.md` para el detalle priorizado. Recomendaciones de
arquitectura de fondo (no versionadas a propósito, son decisiones de
diseño a vigilar con el tiempo):

- Si el proyecto gana autenticación multi-usuario, la capa de
  `database/` necesitará particionar por `user_id` desde el diseño del
  esquema, no como un añadido posterior.
- Si se añade una fuente de datos de pago (API de capitalización de
  mercado, IA generativa real), aislarla detrás de una interfaz con un
  modo "sin conexión" por defecto, igual que se hizo con `NewsSource`.
- Si el cálculo empieza a tardar demasiado para la interacción síncrona
  de Streamlit (ej. optimizaciones con miles de combinaciones), es el
  momento de introducir una cola de tareas (ej. Celery/RQ) — no antes,
  para no añadir complejidad operativa sin necesidad real.
