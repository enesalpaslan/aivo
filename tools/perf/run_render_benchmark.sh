#!/usr/bin/env bash
# NFR-02 render süresi ölçümü (T16.7). Geçici veritabanı + uygulama başlatır, tek bir Pro
# işletme hesabıyla 10 ardışık render ölçer. Rapor: 05_Dynamic_Testing/reports/NFR-02_render_suresi.md.
# Gerçek .env'ye dokunmaz.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
BE="$ROOT/03_Application/backend"
OUT="$ROOT/05_Dynamic_Testing/reports"
WORK="$(mktemp -d)"
PORT="${PORT:-8767}"
trap 'kill "${SERVER:-0}" 2>/dev/null || true; rm -rf "$WORK"' EXIT

set -a; source "$ROOT/.env.example"; set +a
export DATABASE_URL="sqlite:///$WORK/render.db" MEDIA_DIR="$WORK/media" LOG_DIR="$WORK/logs"
export SECRET_KEY="$(python3 -c 'import secrets;print(secrets.token_urlsafe(40))')"
export ENCRYPTION_KEY="$(python3 -c 'import secrets,base64;print(base64.b64encode(secrets.token_bytes(32)).decode())')"

cd "$BE"
uv run alembic upgrade head >/dev/null
uv run python "$ROOT/tools/seed_reference.py" >/dev/null   # Pro plan + marka profili hazır hesaplar
uv run uvicorn --factory app.main:create_app --host 127.0.0.1 --port "$PORT" --log-level warning &
SERVER=$!
for _ in $(seq 1 60); do curl -sf "http://127.0.0.1:$PORT/api/health" >/dev/null && break; sleep 0.5; done

mkdir -p "$OUT"
uv run python "$ROOT/tools/perf/render_benchmark.py" "http://127.0.0.1:$PORT" "$WORK/render.db" \
  "$OUT/NFR-02_render_suresi.md" "isletme01@referans.test" "$DEMO_BUSINESS_PASSWORD"
