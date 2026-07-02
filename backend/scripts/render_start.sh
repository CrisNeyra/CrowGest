#!/usr/bin/env bash
set -euo pipefail

echo "Aplicando migraciones Alembic..."
alembic upgrade head

echo "Iniciando uvicorn..."
exec uvicorn app.main:app --host 0.0.0.0 --port "${PORT:-8000}" --workers 2
