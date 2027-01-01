# infra-pulse-monitor

> **Lightweight Uptime, Latency & SSL Observability Service** with Prometheus `/metrics`, live dark-mode Web Dashboard, and webhook alerting — built on pure Python 3.11 and Docker.

## Features

- **Live Web Dashboard (`/`)**: Auto-refreshing dark-mode UI showing `UP/DOWN` status, HTTP codes, response latency sparklines, and SSL certificate days remaining.
- **Prometheus Exporter (`/metrics`)**: Exposes `infra_target_up`, `infra_target_http_status`, `infra_target_latency_ms`, and `infra_target_ssl_days_remaining`.
- **JSON API & Healthcheck (`/api/status`, `/healthz`)**: Ready for integrations and Docker `HEALTHCHECK`.
- **Webhook Alerting**: Optional `ALERT_WEBHOOK_URL` environment variable fires notifications on `UP -> DOWN` and `DOWN -> UP` transitions.
- **Security-First Container**: Non-root `pulse` user, zero third-party dependencies, read-only `targets.json` mount.

## Quick Start (Python)

```bash
python -m unittest discover -s tests -v
python -m monitor.server --port 8080
```

Open `http://localhost:8080` for the dashboard or `http://localhost:8080/metrics` for Prometheus metrics.

## Quick Start (Docker Compose)

```bash
docker compose up -d --build
```
