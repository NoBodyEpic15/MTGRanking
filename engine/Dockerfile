FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

RUN addgroup --system app && adduser --system --ingroup app appuser

WORKDIR /app

# Copy package metadata first so dependency layers cache across code changes.
COPY engine/pyproject.toml /app/engine/pyproject.toml
COPY engine/app /app/engine/app
COPY engine/config /app/engine/config
COPY database /app/database

RUN pip install --no-cache-dir --upgrade pip \
    && pip install --no-cache-dir -e /app/engine \
    && chown -R appuser:app /app

USER appuser
WORKDIR /app/engine

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD python -c "import os, urllib.request; urllib.request.urlopen('http://127.0.0.1:' + os.environ.get('PORT', '8000') + '/health', timeout=3)"

CMD ["sh", "-c", "uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000} --proxy-headers --forwarded-allow-ips='*'"]
