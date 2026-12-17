FROM python:3.12-slim AS builder
WORKDIR /build
COPY pyproject.toml README.md ./
COPY src/ ./src/
RUN python -m pip wheel --no-cache-dir --wheel-dir /wheels .

FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 \
    APP_ENV=production LOG_LEVEL=INFO APP_PORT=8000 \
    DATABASE_URL=sqlite:////data/shop.sqlite3
WORKDIR /app
RUN useradd --create-home --uid 10001 shop && mkdir /data && chown shop:shop /data
RUN --mount=type=bind,from=builder,source=/wheels,target=/wheels \
    python -m pip install --no-cache-dir --no-index --find-links=/wheels online-store==1.0.0
USER shop
VOLUME ["/data"]
EXPOSE 8000
HEALTHCHECK --interval=10s --timeout=5s --start-period=15s --retries=3 \
    CMD python -c "import os,urllib.request as u; u.urlopen('http://127.0.0.1:'+os.environ['APP_PORT']+'/health',timeout=3)"
CMD ["python", "-m", "online_store.server", "--host", "0.0.0.0"]
