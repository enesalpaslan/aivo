"""Yapılandırılmış ve maskelenmiş loglama (NFR-03c).

Her log satırı tek satırlık JSON'dur ve `logs/app.log` dosyasına (döndürmeli) ve
konsola yazılır. Parola, parola özeti, belirteç, API anahtarı ve `Bearer` değerleri
— mesajda, ek alanlarda ve yığın izinde — yazılmadan önce `***` yapılır.
Uygulama kodu `logging.getLogger("aivo.<modül>")` kullanır.
"""

import json
import logging
import re
from datetime import UTC, datetime
from logging.handlers import RotatingFileHandler
from pathlib import Path
from typing import Any

LOGGER_NAME = "aivo"
MASK = "***"
LOG_FILE = "app.log"

_SENSITIVE_EXACT = {"authorization", "token", "secret", "password", "api_key"}
_SENSITIVE_SUFFIXES = ("password", "password_hash", "_token", "_key", "_secret")
_KEY_PATTERN = (
    r"authorization|[a-z_]*password(?:_hash)?|[a-z_]*token|[a-z_]*api_key"
    r"|secret_key|encryption_key|client_secret|secret"
)
# anahtar=değer, anahtar: değer, "anahtar": "değer", 'anahtar': 'değer'
_KV_RE = re.compile(
    rf"""(?P<key>["']?\b(?:{_KEY_PATTERN})\b["']?\s*[:=]\s*)(?P<q>["']?)"""
    rf"""(?:bearer\s+)?(?P<val>[^\s"'&,;}}]+)""",
    re.IGNORECASE,
)
_BEARER_RE = re.compile(r"(?P<p>\bbearer\s+)[A-Za-z0-9._~+/=-]+", re.IGNORECASE)
# URL sorgu dizesindeki OAuth yetkilendirme kodu ve state (D-003, UC-01 E2). Yalnızca
# `?`/`&` sonrası eşleşir; JSON'daki hata `code` alanı etkilenmez.
_OAUTH_QUERY_RE = re.compile(r"(?P<p>[?&](?:code|state)=)[^\s&#\"']+", re.IGNORECASE)

# LogRecord'un standart alanları; bunların dışındakiler `extra` ile gelmiştir.
_STANDARD_ATTRS = set(vars(logging.makeLogRecord({}))) | {"message", "asctime"}


def is_sensitive_key(key: str) -> bool:
    k = key.lower()
    return k in _SENSITIVE_EXACT or k.endswith(_SENSITIVE_SUFFIXES)


def mask_text(text: str) -> str:
    text = _KV_RE.sub(lambda m: f"{m.group('key')}{m.group('q')}{MASK}", text)
    text = _OAUTH_QUERY_RE.sub(lambda m: f"{m.group('p')}{MASK}", text)
    return _BEARER_RE.sub(lambda m: f"{m.group('p')}{MASK}", text)


def mask_value(value: Any) -> Any:
    """Sözlük/liste/metni kopyalayarak maskeler; girdiyi değiştirmez."""
    if isinstance(value, dict):
        return {
            k: MASK if isinstance(k, str) and is_sensitive_key(k) else mask_value(v)
            for k, v in value.items()
        }
    if isinstance(value, list | tuple):
        return [mask_value(v) for v in value]
    if isinstance(value, str):
        return mask_text(value)
    return value


class MaskingJsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        entry: dict[str, Any] = {
            "ts": datetime.fromtimestamp(record.created, UTC).isoformat(timespec="milliseconds"),
            "level": record.levelname,
            "logger": record.name,
            "msg": mask_text(record.getMessage()),
        }
        for key, value in vars(record).items():
            if key not in _STANDARD_ATTRS and not key.startswith("_"):
                entry[key] = MASK if is_sensitive_key(key) else mask_value(value)
        if record.exc_info:
            entry["exc"] = mask_text(self.formatException(record.exc_info))
        return json.dumps(entry, ensure_ascii=False, default=str)


def _tag(handler: logging.Handler) -> logging.Handler:
    handler._aivo = True  # type: ignore[attr-defined]
    handler.setFormatter(MaskingJsonFormatter())
    return handler


def configure_logging(log_dir: Path | None, level: int = logging.INFO) -> None:
    """`aivo` ve `uvicorn` loglarını maskeli JSON'a yönlendirir; tekrar çağrılabilir.

    `log_dir` None ise yalnızca konsola yazılır (dosya işleyicisi kapatılır).
    """
    handlers: list[logging.Handler] = [_tag(logging.StreamHandler())]
    if log_dir is not None:
        log_dir.mkdir(parents=True, exist_ok=True)
        handlers.append(
            _tag(
                RotatingFileHandler(
                    log_dir / LOG_FILE, maxBytes=5_000_000, backupCount=5, encoding="utf-8"
                )
            )
        )
    for name in (LOGGER_NAME, "uvicorn.error", "uvicorn.access"):
        logger = logging.getLogger(name)
        # aivo: yalnızca bizim işleyicilerimiz değişir; uvicorn: varsayılan (maskesiz)
        # işleyicileri dahil hepsi değişir.
        own_only = name == LOGGER_NAME
        for old in [h for h in logger.handlers if getattr(h, "_aivo", False) or not own_only]:
            logger.removeHandler(old)
            if getattr(old, "_aivo", False):
                old.close()
        for h in handlers:
            logger.addHandler(h)
        logger.setLevel(level)
        logger.propagate = False
