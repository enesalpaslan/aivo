#!/usr/bin/env bash
# NFR-01 yük testi (T16.6). Geçici bir veritabanı kurar, referans verisini yükler, uygulamayı
# başlatır ve Locust'u 30 sn artış + 5 dk sabit yükle çalıştırır. Rapor:
# 05_Dynamic_Testing/reports/NFR-01_yuk_testi.md. Gerçek .env'ye dokunmaz.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
BE="$ROOT/03_Application/backend"
OUT="$ROOT/05_Dynamic_Testing/reports"
WORK="$(mktemp -d)"
PORT="${PORT:-8765}"
DURATION="${DURATION:-330s}"   # 30 sn artış + 300 sn sabit
trap 'kill "${SERVER:-0}" 2>/dev/null || true; rm -rf "$WORK"' EXIT

set -a; source "$ROOT/.env.example"; set +a
export DATABASE_URL="sqlite:///$WORK/load.db" MEDIA_DIR="$WORK/media" LOG_DIR="$WORK/logs"
export SECRET_KEY="$(python3 -c 'import secrets;print(secrets.token_urlsafe(40))')"
export ENCRYPTION_KEY="$(python3 -c 'import secrets,base64;print(base64.b64encode(secrets.token_bytes(32)).decode())')"
export LOADTEST_PASSWORD="$DEMO_BUSINESS_PASSWORD"

cd "$BE"
uv run alembic upgrade head >/dev/null
uv run python "$ROOT/tools/seed_reference.py"
uv run uvicorn --factory app.main:create_app --host 127.0.0.1 --port "$PORT" --log-level warning &
SERVER=$!
for _ in $(seq 1 60); do curl -sf "http://127.0.0.1:$PORT/api/health" >/dev/null && break; sleep 0.5; done

mkdir -p "$OUT"
uv run locust -f "$ROOT/tools/loadtest/locustfile.py" --headless \
  -H "http://127.0.0.1:$PORT" -u 20 -r 0.67 -t "$DURATION" --reset-stats \
  --csv "$WORK/locust" --only-summary
cp "$WORK/locust_stats.csv" "$OUT/NFR-01_locust_stats.csv"
cp "$WORK/locust_failures.csv" "$OUT/NFR-01_locust_failures.csv"
uv run python "$ROOT/tools/loadtest/summarize.py" "$WORK/locust_stats.csv" \
  "$OUT/NFR-01_yuk_testi.md" "$(uv run locust --version | awk '{print $2}')"
