# xAI Telesales Agent - Production Ready

Vollständig produktionsreifer Telesales-Agent mit xAI Voice API, LiveKit (optional), PostgreSQL und Kubernetes Deployment.

## Features

- xAI Voice API Integration (Realtime WebSocket)
- Tool/Function Calling (Terminbuchung)
- PostgreSQL/SQLite via SQLAlchemy
- Prometheus Monitoring + optional Sentry
- Docker Multi-Stage Build + Dev-Compose
- Kubernetes Deployment + HPA + Health Checks

## Quickstart (Dev)

```bash
cp .env.example .env
# setze XAI_API_KEY
docker compose -f docker/docker-compose.yml up --build
```

## Tests

```bash
pytest
```

