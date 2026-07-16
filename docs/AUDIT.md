# Auditoría técnica — Crypto Analyzer AI (pre-v2.0)

Fecha de auditoría: sobre el estado del proyecto al cierre de v1.0.
Todos los hallazgos de esta auditoría están verificados contra el
código real (compilación, `pyflakes`, `pytest --cov`, cálculo de
contraste WCAG), no son una evaluación genérica.

## Resumen ejecutivo

El proyecto tiene una arquitectura modular sólida y funcionalmente
completa para ser un producto de un solo desarrollador. Los problemas
reales encontrados son típicos de una v1.0 honesta: **ausencia total de
logging**, **dependencias sin fijar versión**, **cobertura de tests que
no incluye la capa de UI**, y **ausencia de archivos estándar de
GitHub** (LICENSE, CI). Ninguno es bloqueante, pero todos son baratos
de arreglar y de alto impacto en mantenibilidad — por eso encabezan el
roadmap de v1.1.

---

## 1. Arquitectura

**Fortaleza:** separación por capas clara (`data/`, `indicators/`,
`strategies/`, `ai/`, `news/`, `alerts/`, `database/`, `export/`,
`ui/`) con `app.py` reducido a orquestador (~130 líneas). Cada módulo
tiene una responsabilidad única y no hay dependencias circulares.

**Debilidad real:** no existe una capa de "servicios" intermedia entre
`ui/sections/*` y los módulos de dominio — las secciones de UI llaman
directamente a `strategies.engine`, `database.database`, etc. Funciona
bien a este tamaño, pero si el proyecto crece (más fuentes de datos,
más lógica de negocio compartida entre secciones), esa llamada directa
empezará a duplicar lógica de orquestación entre secciones. Ver
recomendación en el roadmap v2.0.

## 2. Organización de carpetas

Coherente con lo pedido, nombres autoexplicativos, sin archivos sueltos
en la raíz salvo lo esperable (`app.py`, `config.py`, Docker, tests).
Sin hallazgos negativos.

## 3. Calidad del código

- `pyflakes` sobre todo el proyecto: **0 avisos** (imports sin usar,
  variables no utilizadas, etc. ya limpiados).
- Sin argumentos por defecto mutables (bug clásico de Python) — verificado.
- Docstrings: cobertura desigual. Módulos de lógica pura
  (`strategies/strategies.py`, `export/exporters.py`,
  `strategies/optimizer.py`) están al 100%. Los `render_*()` de
  `ui/sections/*` casi no tienen docstring de función individual
  (aunque cada archivo sí tiene docstring de módulo explicando su
  propósito). No es grave — son funciones de un único uso, fáciles de
  leer — pero conviene homogeneizar antes de que otros colaboren.
- **4 bloques `except Exception` genéricos.** 2 están justificados y
  documentados (fallos de red al pedir datos de mercado — no se puede
  tumbar la app por eso). Los otros 2 (`config.py::load_config`,
  `news/fetcher.py::RSSNewsSource.fetch`) **fallan en silencio sin
  loguear nada**. Si un usuario tiene un `user_config.json` corrupto,
  la app simplemente vuelve a valores por defecto sin explicar por qué
  — mal para depuración en producción.

## 4. Escalabilidad

- El motor de backtesting y las estrategias están vectorizados
  (verificado con benchmark: 8.7ms/backtest sobre 800 velas). El
  optimizador de parámetros escala razonablemente hasta cientos de
  combinaciones.
- **Límite real:** todo el estado (config, historial de backtests) es
  compartido globalmente vía SQLite + JSON de archivo. Funciona para
  uso personal o de un grupo pequeño, pero no escala a un producto
  multi-usuario con cuentas separadas sin una capa de autenticación y
  particionado de datos por usuario (ya señalado en el README, se
  mantiene como límite conocido, no un descuido).
- Sin cola de tareas ni workers en segundo plano: todo el cálculo
  ocurre en el hilo de la petición de Streamlit. Para cientos de
  usuarios concurrentes sería el primer cuello de botella real.

## 5. Rendimiento

- Indicadores cacheados con `st.cache_data(ttl=300)`.
- Datos de mercado cacheados en memoria con lock (TTL configurable).
- Motor de backtesting vectorizado (ver arriba).
- **Pendiente de medir:** no hay ningún benchmark de tiempo de carga
  inicial de la página ni de uso de memoria bajo carga real (varios
  usuarios simultáneos). La auditoría de rendimiento actual es a nivel
  de función, no de aplicación end-to-end.

## 6. Seguridad

- Sin secretos hardcodeados (verificado con grep dirigido).
- Sin inyección SQL: todas las queries a SQLite usan parámetros (`?`),
  verificado en `database/database.py`.
- Contenedor Docker corre como usuario no-root (corregido en esta
  ronda de auditoría).
- CSRF protection activa en `.streamlit/config.toml`.
- **Ningún dato de usuario sensible se almacena** (no hay contraseñas,
  no hay claves de exchange — la app es de solo lectura por diseño).
- `.gitignore` protege `user_config.json` y `*.db` de subirse a git
  (corregido en esta ronda).
- **Hallazgo:** `requirements.txt` sin versiones fijadas. No es una
  vulnerabilidad en sí, pero es un riesgo de seguridad indirecto: una
  actualización de una dependencia (ej. `ccxt`, `streamlit`) podría
  introducir un cambio de comportamiento o una vulnerabilidad sin que
  el proyecto se entere, y además rompe la reproducibilidad del build.

## 7. Mantenibilidad

- Módulos pequeños (la mayoría <200 líneas), fáciles de leer entero.
- Tests de regresión existen pero **no cubren `app.py` ni
  `ui/sections/*`** (0% de cobertura medida por `pytest-cov` porque el
  test suite nunca los importa; las pruebas de integración de esas
  capas se hicieron manualmente con `AppTest` durante el desarrollo,
  pero no quedaron como tests persistentes en el repositorio). Esto es
  el hallazgo de mantenibilidad más importante: cualquier futura
  regresión en la UI no se detectará automáticamente.
- **Sin logging** (ver punto 3): en producción, si algo falla de forma
  no visible en pantalla, no hay ningún rastro para diagnosticarlo.

## 8. Experiencia de usuario

- Los 3 niveles de experiencia reducen de verdad la complejidad visual
  (Principiante oculta pestañas y controles, no solo los desactiva).
- Explicaciones educativas contextuales junto a los indicadores.
- Insignia de frescura de datos (🟢 en vivo / 🟡 en caché) da
  transparencia sobre qué está viendo el usuario.
- **Punto débil real:** con todos los paneles activados (modo
  Avanzado), el dashboard puede volverse muy alto verticalmente
  (gráfico principal + volumen + volume profile + 6 pestañas), lo que
  en móvil implica bastante scroll. No es un bug, pero es una fricción
  de UX real en pantallas pequeñas.

## 9. Diseño de la interfaz

- Sistema de diseño propio y consistente (paleta verde bosque + dorado,
  tipografía diferenciada para cifras) en vez de la apariencia genérica
  por defecto de Streamlit.
- Modo oscuro/claro con contraste verificado (ver accesibilidad).

## 10. Accesibilidad

- **Contraste de color verificado con fórmula WCAG 2.1 real:**
  texto/fondo en modo oscuro = 16.29:1, modo claro = 16.0:1 (el mínimo
  AA es 4.5:1, AAA es 7:1 — ambos temas superan **AAA** con margen).
- **Límite real:** Streamlit no permite controlar `aria-label`,
  `alt text` de gráficos Plotly, ni navegación completa por teclado de
  forma nativa. Esto es una limitación de la plataforma base
  (Streamlit), no del código de la app, pero es honesto reportarlo: la
  app no es plenamente accesible para lectores de pantalla.

## 11. Compatibilidad móvil

- CSS responsive propio (`ui/theme.py`) con media queries para pantallas
  <640px: padding, tamaño de fuente y métricas ajustados.
- Streamlit colapsa la barra lateral en un menú hamburguesa en móvil
  de forma nativa.
- Ver punto 8 (UX) sobre scroll vertical largo en modo Avanzado.

## 12. Preparación para producción

- Caché con lock para concurrencia, SQLite en modo WAL, healthcheck en
  Docker: preparado para servir a varios usuarios a la vez sin
  corrupción de datos.
- **Sin logging ni monitorización** (repetido porque es el hallazgo más
  importante de toda la auditoría): no hay forma de saber si la app
  está fallando en producción sin mirarla activamente.

## 13. Preparación para despliegue

- Dockerfile + docker-compose.yml probados a nivel de sintaxis y
  revisados a mano (no se pudo hacer `docker build` real en este
  entorno de desarrollo por no tener Docker disponible — recomendado
  como primer paso antes de desplegar).
- 3 rutas de despliegue documentadas (Streamlit Community Cloud, VPS
  con Docker, Railway/Render).

## 14. Calidad del README

Completo, con instrucciones de instalación, despliegue, variables de
entorno y extensión. **Hallazgo:** no incluye capturas de pantalla ni
GIF de demo — para un README que se enseñará a otros usuarios en
GitHub, la primera impresión visual importa mucho y hoy no existe.

## 15. Documentación del código

Buena a nivel de módulo (todos los archivos tienen docstring de cabecera
explicando su propósito y limitaciones). Irregular a nivel de función
individual (ver punto 3).

## 16. Dependencias

9 dependencias de producción, todas de propósito claro y ampliamente
usadas (`streamlit`, `pandas`, `ccxt`, `ta`, `plotly`, `fpdf2`,
`openpyxl`, `feedparser`, `numpy`). Sin dependencias huérfanas
(`kaleido` fue evaluado y retirado por no usarse). **Ninguna versión
está fijada** — hallazgo ya mencionado en seguridad/mantenibilidad.

## 17. Docker

Imagen slim, sin dependencias de sistema innecesarias, usuario no-root,
healthcheck configurado, volumen persistente para datos. Sin
`docker build` real ejecutado en este entorno — pendiente de que el
usuario lo valide en su máquina/servidor.

## 18. GitHub (preparación para publicar)

**Faltan, y son baratos de añadir:**
- `LICENSE` (sin licencia, legalmente nadie sabe si puede usar/reutilizar el código)
- Ningún workflow de CI (`.github/workflows/`) que corra `pytest` en cada push/PR
- `CONTRIBUTING.md` (opcional, pero recomendable si se espera colaboración)

**Ya está bien:**
- `.gitignore` correcto (corregido en esta ronda)
- README completo

## 19. Estructura de módulos

Sin hallazgos negativos nuevos más allá de lo ya cubierto en
arquitectura (punto 1).

## 20. Bugs ocultos

Búsqueda dirigida de patrones de riesgo (`except Exception` silenciosos,
argumentos por defecto mutables, imports circulares): **sin bugs
ocultos adicionales encontrados** más allá de los 2 `except` silenciosos
ya reportados. Los 2 bugs reales encontrados durante el desarrollo
(export PDF corrupto, deprecación de Streamlit) ya fueron corregidos y
verificados con `AppTest` antes de este informe.

## 21. Cuellos de botella

- El único bucle fila-a-fila que queda es el cálculo de Supertrend
  (`indicators/ta_indicators.py`), inherentemente secuencial (cada
  valor depende del anterior). Se ejecuta una vez por carga de datos
  (cacheado), no en el bucle caliente del optimizador — impacto bajo,
  documentado como limitación conocida.
- Sin cuellos de botella nuevos encontrados en esta ronda.

---

## Tabla resumen de hallazgos accionables

| # | Hallazgo | Severidad | Esfuerzo de arreglo |
|---|---|---|---|
| 1 | Sin logging en todo el proyecto | Alta | Bajo |
| 2 | `requirements.txt` sin versiones fijadas | Media | Bajo |
| 3 | Tests no cubren `app.py` ni `ui/sections/*` | Media | Medio |
| 4 | Sin LICENSE ni CI de GitHub | Media | Bajo |
| 5 | 2 `except Exception` silenciosos | Baja | Bajo |
| 6 | README sin capturas/demo visual | Baja | Bajo |
| 7 | Docker no probado con build real | Baja | N/A (requiere entorno del usuario) |
| 8 | UX: scroll largo en modo Avanzado en móvil | Baja | Medio |
