# xai-livekit-agent

Minimaler Python-Agent mit:

- LiveKit-Bridge (Platzhalter)
- Appointment-Datenbank (SQLite)
- Monitoring (Prometheus) + Logging
- Docker + Kubernetes Manifeste

## Lokal

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
pytest
```

## Docker

```bash
docker compose -f docker/docker-compose.yml up --build
```

Prometheus-Metrics: `http://localhost:8000/`

