#!/usr/bin/env bash
# NFR-08 zamanlayıcı zamanlılığı ölçümü (T16.8). Geçici veritabanı + referans verisi; 20 yayın
# ve 10 slot sunucu açıldıktan sonraki iki dakikaya alınır; sunucu gerçek saatle çalışır;
# hedefler + 2,5 dk sonra ölçülür. Rapor: 05_Dynamic_Testing/reports/NFR-08_zamanlayici.md.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
BE="$ROOT/03_Application/backend"
OUT="$ROOT/05_Dynamic_Testing/reports"
WORK="$(mktemp -d)"
PORT="${PORT:-8768}"
LEAD="${LEAD:-60}"
trap 'kill "${SERVER:-0}" 2>/dev/null || true; rm -rf "$WORK"' EXIT

set -a; source "$ROOT/.env.example"; set +a
export DATABASE_URL="sqlite:///$WORK/timeliness.db" MEDIA_DIR="$WORK/media" LOG_DIR="$WORK/logs"
export SECRET_KEY="$(python3 -c 'import secrets;print(secrets.token_urlsafe(40))')"
export ENCRYPTION_KEY="$(python3 -c 'import secrets,base64;print(base64.b64encode(secrets.token_bytes(32)).decode())')"
export TIMELINESS_TARGETS="$WORK/targets.json"

cd "$BE"
uv run alembic upgrade head >/dev/null
uv run python "$ROOT/tools/seed_reference.py" >/dev/null
uv run python "$ROOT/tools/perf/scheduler_timeliness.py" prepare "$LEAD"
uv run uvicorn --factory app.main:create_app --host 127.0.0.1 --port "$PORT" --log-level warning &
SERVER=$!
for _ in $(seq 1 60); do curl -sf "http://127.0.0.1:$PORT/api/health" >/dev/null && break; sleep 0.5; done

# Son hedef (ilk hedef + 1 dk) + 2,5 dk payı bekle
WAIT=$((LEAD + 60 + 60 + 150))
echo "Ölçüm için ${WAIT} sn bekleniyor…"
sleep "$WAIT"
mkdir -p "$OUT"
uv run python "$ROOT/tools/perf/scheduler_timeliness.py" measure "$OUT/NFR-08_zamanlayici.md"
