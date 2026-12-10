"""T1.5 — Güvenli loglama: parola ve belirteçler loglarda görünmez (NFR-03c)."""

import json
import logging
from collections.abc import Iterator
from pathlib import Path

import pytest

from app.logging import (
    LOGGER_NAME,
    MASK,
    configure_logging,
    is_sensitive_key,
    mask_text,
    mask_value,
)

SECRET = "SirLi-Deger_9f8e7d"


@pytest.fixture
def log_file(tmp_path: Path) -> Iterator[Path]:
    configure_logging(tmp_path)
    yield tmp_path / "app.log"
    configure_logging(None)  # dosya işleyicisini kapat


def _read(path: Path) -> str:
    for h in logging.getLogger(LOGGER_NAME).handlers:
        h.flush()
    return path.read_text(encoding="utf-8")


# --- Anahtar adları -------------------------------------------------------


@pytest.mark.req("NFR-03")
@pytest.mark.parametrize(
    "key",
    [
        "password",
        "Password",
        "new_password",
        "current_password",
        "password_hash",
        "token",
        "access_token",
        "refresh_token",
        "api_key",
        "llm_api_key",
        "Authorization",
        "secret_key",
        "encryption_key",
        "client_secret",
    ],
)
def test_sensitive_keys(key: str) -> None:
    assert is_sensitive_key(key)


@pytest.mark.req("NFR-03")
@pytest.mark.parametrize("key", ["email", "code", "status", "title", "platform", "user_id"])
def test_ordinary_keys_are_not_masked(key: str) -> None:
    assert not is_sensitive_key(key)


# --- Metin maskeleme ------------------------------------------------------


@pytest.mark.req("NFR-03")
@pytest.mark.parametrize(
    "text",
    [
        f"Authorization: Bearer {SECRET}",
        f"authorization=bearer {SECRET}",
        f'{{"password": "{SECRET}", "email": "a@b.test"}}',
        f"{{'access_token': '{SECRET}'}}",
        f"password={SECRET}&email=a@b.test",
        f"/oauth/callback?state=x&access_token={SECRET}",
        f"api_key: {SECRET}",
        f"refresh_token={SECRET}",
        f"giriş denemesi, parola password={SECRET} reddedildi",
    ],
)
def test_mask_text_hides_secret(text: str) -> None:
    masked = mask_text(text)
    assert SECRET not in masked
    assert MASK in masked


@pytest.mark.req("NFR-03")
def test_mask_text_keeps_ordinary_content() -> None:
    text = '{"email": "elif@kahveci.test", "code": "SCHEDULE_CONFLICT", "status": 409}'
    assert mask_text(text) == text


@pytest.mark.req("NFR-03")
def test_mask_value_is_recursive_and_does_not_mutate_input() -> None:
    data = {
        "email": "a@b.test",
        "password": SECRET,
        "accounts": [{"platform": "TIKTOK", "access_token": SECRET}],
        "note": f"Bearer {SECRET}",
        "count": 3,
    }
    masked = mask_value(data)
    assert masked == {
        "email": "a@b.test",
        "password": MASK,
        "accounts": [{"platform": "TIKTOK", "access_token": MASK}],
        "note": f"Bearer {MASK}",
        "count": 3,
    }
    assert data["password"] == SECRET


# --- Log dosyası (kabul ölçütü: eşleşme 0) --------------------------------


@pytest.mark.req("NFR-03")
def test_log_file_is_json_lines_without_secrets(log_file: Path) -> None:
    log = logging.getLogger(f"{LOGGER_NAME}.test")
    log.info("Kullanıcı girişi: %s", {"email": "a@b.test", "password": SECRET})
    log.warning("Platform yanıtı", extra={"context": {"access_token": SECRET, "platform": "X"}})
    log.info(f"İstek başlığı Authorization: Bearer {SECRET}")
    content = _read(log_file)
    assert SECRET not in content
    lines = [json.loads(line) for line in content.splitlines()]
    assert [entry["level"] for entry in lines] == ["INFO", "WARNING", "INFO"]
    assert lines[1]["context"] == {"access_token": MASK, "platform": "X"}
    assert lines[0]["logger"] == f"{LOGGER_NAME}.test"
    assert lines[0]["ts"].endswith("+00:00")


@pytest.mark.req("NFR-03")
def test_exception_traceback_is_masked(log_file: Path) -> None:
    log = logging.getLogger(f"{LOGGER_NAME}.test")
    try:
        raise RuntimeError(f"bağlantı hatası token={SECRET}")
    except RuntimeError:
        log.exception("Beklenmeyen hata")
    content = _read(log_file)
    assert SECRET not in content
    assert "RuntimeError" in content  # yığın izi log dosyasında kalır (yanıtta değil)


@pytest.mark.req("NFR-03")
def test_configure_logging_is_idempotent(tmp_path: Path) -> None:
    configure_logging(tmp_path)
    configure_logging(tmp_path)
    ours = [h for h in logging.getLogger(LOGGER_NAME).handlers if getattr(h, "_aivo", False)]
    assert len(ours) == 2  # bir dosya + bir konsol
    configure_logging(None)
    ours = [h for h in logging.getLogger(LOGGER_NAME).handlers if getattr(h, "_aivo", False)]
    assert len(ours) == 1  # yalnızca konsol


@pytest.mark.req("NFR-03")
def test_app_writes_masked_log_for_unexpected_error(tmp_path: Path) -> None:
    from fastapi.testclient import TestClient

    from app.main import create_app
    from tests.conftest import make_settings

    app = create_app(make_settings(tmp_path, log_dir=tmp_path / "logs"))

    @app.get("/api/_t/leak")
    def _leak() -> None:
        raise RuntimeError(f"password={SECRET}")

    with TestClient(app, raise_server_exceptions=False) as c:
        assert c.get("/api/_t/leak").status_code == 500
    content = _read(tmp_path / "logs" / "app.log")
    configure_logging(None)
    assert "Beklenmeyen hata" in content
    assert SECRET not in content


@pytest.mark.req("NFR-03")
def test_uvicorn_default_handlers_are_replaced(tmp_path: Path) -> None:
    """Uvicorn'un kendi (maskesiz) erişim log işleyicisi kalmamalı."""
    access = logging.getLogger("uvicorn.access")
    foreign = logging.StreamHandler()
    access.addHandler(foreign)
    configure_logging(tmp_path)
    try:
        assert foreign not in access.handlers
        assert all(getattr(h, "_aivo", False) for h in access.handlers)
        access.info('127.0.0.1 - "GET /cb?access_token=%s HTTP/1.1" 200', SECRET)
        assert SECRET not in _read(tmp_path / "app.log")
    finally:
        configure_logging(None)


@pytest.mark.req("NFR-03", "FR-04")
@pytest.mark.parametrize(
    "line",
    [
        f'127.0.0.1 - "GET /api/social-accounts/callback?code={SECRET}&state=s1 HTTP/1.1" 200',
        f'127.0.0.1 - "GET /api/social-accounts/callback?state=s1&code={SECRET} HTTP/1.1" 409',
        f'127.0.0.1 - "GET /sosyal-hesaplar/geri-donus?code=c1&state={SECRET} HTTP/1.1" 200',
        f'127.0.0.1 - "GET /api/sandbox/oauth/authorize?platform=TIKTOK&state={SECRET} HTTP/1.1"',
    ],
)
def test_d003_oauth_code_and_state_masked_in_urls(line: str) -> None:
    """D-003 (MT-07): OAuth yetkilendirme kodu ve state erişim logunda açık yazılmamalı."""
    masked = mask_text(line)
    assert SECRET not in masked
    assert "c1" not in masked and "s1" not in masked
    assert "/api/" in masked or "/sosyal-hesaplar/" in masked


@pytest.mark.req("NFR-03")
def test_error_code_field_not_masked() -> None:
    """Hata yanıtlarındaki `code` alanı (ör. VALIDATION_ERROR) maskelenmez."""
    text = '{"error": {"code": "VALIDATION_ERROR"}} errorcode=5'
    assert mask_text(text) == text
