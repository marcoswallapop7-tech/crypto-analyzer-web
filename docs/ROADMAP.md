# Roadmap — Crypto Analyzer AI

Principio rector: **cada versión soluciona un problema real del usuario
o del mantenedor, no añade funcionalidades porque "quedarían bien".**
Basado directamente en los hallazgos de `docs/AUDIT.md`.

---

## v1.1 — Estabilidad y salud del proyecto (sin features nuevas visibles)

Objetivo: cerrar los hallazgos de mantenibilidad/seguridad de la
auditoría antes de construir nada más encima.

- [ ] Añadir `logging` en los puntos de fallo silencioso
      (`config.py::load_config`, `news/fetcher.py::RSSNewsSource.fetch`,
      y en general en los `except Exception` de `data/fetcher.py`)
- [ ] Fijar versiones en `requirements.txt` (`==` o `~=`) para builds
      reproducibles
- [ ] Añadir `LICENSE` (decidir MIT/Apache-2.0/otra) y un workflow de
      GitHub Actions que corra `pytest` en cada push/PR
- [ ] Añadir tests de integración de `app.py` / `ui/sections/*`
      usando `streamlit.testing.AppTest`, incorporados a `tests/`
      (ahora mismo esa verificación se hizo manualmente y no persiste)
- [ ] Capturas de pantalla / GIF de demo en el `README.md`

**Por qué primero:** todo lo demás en el roadmap se apoya en poder
confiar en que un cambio no rompe nada (tests) y en poder diagnosticar
problemas en producción (logging). Sin esto, cada versión siguiente es
más arriesgada de lo necesario.

---

## v1.2 — Cerrar los "preparados para activar" que ya tienen demanda clara

Objetivo: las dos piezas que quedaron con arquitectura lista pero sin
datos reales, activadas de verdad.

- [ ] Activar `RSSNewsSource` con feeds reales (CoinDesk, Cointelegraph,
      The Block) en un entorno con acceso a internet, con manejo de
      fallos por fuente ya soportado
- [ ] Selector de fuente de noticias en la UI (ejemplo vs. real) en vez
      de estar fijo en código
- [ ] Ranking por capitalización de mercado real, conectando una fuente
      pública adicional (ej. API de CoinGecko) sobre el punto de
      extensión ya preparado (`attach_market_cap()`)
- [ ] Validar `docker compose up --build` en un entorno real (VPS o
      máquina local con Docker) y documentar cualquier ajuste necesario

**Por qué ahora:** son features que el usuario ya ve en la interfaz
(noticias de ejemplo, ranking sin market cap) — cerrarlas es más valor
inmediato que features completamente nuevas.

---

## v1.5 — Fricciones de experiencia de usuario detectadas en la auditoría

- [ ] Rediseñar el dashboard en modo Avanzado para reducir scroll
      vertical en móvil (ej. gráficos colapsables, o mover paneles
      secundarios como Volume Profile a una pestaña propia en vez de
      apilarlos)
- [ ] Alertas con notificación real (Telegram y/o email), reutilizando
      el motor de reglas ya existente en `alerts/rules.py` — solo falta
      el canal de envío, la lógica de detección ya está
- [ ] Un modo "vista rápida" en la Ficha completa pensado específicamente
      para móvil (menos columnas, más vertical)
- [ ] Accesibilidad: revisar y documentar qué tan lejos se puede llegar
      dentro de las limitaciones de Streamlit (aria-labels, navegación
      por teclado) y aplicar lo que sí sea posible

**Por qué en este punto:** son mejoras de calidad de vida para quien ya
usa la app a diario, no funcionalidades que cambian lo que la app hace.

---

## v2.0 — Crecimiento real de producto

Cambios más grandes, solo después de que v1.1-v1.5 dejen una base sólida.

- [ ] **Backtesting walk-forward** (optimizar en una ventana temporal,
      validar en la siguiente): la diferenciación más honesta y con más
      valor real frente a otras herramientas de backtesting simples,
      porque ataca directamente el sobreajuste (overfitting) del
      optimizador actual, que es in-sample
- [ ] **Cuentas de usuario** (autenticación + datos particionados por
      usuario): el salto de "herramienta personal" a "producto para
      varios usuarios reales" sin compartir historial/config entre
      todos
- [ ] **Sentimiento de noticias con NLP real** (modelo de lenguaje en
      vez de palabras clave), una vez haya datos reales de v1.2 con los
      que evaluar si de verdad aporta mejor señal que el enfoque actual
- [ ] Evaluar introducir una cola de tareas (Celery/RQ) **solo si** los
      tiempos de optimización con datos reales de usuarios lo justifican
      (no antes — evitar complejidad operativa prematura)
- [ ] Revisar si en ese punto conviene separar frontend/backend (ver
      nota de arquitectura en `docs/ARCHITECTURE.md`) — solo si el
      número de usuarios concurrentes reales lo justifica

**Por qué al final:** son cambios de arquitectura o de modelo de
producto, no incrementales — tiene sentido abordarlos con datos reales
de uso (de v1.1/v1.2/v1.5) en la mano, no especulando.
