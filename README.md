# Crypto Analyzer — versión web

Aplicación de análisis de criptomonedas y backtesting, accesible desde
cualquier navegador (móvil o PC) mediante un servidor propio o un
servicio de hosting.

**Esta app nunca ejecuta operaciones ni se conecta a ninguna cuenta de
exchange.** Solo lee datos públicos de mercado y simula estrategias
sobre datos históricos.

Todas las funciones de la versión de escritorio se mantienen intactas:
gráficos, indicadores técnicos, comparación multi-activo, backtesting
con estadísticas completas, exportación a CSV/Excel/PDF, historial en
SQLite y configuración editable desde la interfaz.

## Qué ha cambiado respecto a la versión local

Esta app **ya era** una aplicación web (Streamlit levanta un servidor
real, no algo "solo de escritorio"); lo que le faltaba era estar lista
para vivir en un servidor en vez de tu ordenador. Cambios realizados,
sin tocar ninguna lógica de negocio existente:

1. **Rutas de datos configurables por variable de entorno**
   (`CRYPTO_ANALYZER_DATA_DIR`): la base de datos SQLite y la
   configuración de usuario pueden vivir en un volumen persistente,
   necesario porque en muchos hostings el resto del contenedor se
   reconstruye en cada despliegue.
2. **SQLite en modo WAL**: permite lecturas/escrituras concurrentes sin
   bloqueos cuando varias personas usan la app a la vez.
3. **Caché en memoria con lock**: evita condiciones de carrera cuando
   dos usuarios piden datos del mismo activo al mismo tiempo.
4. **Cálculo de indicadores cacheado** (`st.cache_data`): no se
   recalculan los ~10 indicadores en cada clic si los datos y la
   configuración no cambiaron — respuesta más rápida.
5. **CSS responsive** para pantallas pequeñas (móvil): paddings,
   tamaños de fuente y métricas ajustados.
6. **Configuración de producción** (`.streamlit/config.toml`):
   protección CSRF activada, estadísticas de uso desactivadas, límites
   de subida razonables.
7. **Dockerfile + docker-compose**: para desplegar con un solo comando
   en cualquier VPS, con volumen persistente ya configurado.

## Requisitos

- Python 3.10+ (si despliegas sin Docker)
- Docker y Docker Compose (si despliegas con contenedor — recomendado)

---

## Opción 1 — Streamlit Community Cloud (la más sencilla, gratis)

Ideal si quieres algo funcionando en minutos sin gestionar ningún
servidor tú mismo.

1. Sube este proyecto a un repositorio de GitHub (puede ser privado).
2. Entra en https://share.streamlit.io con tu cuenta de GitHub.
3. "New app" → selecciona el repositorio → archivo principal `app.py`.
4. Despliega. Streamlit Cloud te da una URL pública tipo
   `https://tu-app.streamlit.app`, accesible desde cualquier navegador.

**Limitación a tener en cuenta**: en el plan gratuito, el almacenamiento
no es garantizado como permanente entre reinicios de la app (puede
reiniciarse tras inactividad). Para un historial de backtests que
quieras conservar siempre, la Opción 2 (Docker en un VPS) es más fiable.

---

## Opción 2 — Docker en un VPS (recomendada para uso serio)

Funciona en cualquier proveedor: DigitalOcean, Hetzner, AWS Lightsail,
tu propio servidor, etc. Requiere tener Docker instalado en el VPS.

```bash
# En el servidor, dentro de la carpeta del proyecto:
docker compose up -d --build
```

Eso ya deja la app corriendo en `http://IP_DEL_SERVIDOR:8501`,
accesible desde cualquier dispositivo en internet, con la base de
datos y configuración persistiendo en un volumen aunque reconstruyas
el contenedor.

### Poner un dominio propio con HTTPS (recomendado)

Usa un proxy inverso delante del contenedor. La forma más sencilla es
[Caddy](https://caddyserver.com/), que gestiona el certificado HTTPS
automáticamente:

```caddyfile
# /etc/caddy/Caddyfile
tu-dominio.com {
    reverse_proxy localhost:8501
}
```

```bash
sudo systemctl restart caddy
```

Con eso, la app queda accesible en `https://tu-dominio.com` desde
cualquier móvil o PC.

### Comandos útiles

```bash
docker compose logs -f          # ver logs en vivo
docker compose down             # parar la app
docker compose up -d --build    # reconstruir tras cambios de código
docker compose exec crypto-analyzer bash   # entrar al contenedor
```

---

## Opción 3 — Railway / Render (sin gestionar servidor, con Docker)

Ambas plataformas detectan el `Dockerfile` automáticamente:

1. Conecta tu repositorio de GitHub en [Railway](https://railway.app) o
   [Render](https://render.com).
2. Selecciona "Deploy from Dockerfile".
3. Añade un volumen persistente apuntando a `/app/storage` (ambas
   plataformas lo permiten desde su panel) para conservar el historial
   y la configuración entre despliegues.
4. La plataforma expone automáticamente una URL pública HTTPS.

---

## Ejecutar en local (sin Docker, para desarrollo)

```bash
python3 -m venv venv
source venv/bin/activate      # En Windows: venv\Scripts\activate
pip install -r requirements.txt
streamlit run app.py
```

## Ejecutar en local con Docker (para probar el despliegue antes de subirlo)

```bash
docker compose up --build
```

Abre `http://localhost:8501`.

## Variables de entorno

| Variable | Por defecto | Descripción |
|---|---|---|
| `CRYPTO_ANALYZER_DATA_DIR` | carpeta del proyecto | Dónde se guardan `crypto_analyzer.db` y `user_config.json` |

## Sobre el uso con varios usuarios a la vez

La app soporta varios usuarios accediendo simultáneamente (caché e
historial preparados para concurrencia). Ten en cuenta que, tal y como
está planteada, **el historial de backtests y la configuración son
compartidos** entre todo el que acceda a la URL — pensado para uso
personal o de un pequeño grupo de confianza, no como plataforma
multi-usuario con cuentas separadas. Si en el futuro quieres cuentas
individuales, sería una fase adicional (autenticación + una fila por
usuario en la base de datos).

## Funciones (sin cambios respecto a la versión local)

- Datos públicos de mercado: 10 criptomonedas, 6 temporalidades (5m,
  15m, 1h, 4h, 1D, 1W), caché con actualización automática
- Indicadores: RSI, MACD, SMA/EMA, ATR, ADX, Bollinger, Ichimoku, VWAP,
  Supertrend, Volume Profile, Fibonacci
- Comparación de hasta 5 activos a la vez
- Backtesting con 9 estrategias y estadísticas completas (Sharpe,
  Sortino, Calmar, CAGR, Expectancy, Profit Factor, Drawdown, Win Rate)
- Exportación a CSV, Excel y PDF
- Historial persistente en SQLite
- Configuración editable desde la interfaz
- Modo oscuro / claro

## Estructura del proyecto

```
crypto-analyzer-web/
  app.py                      Interfaz Streamlit (dashboard principal)
  config.py                    Configuración editable (ruta configurable por entorno)
  Dockerfile                   Imagen de producción
  docker-compose.yml           Despliegue con un comando + volumen persistente
  .dockerignore
  .streamlit/
    config.toml                 Ajustes de servidor/tema para producción
  data/
    fetcher.py                  Descarga de datos públicos + caché TTL con lock
  indicators/
    ta_indicators.py            RSI, MACD, SMA/EMA, ATR, ADX, Bollinger,
                                 Ichimoku, VWAP, Supertrend, Fibonacci,
                                 Volume Profile
  backtest/
    strategies.py                9 estrategias de ejemplo (señales 0/1)
    engine.py                    Motor de backtesting + estadísticas completas
  db/
    database.py                  SQLite en modo WAL, ruta configurable por entorno
  export/
    exporters.py                 Exportación a CSV, Excel y PDF
  ui/
    theme.py                     Modo oscuro/claro (CSS) + ajustes responsive
    charts.py                    Construcción de gráficos Plotly reutilizables
  requirements.txt
```

## Añadir más criptomonedas o estrategias

Sin cambios respecto a antes:
- Símbolos: `data/fetcher.py` → `AVAILABLE_SYMBOLS`
- Estrategias: `backtest/strategies.py` → añade una función y regístrala
  en el diccionario `STRATEGIES`
