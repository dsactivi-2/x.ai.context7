FROM ghcr.io/astral-sh/uv:python3.12-bookworm-slim

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends gcc g++ && rm -rf /var/lib/apt/lists/*

COPY pyproject.toml uv.lock ./
COPY . .

RUN uv sync --frozen --no-dev

# Wichtig: LiveKit erwartet den cli.run_app
CMD ["uv", "run", "-m", "agent"]
