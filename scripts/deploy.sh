#!/bin/bash
# =============================================================================
# Albus Platform — Deployment Script
# =============================================================================
set -euo pipefail

ENVIRONMENT="${1:-staging}"
COMMIT="${2:-latest}"
NAMESPACE="albus-${ENVIRONMENT}"

log() { echo "[deploy:${ENVIRONMENT}] $*"; }

log "Starting deployment — commit=${COMMIT}"

# Pull images
docker pull "ghcr.io/yash249114/ai-proctoring-platform/backend:${COMMIT}"
docker pull "ghcr.io/yash249114/ai-proctoring-platform/frontend:${COMMIT}"

# Deploy using docker-compose
export COMPOSE_FILE="docker-compose.prod.yml"
export IMAGE_TAG="${COMMIT}"

log "Running database migrations..."
docker compose run --rm backend python -m scripts.migrations

log "Deploying services..."
docker compose up -d --no-deps --build backend frontend

log "Waiting for health checks..."
sleep 30

# Health check
HTTP_CODE=$(curl -so /dev/null -w '%{http_code}' "https://${ENVIRONMENT}.albus.example.com/health")
if [[ "${HTTP_CODE}" != "200" ]]; then
    log "Health check FAILED (${HTTP_CODE}) — rolling back..."
    docker compose up -d --no-deps backend frontend
    exit 1
fi

log "Deployment successful!"
