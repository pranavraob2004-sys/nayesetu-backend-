#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
SCHEMA_SRC="$ROOT_DIR/schema_clean.sql"

if [ -f "$ROOT_DIR/.env" ]; then
  set -a
  # Load local database settings from .env so the script matches app runtime.
  # shellcheck disable=SC1090
  source "$ROOT_DIR/.env"
  set +a
fi

MYSQL_HOST="${MYSQL_HOST:-127.0.0.1}"
MYSQL_PORT="${MYSQL_PORT:-3306}"
MYSQL_USER="${MYSQL_USER:-root}"
MYSQL_PASSWORD="${MYSQL_PASSWORD:-1234}"
MYSQL_DATABASE="${MYSQL_DATABASE:-indian_c_legal_db}"

if [ ! -f "$SCHEMA_SRC" ]; then
  echo "Missing schema file: $SCHEMA_SRC" >&2
  exit 1
fi

mysql \
  -h "$MYSQL_HOST" \
  -P "$MYSQL_PORT" \
  -u "$MYSQL_USER" \
  -p"$MYSQL_PASSWORD" \
  -e "CREATE DATABASE IF NOT EXISTS \`$MYSQL_DATABASE\` CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;"

mysql \
  -h "$MYSQL_HOST" \
  -P "$MYSQL_PORT" \
  -u "$MYSQL_USER" \
  -p"$MYSQL_PASSWORD" \
  "$MYSQL_DATABASE" < "$SCHEMA_SRC"

echo "Imported clean schema into database: $MYSQL_DATABASE"
