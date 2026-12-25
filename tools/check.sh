#!/usr/bin/env bash
# AIVO — tüm otomatik kontroller (02_Test_Planning/TESTING.md §4).
# Görev kapatmadan önce zorunlu. Bir adım başarısız olsa da hepsi çalışır;
# sonunda özet basılır ve hata varsa çıkış kodu 1 olur.
#
# Kullanım: tools/check.sh            (hepsi)
#           tools/check.sh backend    (yalnızca backend adımları)
#           tools/check.sh frontend   (yalnızca frontend adımları)

set -u
export PATH="/opt/homebrew/bin:$HOME/.local/bin:$PATH"
# Windows (Git Bash): winget ile kurulan uv/ffmpeg kısayolları
if [ -n "${LOCALAPPDATA:-}" ] && command -v cygpath >/dev/null 2>&1; then PATH="$(cygpath -u "$LOCALAPPDATA")/Microsoft/WinGet/Links:$PATH"; fi

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
SCOPE="${1:-all}"

# Coverage eşikleri (NFR-09). COVERAGE_MODE=warn iken eşik altı uyarıdır,
# error iken hatadır. T6.2 tamamlandığında "error" yapılır (GELISTIRME.md T6.2).
COVERAGE_MODE="warn"
MIN_STATEMENT=80
MIN_BRANCH=70

if [ -t 1 ]; then
  RED=$'\033[31m'; GREEN=$'\033[32m'; YELLOW=$'\033[33m'; BOLD=$'\033[1m'; RESET=$'\033[0m'
else
  RED=""; GREEN=""; YELLOW=""; BOLD=""; RESET=""
fi

RESULTS=()
FAILED=0
LOG_DIR="$(mktemp -d)"
trap 'rm -rf "$LOG_DIR"' EXIT

record() { # $1=durum(OK|FAIL|WARN) $2=ad $3=not
  case "$1" in
    OK) RESULTS+=("${GREEN}✓ OK  ${RESET} $2${3:+ — $3}") ;;
    WARN) RESULTS+=("${YELLOW}! UYARI${RESET} $2${3:+ — $3}") ;;
    FAIL) RESULTS+=("${RED}✗ HATA${RESET} $2${3:+ — $3}"); FAILED=1 ;;
  esac
}

run_step() { # $1=ad $2=dizin $3...=komut
  local name="$1" dir="$2"; shift 2
  local log="$LOG_DIR/$(echo "$name" | tr ' /' '__').log"
  printf '%s▶ %s%s\n' "$BOLD" "$name" "$RESET"
  if (cd "$dir" && "$@") >"$log" 2>&1; then
    record OK "$name"
  else
    cat "$log"
    record FAIL "$name"
  fi
}

backend_checks() {
  local be="$ROOT/03_Application/backend"
  run_step "ruff lint" "$be" uv run ruff check .
  run_step "ruff format" "$be" uv run ruff format --check .
  run_step "mypy" "$be" uv run mypy
  run_step "bandit (orta+)" "$be" uv run bandit -q -r app -ll -c pyproject.toml

  # pytest + coverage
  printf '%s▶ pytest + coverage%s\n' "$BOLD" "$RESET"
  local log="$LOG_DIR/pytest.log"
  # -n auto: pytest-xdist ile çekirdek sayısı kadar paralel (K-102; tek başına koşu ≈ 1,6 kat yavaş)
  if (cd "$be" && uv run pytest -q -n auto --cov --cov-report=json:"$LOG_DIR/cov.json" --cov-report=term) >"$log" 2>&1; then
    record OK "pytest" "$(grep -E '^[0-9]+ passed|passed|failed' "$log" | tail -1)"
  else
    cat "$log"
    record FAIL "pytest"
  fi

  # Atlanan ffmpeg testleri
  if grep -q "ffmpeg/ffprobe bulunamadı" "$log"; then
    record WARN "ffmpeg testleri ATLANDI" "ffmpeg kurulu değil; CI'da çalışacak"
  fi

  # Etiketsiz testler
  local untagged
  untagged="$(grep -o 'UNTAGGED_TESTS=[0-9]*' "$log" | cut -d= -f2)"
  if [ -n "$untagged" ]; then
    record WARN "req etiketi olmayan testler" "$untagged adet (pytest çıktısına bak)"
  fi

  # Coverage eşikleri
  if [ -f "$LOG_DIR/cov.json" ]; then
    local cov
    cov="$(uv run --project "$be" python - "$LOG_DIR/cov.json" <<'PY'
import json, sys
t = json.load(open(sys.argv[1]))["totals"]
stmt = 100.0 * t["covered_lines"] / t["num_statements"] if t["num_statements"] else 100.0
br = 100.0 * t["covered_branches"] / t["num_branches"] if t.get("num_branches") else 100.0
print(f"{stmt:.1f} {br:.1f}")
PY
)"
    local stmt="${cov% *}" br="${cov#* }"
    local note="statement %$stmt (≥$MIN_STATEMENT), branch %$br (≥$MIN_BRANCH)"
    if awk "BEGIN{exit !($stmt >= $MIN_STATEMENT && $br >= $MIN_BRANCH)}"; then
      record OK "coverage" "$note"
    elif [ "$COVERAGE_MODE" = "error" ]; then
      record FAIL "coverage" "$note"
    else
      record WARN "coverage" "$note — eşik altı (şimdilik uyarı modu)"
    fi
  fi

  # Karmaşıklık: CC > 10 olan fonksiyonlar backend/.radon-allow'da gerekçeli olmalı
  printf '%s▶ radon (CC ≤ 10)%s\n' "$BOLD" "$RESET"
  local complex
  complex="$(cd "$be" && uv run radon cc app -n C -s 2>/dev/null | grep -E '^\s+[FMC] ' || true)"
  if [ -z "$complex" ]; then
    record OK "radon karmaşıklık"
  else
    local unjustified=""
    while IFS= read -r line; do
      local fn
      fn="$(echo "$line" | awk '{print $3}')"
      if ! grep -qx "$fn" "$be/.radon-allow" 2>/dev/null; then
        unjustified+="$fn "
      fi
    done <<<"$complex"
    echo "$complex"
    if [ -n "$unjustified" ]; then
      record FAIL "radon karmaşıklık" "gerekçesiz CC>10: $unjustified(03_Application/backend/.radon-allow + DECISIONS.md)"
    else
      record OK "radon karmaşıklık" "CC>10 olanlar gerekçeli"
    fi
  fi
}

frontend_checks() {
  local fe="$ROOT/03_Application/frontend"
  if [ ! -d "$fe/node_modules" ]; then
    run_step "npm ci" "$fe" npm ci
  fi
  run_step "oxlint" "$fe" npm run --silent lint
  run_step "prettier" "$fe" npm run --silent format:check
  run_step "tsc" "$fe" npm run --silent typecheck
  run_step "vitest" "$fe" npm run --silent test
  run_step "vite build" "$fe" npm run --silent build
}

secret_scan() {
  printf '%s▶ gizli bilgi taraması%s\n' "$BOLD" "$RESET"
  local hits
  # AKIA kalıbı sözcük sınırı ister: gömülü base64 (ör. sunumdaki video) içindeki rastlantı eşleşmesin
  hits="$(cd "$ROOT" && git ls-files -z --cached --others --exclude-standard \
    | xargs -0 grep -nIE \
      'sk-ant-[A-Za-z0-9_-]{10,}|sk-[A-Za-z0-9]{32,}|ghp_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{30,}|(^|[^A-Za-z0-9+/])AKIA[0-9A-Z]{16}([^A-Za-z0-9+/]|$)|-----BEGIN ([A-Z]+ )?PRIVATE KEY-----' \
      -- 2>/dev/null | grep -v '^tools/check.sh:' || true)"
  local envfiles
  envfiles="$(cd "$ROOT" && git ls-files | grep -E '(^|/)\.env(\..+)?$' | grep -v '\.env\.example$' || true)"
  if [ -z "$hits" ] && [ -z "$envfiles" ]; then
    record OK "gizli bilgi taraması"
  else
    [ -n "$hits" ] && echo "$hits"
    [ -n "$envfiles" ] && echo "Repoda izlenen .env dosyası: $envfiles"
    record FAIL "gizli bilgi taraması" "anahtar/token kalıbı veya izlenen .env bulundu"
  fi
}

case "$SCOPE" in
  backend) backend_checks ;;
  frontend) frontend_checks ;;
  all) backend_checks; frontend_checks ;;
  *) echo "Bilinmeyen kapsam: $SCOPE (all | backend | frontend)"; exit 2 ;;
esac
secret_scan

echo
echo "${BOLD}══════ Kontrol özeti ══════${RESET}"
for r in "${RESULTS[@]}"; do echo "  $r"; done
echo
if [ "$FAILED" -eq 0 ]; then
  echo "${GREEN}${BOLD}TÜM KONTROLLER GEÇTİ${RESET}"
else
  echo "${RED}${BOLD}KONTROLLER BAŞARISIZ — görev kapatılamaz${RESET}"
fi
exit "$FAILED"
