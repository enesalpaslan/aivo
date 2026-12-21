#!/usr/bin/env bash
# .env dosyasını ortam değişkeni olarak yükler; komut satırında zaten verilmiş
# değişkenleri EZMEZ (ör. `TEST_MODE=true tools/dev.sh`, .env'de TEST_MODE=false olsa da
# test modunu açar — D-010). Uygulamanın kendisi de (pydantic-settings) aynı önceliği kullanır.
# Kullanım: source tools/lib/load_env.sh && load_env /yol/.env
# macOS bash 3.2 uyumlu.

load_env() {
  local file="$1" line key value
  [ -f "$file" ] || return 0
  while IFS= read -r line || [ -n "$line" ]; do
    line="${line%$'\r'}"
    case "$line" in
      ''|'#'*) continue ;;
    esac
    case "$line" in
      *=*) ;;
      *) continue ;;
    esac
    key="${line%%=*}"
    key="${key#export }"
    key="$(printf '%s' "$key" | tr -d '[:space:]')"
    case "$key" in
      ''|[0-9]*|*[!A-Za-z0-9_]*) continue ;;
    esac
    value="${line#*=}"
    # Çevreleyen tek/çift tırnakları kaldır.
    case "$value" in
      \"*\") value="${value#\"}"; value="${value%\"}" ;;
      \'*\') value="${value#\'}"; value="${value%\'}" ;;
    esac
    if [ -z "${!key+x}" ]; then
      export "$key=$value"
    fi
  done < "$file"
}
