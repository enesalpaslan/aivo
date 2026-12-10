"""T1.1 — Yapılandırma (C-02, C-05, C-07, NFR-03)."""

import base64
from pathlib import Path

import pytest

from app.config import (
    BACKEND_DIR,
    DEFAULT_PLATFORM_PROFILES,
    ROOT_DIR,
    AdapterMode,
    ConfigError,
    PlatformProfile,
    PublishFault,
    TextFault,
    load_platform_profiles,
    load_settings,
)
from app.enums import Platform
from tests.conftest import TEST_ENCRYPTION_KEY, TEST_SECRET_KEY

VALID = {"secret_key": TEST_SECRET_KEY, "encryption_key": TEST_ENCRYPTION_KEY}


def _load(**overrides: object):  # type: ignore[no-untyped-def]
    return load_settings(_env_file=None, **{**VALID, **overrides})


# --- Zorunlu gizli değerler (C-02) -----------------------------------------


@pytest.mark.req("C-02")
def test_missing_secret_and_encryption_key_fail_with_readable_message() -> None:
    with pytest.raises(ConfigError) as exc:
        load_settings(_env_file=None)
    message = str(exc.value)
    assert "SECRET_KEY: zorunlu ama tanımlı değil" in message
    assert "ENCRYPTION_KEY: zorunlu ama tanımlı değil" in message
    assert ".env.example" in message


@pytest.mark.req("C-02")
def test_settings_are_read_from_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("SECRET_KEY", TEST_SECRET_KEY)
    monkeypatch.setenv("ENCRYPTION_KEY", TEST_ENCRYPTION_KEY)
    monkeypatch.setenv("TEST_MODE", "true")
    settings = load_settings(_env_file=None)
    assert settings.test_mode is True
    assert settings.secret_key.get_secret_value() == TEST_SECRET_KEY


@pytest.mark.req("C-02")
def test_settings_are_read_from_env_file(tmp_path: Path) -> None:
    env = tmp_path / ".env"
    env.write_text(f"SECRET_KEY={TEST_SECRET_KEY}\nENCRYPTION_KEY={TEST_ENCRYPTION_KEY}\n")
    settings = load_settings(_env_file=env)
    assert settings.encryption_key_bytes == bytes(range(32))


@pytest.mark.req("C-02")
@pytest.mark.parametrize(("length", "ok"), [(31, False), (32, True), (33, True)])
def test_secret_key_minimum_32_characters(length: int, ok: bool) -> None:
    if ok:
        assert len(_load(secret_key="k" * length).secret_key.get_secret_value()) == length
    else:
        with pytest.raises(ConfigError, match="SECRET_KEY: en az 32 karakter"):
            _load(secret_key="k" * length)


@pytest.mark.req("NFR-03", "C-02")
@pytest.mark.parametrize(
    ("key", "ok"),
    [
        (base64.b64encode(bytes(31)).decode(), False),
        (base64.b64encode(bytes(32)).decode(), True),
        (base64.b64encode(bytes(33)).decode(), False),
    ],
)
def test_encryption_key_must_decode_to_exactly_32_bytes(key: str, ok: bool) -> None:
    if ok:
        assert len(_load(encryption_key=key).encryption_key_bytes) == 32
    else:
        with pytest.raises(ConfigError, match="ENCRYPTION_KEY: base64 çözülünce tam 32 bayt"):
            _load(encryption_key=key)


@pytest.mark.req("NFR-03", "C-02")
def test_example_placeholder_encryption_key_is_rejected() -> None:
    with pytest.raises(ConfigError, match="ENCRYPTION_KEY: geçerli bir base64 metni değil"):
        _load(encryption_key="degistir-beni-32-bayt-base64-anahtar")


@pytest.mark.req("C-02")
def test_secret_values_are_not_shown_in_repr() -> None:
    settings = _load()
    assert TEST_SECRET_KEY not in repr(settings)
    assert TEST_ENCRYPTION_KEY not in repr(settings)


# --- Varsayılanlar ve seçenekler (C-01, C-07) -------------------------------


@pytest.mark.req("C-07")
def test_test_mode_is_off_by_default() -> None:
    assert _load().test_mode is False


@pytest.mark.req("C-01")
def test_defaults_mock_adapters_without_fault_injection() -> None:
    settings = _load()
    assert settings.adapter_mode is AdapterMode.MOCK
    assert settings.fault_llm is TextFault.NONE
    assert settings.fault_tts is TextFault.NONE
    assert settings.fault_visual is TextFault.NONE
    assert settings.fault_publish is PublishFault.NONE
    assert settings.fault_latency_ms == 0


@pytest.mark.req("C-01")
def test_fault_injection_can_be_enabled_by_configuration() -> None:
    settings = _load(fault_llm="timeout", fault_publish="rate_limit", fault_latency_ms=500)
    assert settings.fault_llm is TextFault.TIMEOUT
    assert settings.fault_publish is PublishFault.RATE_LIMIT
    assert settings.fault_latency_ms == 500


@pytest.mark.req("C-01")
@pytest.mark.parametrize(
    ("field", "value"),
    [("adapter_mode", "openai"), ("fault_llm", "explode"), ("fault_latency_ms", -1)],
)
def test_invalid_adapter_options_are_rejected(field: str, value: object) -> None:
    with pytest.raises(ConfigError, match=field.upper()):
        _load(**{field: value})


@pytest.mark.req("C-04")
def test_relative_paths_resolve_against_repository_root() -> None:
    settings = _load(
        media_dir="media",
        log_dir="./logs",
        database_url="sqlite:///./03_Application/backend/aivo.db",
    )
    assert settings.media_dir == ROOT_DIR / "media"
    assert settings.log_dir == ROOT_DIR / "logs"
    assert settings.database_url == f"sqlite:///{BACKEND_DIR / 'aivo.db'}"


@pytest.mark.req("C-04")
@pytest.mark.parametrize(
    "url", ["sqlite:///:memory:", "sqlite:////abs/aivo.db", "postgresql://u@h/db"]
)
def test_absolute_memory_and_non_sqlite_urls_are_kept(url: str) -> None:
    assert _load(database_url=url).database_url == url


# --- Platform profilleri (SRS 5.2, C-05) -----------------------------------


@pytest.mark.req("C-05")
def test_default_platform_profiles_match_srs_table_5_2() -> None:
    assert load_platform_profiles(DEFAULT_PLATFORM_PROFILES) == {
        Platform.YOUTUBE_SHORTS: PlatformProfile(15, 60, 100, 30),
        Platform.TIKTOK: PlatformProfile(15, 180, 2200, 30),
        Platform.INSTAGRAM_REELS: PlatformProfile(15, 90, 2200, 30),
    }


@pytest.mark.req("C-05")
def test_platform_profiles_come_from_configured_file(tmp_path: Path) -> None:
    path = tmp_path / "p.yaml"
    path.write_text(
        DEFAULT_PLATFORM_PROFILES.read_text().replace("max_duration_s: 60", "max_duration_s: 59")
    )
    profiles = load_platform_profiles(_load(platform_profiles_path=path).platform_profiles_path)
    assert profiles[Platform.YOUTUBE_SHORTS].max_duration_s == 59


def _write(tmp_path: Path, text: str) -> Path:
    path = tmp_path / "p.yaml"
    path.write_text(text)
    return path


_ROW = "min_duration_s: 15\n  max_duration_s: 60\n  caption_max_length: 100\n  max_hashtags: 30"


@pytest.mark.req("C-05")
@pytest.mark.parametrize(
    ("text", "message"),
    [
        (f"YOUTUBE_SHORTS:\n  {_ROW}\nTIKTOK:\n  {_ROW}\n", "Eksik: INSTAGRAM_REELS"),
        (
            f"YOUTUBE_SHORTS:\n  {_ROW}\nTIKTOK:\n  {_ROW}\nINSTAGRAM_REELS:\n  {_ROW}\n"
            f"VIMEO:\n  {_ROW}\n",
            "Bilinmeyen: VIMEO",
        ),
        ("- liste\n", "eşleme"),
        ("a: [\n", "geçerli YAML değil"),
    ],
)
def test_malformed_platform_profile_file_is_rejected(
    tmp_path: Path, text: str, message: str
) -> None:
    with pytest.raises(ConfigError, match=message):
        load_platform_profiles(_write(tmp_path, text))


@pytest.mark.req("C-05")
@pytest.mark.parametrize(
    ("row", "message"),
    [
        (_ROW.replace("max_hashtags: 30", "max_hashtags: 0"), "max_hashtags: pozitif tamsayı"),
        (_ROW.replace("max_hashtags: 30", "max_hashtags: '30'"), "pozitif tamsayı"),
        (_ROW.replace("max_hashtags: 30", "max_hashtags: true"), "pozitif tamsayı"),
        (_ROW.replace("\n  max_hashtags: 30", ""), "alanlar tam olarak"),
        (_ROW.replace("min_duration_s: 15", "min_duration_s: 61"), "asgari süre azami"),
    ],
)
def test_invalid_platform_profile_values_are_rejected(
    tmp_path: Path, row: str, message: str
) -> None:
    text = "".join(f"{p.value}:\n  {row}\n" for p in Platform)
    with pytest.raises(ConfigError, match=message):
        load_platform_profiles(_write(tmp_path, text))


@pytest.mark.req("C-05")
def test_missing_platform_profile_file_is_reported(tmp_path: Path) -> None:
    with pytest.raises(ConfigError, match="okunamadı"):
        load_platform_profiles(tmp_path / "yok.yaml")


@pytest.mark.req("C-02")
def test_repository_root_contains_env_example_and_requirements() -> None:
    """ROOT_DIR, aşama klasörlü repo kökünü göstermeli (kök .env burada aranır)."""
    assert (ROOT_DIR / ".env.example").is_file()
    assert (ROOT_DIR / "01_Requirements").is_dir()
    assert BACKEND_DIR == ROOT_DIR / "03_Application" / "backend"
