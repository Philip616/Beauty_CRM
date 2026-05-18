#!/bin/sh
set -e

echo "[entrypoint] Initializing database..."
python src/utils/init_db.py

echo "[entrypoint] Starting app..."
exec "$@"
