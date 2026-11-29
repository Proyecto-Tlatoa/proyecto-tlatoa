FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1

RUN adduser --disabled-password --gecos "" appuser

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY --chown=appuser:appuser app/ ./app/
COPY --chown=appuser:appuser assets/ ./assets/
COPY --chown=appuser:appuser tools/ ./tools/
COPY --chown=appuser:appuser storage/data/json/ ./storage/data/json/

RUN mkdir -p /app/storage/cache /app/storage/electoral/actas /app/storage/data/auditoria \
    && chown -R appuser:appuser /app/storage

USER appuser

EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
