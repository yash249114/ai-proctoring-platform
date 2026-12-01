#!/bin/bash
# =============================================================================
# Albus Platform — Entrypoint Script
# =============================================================================

set -euo pipefail

log() { echo "[albus] $*"; }

# Wait for MongoDB
log "Waiting for MongoDB..."
until mongosh --host mongo --eval "db.adminCommand('ping')" --quiet; do
    sleep 2
done
log "MongoDB ready"

# Wait for Redis
log "Waiting for Redis..."
until redis-cli -h redis ping; do
    sleep 2
done
log "Redis ready"

# Wait for Qdrant
log "Waiting for Qdrant..."
until curl -sf http://qdrant:6333/health; do
    sleep 2
done
log "Qdrant ready"

# Run migrations
log "Running database migrations..."
python -m scripts.migrations

# Seed initial admin if not exists
log "Seeding admin account..."
python -c "
from models.albus import Albus
import asyncio, bcrypt

async def seed():
    existing = await Albus.find_one(Albus.email == '${ALBUS_EMAIL:-admin@albus.ai}')
    if not existing:
        pw = '${ALBUS_PASSWORD:-changeme}'
        hashed = bcrypt.hashpw(pw.encode(), bcrypt.gensalt()).decode()
        await Albus(email='${ALBUS_EMAIL:-admin@albus.ai}', hashed_password=hashed).insert()
        log('Admin seeded')
    else:
        log('Admin exists, skipping')

asyncio.run(seed())
"

log "Starting Albus backend..."
exec uvicorn main:app --host 0.0.0.0 --port 8000 --workers 4
