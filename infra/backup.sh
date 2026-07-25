#!/usr/bin/env bash
# Dump the DevLockIn database into the persistent backup volume.
# Usage: ./infra/backup.sh
set -euo pipefail

STAMP="$(date +%Y%m%d-%H%M%S)"
docker exec devlockin-db \
  sh -c "pg_dump -U devlockin -d devlockin -F c -f /backups/devlockin-${STAMP}.dump"

echo "Backup written inside the devlockin_pgbackup volume: devlockin-${STAMP}.dump"
echo "List backups:  docker exec devlockin-db ls -lh /backups"
