# Crypto Analyzer - imagen de produccion
FROM python:3.12-slim

# Imagen slim: no se usa kaleido (exportacion de imagenes de Plotly) en
# ningun punto del codigo, asi que no hace falta instalar Chromium ni
# librerias graficas de sistema. El PDF se genera con fpdf2 (puro Python).
WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# Carpeta de datos persistente (DB + configuracion de usuario).
# Se monta como volumen en docker-compose.yml. Se llama "storage" y no
# "data" para no confundirse con el paquete Python data/ (fetcher.py).
ENV CRYPTO_ANALYZER_DATA_DIR=/app/storage
RUN mkdir -p /app/storage

# Seguridad: no correr el contenedor como root.
RUN useradd --create-home --shell /bin/bash appuser \
    && chown -R appuser:appuser /app
USER appuser

EXPOSE 8501

HEALTHCHECK --interval=30s --timeout=5s --start-period=15s \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8501/_stcore/health')" || exit 1

CMD ["streamlit", "run", "app.py", "--server.port=8501", "--server.address=0.0.0.0"]
