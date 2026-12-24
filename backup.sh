#!/usr/bin/env sh
set -eu
mkdir -p backups
stamp=$(date +%Y%m%d-%H%M%S)
docker compose exec -T app python -c "import sqlite3; src=sqlite3.connect('/data/weddingos.db'); dst=sqlite3.connect('/tmp/backup.db'); src.backup(dst); dst.close(); src.close()"
docker compose cp app:/tmp/backup.db "backups/weddingos-${stamp}.db"
find backups -type f -name 'weddingos-*.db' -mtime +21 -delete
echo "Backup saved: backups/weddingos-${stamp}.db"
