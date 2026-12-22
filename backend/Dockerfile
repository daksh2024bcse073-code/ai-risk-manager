# Backend image for the AI Risk Manager API.
#
# Built from the REPO ROOT as build context (see docker-compose.yml),
# not from backend/, because it also needs the `ml/` and `scripts/`
# directories: this same image doubles as the runtime for the ML
# pipeline scripts (`docker compose run --rm backend python scripts/...`),
# so backend + ml dependencies are both installed here rather than
# maintaining two separate images for a portfolio-scale project.

FROM python:3.12-slim

WORKDIR /app
RUN apt-get update && apt-get install -y --no-install-recommends libgomp1 && rm -rf /var/lib/apt/lists/*

# Install dependencies first (better layer caching on rebuilds).
COPY backend/requirements.txt backend/requirements.txt
COPY ml/requirements.txt ml/requirements.txt
RUN pip install --no-cache-dir \
    -r backend/requirements.txt \
    -r ml/requirements.txt

# Copy source, preserving the repo's relative layout — scripts/*.py
# locate the repo root via `Path(__file__).resolve().parents[1]`, which
# only works if this layout is preserved.
COPY api api
COPY backend backend
COPY ml ml
COPY scripts scripts

WORKDIR /app/backend
ENV PYTHONPATH=/app/backend:/app
ENV PYTHONUNBUFFERED=1

EXPOSE 8000

COPY backend/docker-entrypoint.sh docker-entrypoint.sh
RUN chmod +x docker-entrypoint.sh

ENTRYPOINT ["./docker-entrypoint.sh"]
