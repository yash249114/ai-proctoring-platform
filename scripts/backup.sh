#!/bin/bash
# =============================================================================
# MongoDB Automated Backup Script for Albus Platform
# =============================================================================

set -euo pipefail

# Configuration
BACKUP_DIR="${BACKUP_DIR:-/backups/mongo}"
MONGO_HOST="${MONGO_HOST:-mongo}"
MONGO_PORT="${MONGO_PORT:-27017}"
MONGO_USER="${MONGO_USER:-admin}"
MONGO_PASS="${MONGO_PASS:-password}"
DATABASE="${MONGO_DB:-ai_proctoring}"
RETENTION_DAYS="${RETENTION_DAYS:-7}"
S3_BUCKET="${S3_BUCKET:-}"
TIMESTAMP=$(date +%Y%m%d-%H%M%S)
BACKUP_PATH="${BACKUP_DIR}/${TIMESTAMP}"

log() {
    echo "[$(date '+%Y-%m-%d %H:%M:%S')] $*"
}

log "Starting MongoDB backup: ${DATABASE} → ${BACKUP_PATH}"

# Create backup directory
mkdir -p "${BACKUP_PATH}"

# Run mongodump
mongodump \
    --host "${MONGO_HOST}" \
    --port "${MONGO_PORT}" \
    --username "${MONGO_USER}" \
    --password "${MONGO_PASS}" \
    --db "${DATABASE}" \
    --out "${BACKUP_PATH}" \
    --gzip

log "Backup completed: $(du -sh "${BACKUP_PATH}" | cut -f1)"

# Create symlink to latest
ln -sfn "${BACKUP_PATH}" "${BACKUP_DIR}/latest"

# Upload to S3 if configured
if [[ -n "${S3_BUCKET}" ]]; then
    log "Uploading to S3: ${S3_BUCKET}"
    aws s3 sync "${BACKUP_PATH}" "s3://${S3_BUCKET}/mongo/${TIMESTAMP}" --no-progress
    log "S3 upload complete"
fi

# Prune old backups
log "Pruning backups older than ${RETENTION_DAYS} days"
find "${BACKUP_DIR}" -maxdepth 1 -type d -mtime "+${RETENTION_DAYS}" -exec rm -rf {} \;

log "Backup rotation complete"

# Monitor backup age (Prometheus pushgateway)
if command -v pushgateway &>/dev/null; then
    echo "mongo_backup_timestamp $(date +%s)" | curl --data-binary @- http://pushgateway:9091/metrics/job/backup
fi

log "Backup process finished successfully"
