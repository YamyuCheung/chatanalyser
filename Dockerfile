FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    DATA_DIR=/app/data \
    WEB_HOST=0.0.0.0 \
    WEB_PORT=7861

WORKDIR /app

COPY requirements.txt /app/
RUN pip install --no-cache-dir -r requirements.txt

COPY chatanalyser /app/chatanalyser
COPY evals /app/evals
COPY evolution /app/evolution
COPY web_agent.py pyproject.toml /app/

RUN useradd -r -u 1000 -m appuser \
    && mkdir -p /app/data \
    && chown -R appuser:appuser /app

USER appuser

EXPOSE 7861
VOLUME ["/app/data"]

CMD ["python3", "-m", "chatanalyser.cli", "web"]
