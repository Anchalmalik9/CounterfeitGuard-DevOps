#!/bin/sh
# Container start-up: wait for PostgreSQL, apply migrations, optionally seed demo data.
set -e

if [ "${DB_ENGINE:-sqlite}" = "postgres" ]; then
  echo "Waiting for PostgreSQL at ${DB_HOST:-db}:${DB_PORT:-5432} ..."
  python - <<'PY'
import os, socket, sys, time
host, port = os.getenv("DB_HOST", "db"), int(os.getenv("DB_PORT", "5432"))
for attempt in range(60):
    try:
        socket.create_connection((host, port), timeout=2).close()
        print("PostgreSQL is reachable.")
        sys.exit(0)
    except OSError:
        time.sleep(1)
print("PostgreSQL did not become reachable in 60s", file=sys.stderr)
sys.exit(1)
PY
fi

python manage.py migrate --noinput

if [ "${SEED_DEMO:-false}" = "true" ]; then
  python manage.py seed_demo
fi

exec "$@"
