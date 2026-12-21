#!/usr/bin/env bash
# AIVO — geliştirme sunucularını birlikte başlatır.
#   backend : http://localhost:8000  (FastAPI, kod değişince yeniden yüklenir)
#   frontend: http://localhost:5173  (Vite; /api istekleri backend'e gider)
# Ctrl+C ikisini birden kapatır.
#
# Kök dizindeki .env dosyası varsa ortam değişkeni olarak yüklenir (komut satırındaki değerler önceliklidir).
# Test modu için: TEST_MODE=true tools/dev.sh

set -euo pipefail
export PATH="/opt/homebrew/bin:$HOME/.local/bin:$PATH"
# Windows (Git Bash): winget ile kurulan uv/ffmpeg kısayolları
if [ -n "${LOCALAPPDATA:-}" ] && command -v cygpath >/dev/null 2>&1; then PATH="$(cygpath -u "$LOCALAPPDATA")/Microsoft/WinGet/Links:$PATH"; fi

ROOT="$(cd "$(dirname "$0")/.." && pwd)"

# Komut satırında verilen değişkenler (ör. TEST_MODE=true) .env'deki değerden önceliklidir (D-010).
# shellcheck disable=SC1091
source "$ROOT/tools/lib/load_env.sh"
load_env "$ROOT/.env"

port_in_use() { # lsof yoksa (Windows Git Bash) bash'in /dev/tcp'siyle bağlanmayı dene
  if command -v lsof >/dev/null 2>&1; then
    lsof -nP -iTCP:"$1" -sTCP:LISTEN >/dev/null 2>&1
  else
    (exec 3<>"/dev/tcp/127.0.0.1/$1") 2>/dev/null
  fi
}

for port in 8000 5173; do
  if port_in_use "$port"; then
    echo "Port $port kullanımda. Önceki sunucuyu kapatın (macOS: lsof -nP -iTCP:$port -sTCP:LISTEN, Windows: netstat -ano | findstr :$port)."
    exit 1
  fi
done

if [ ! -d "$ROOT/03_Application/frontend/node_modules" ]; then
  (cd "$ROOT/03_Application/frontend" && npm ci)
fi

pids=()
cleanup() {
  for pid in "${pids[@]}"; do kill "$pid" 2>/dev/null || true; done
  wait 2>/dev/null || true
}
trap cleanup EXIT INT TERM

echo "Veritabanı şeması güncelleniyor (alembic upgrade head)…"
(cd "$ROOT/03_Application/backend" && uv run alembic upgrade head) || { echo "Göç başarısız; uygulama başlatılmadı."; exit 1; }

(cd "$ROOT/03_Application/backend" && exec uv run uvicorn --factory app.main:create_app --host 127.0.0.1 --port 8000 --reload) &
pids+=($!)

(cd "$ROOT/03_Application/frontend" && exec npx vite --port 5173 --strictPort) &
pids+=($!)

echo
echo "AIVO çalışıyor →  http://localhost:5173   (API: http://localhost:8000/api/health)"
echo "Kapatmak için Ctrl+C"
echo

# macOS'un bash 3.2'sinde "wait -n" yok: biri kapanana kadar bekle, sonra diğerini de kapat.
while kill -0 "${pids[0]}" 2>/dev/null && kill -0 "${pids[1]}" 2>/dev/null; do
  sleep 1
done
echo "Sunuculardan biri kapandı; diğeri de durduruluyor."
