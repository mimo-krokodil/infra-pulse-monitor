FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

COPY monitor/ ./monitor/
COPY targets.json ./targets.json

RUN useradd --create-home --shell /bin/bash pulse \
    && chown -R pulse:pulse /app

USER pulse

EXPOSE 8080

HEALTHCHECK --interval=30s --timeout=3s --start-period=5s --retries=3 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8080/healthz')"

ENTRYPOINT ["python", "-m", "monitor.server"]
