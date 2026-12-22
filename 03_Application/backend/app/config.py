"""Uygulama yapılandırması (SRS C-02, C-05, C-07).

Gizli değerler yalnızca ortam değişkenlerinden (veya gitignore'daki kök `.env`
dosyasından) okunur. Zorunlu bir değer eksik ya da geçersizse uygulama
açılmaz ve hangi değişkenin düzeltileceğini Türkçe olarak söyleyen
`ConfigError` fırlatılır.
"""

import base64
import binascii
from dataclasses import dataclass
from decimal import Decimal
from enum import StrEnum
from functools import lru_cache
from pathlib import Path
from typing import Any

import yaml
from pydantic import Field, SecretStr, ValidationError, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

from app.enums import Platform

BACKEND_DIR = Path(__file__).resolve().parent.parent
# Repo kökü: <kök>/03_Application/backend/app/config.py → iki üst dizin (CLAUDE.md §2)
ROOT_DIR = BACKEND_DIR.parent.parent
DEFAULT_PLATFORM_PROFILES = BACKEND_DIR / "config" / "platform_profiles.yaml"

SECRET_KEY_MIN_LENGTH = 32
ENCRYPTION_KEY_BYTES = 32  # AES-256 (NFR-03)


class ConfigError(RuntimeError):
    """Yapılandırma eksik veya geçersiz; uygulama başlatılamaz."""


class AdapterMode(StrEnum):
    MOCK = "mock"  # varsayılan; testler ve UAT (DECISIONS K-02)
    REAL = "real"  # isteğe bağlı gerçek demo modu: Gemini + Pixabay (K-75, K-76, CR-02)


class TextFault(StrEnum):
    """Metin/ses/görsel mock adaptörlerine enjekte edilecek hata (C-01, NFR-05d)."""

    NONE = "none"
    TIMEOUT = "timeout"
    SERVER_ERROR = "server_error"
    INVALID_OUTPUT = "invalid_output"
    BANNED_WORD = "banned_word"


class PublishFault(StrEnum):
    """Sandbox platform yükleyicisine enjekte edilecek hata (BR-09)."""

    NONE = "none"
    TIMEOUT = "timeout"
    SERVER_ERROR = "server_error"  # geçici (5xx)
    RATE_LIMIT = "rate_limit"  # geçici (429)
    PERMANENT = "permanent"  # kalıcı (4xx)


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=ROOT_DIR / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
        frozen=True,
    )

    database_url: str = f"sqlite:///{BACKEND_DIR / 'aivo.db'}"
    secret_key: SecretStr
    encryption_key: SecretStr
    test_mode: bool = False  # C-07: varsayılan kapalı
    background_worker: bool = True  # arka plan iş thread'i (testlerde kapalı, K-04)
    media_dir: Path = ROOT_DIR / "media"
    log_dir: Path = ROOT_DIR / "logs"
    platform_profiles_path: Path = DEFAULT_PLATFORM_PROFILES
    adapter_mode: AdapterMode = AdapterMode.MOCK
    # Türkçe karakter içeren TrueType font (mock görsel, altyazı). Boşsa sistem fontu aranır.
    font_path: Path | None = None

    # Gerçek demo modu (ADAPTER_MODE=real, K-75): anahtarlar yalnızca .env'de
    gemini_api_key: SecretStr | None = None
    pixabay_api_key: SecretStr | None = None
    # v2.0 trend kaynağı (K-114): YouTube Data API anahtarı; GERÇEK modda yoksa trend kapalı
    youtube_api_key: SecretStr | None = None
    gemini_text_model: str = "gemini-3.5-flash-lite"  # hızlı; flash-latest 60 sn+ (K-76)
    gemini_tts_model: str = "gemini-3.1-flash-tts-preview"
    # Geçici hatada (429/5xx) iki denemeden sonra kullanılacak yedek modeller (K-78); boş = yok
    gemini_text_fallback_model: str | None = "gemini-3.1-flash-lite"
    gemini_tts_fallback_model: str | None = "gemini-3.8-flash-tts"
    # v2.0 video hattı (K-96): Imagen ve Veo 3.1 önizleme kapandı → Nano Banana ve Gemini Omni
    gemini_image_model: str = "gemini-3.1-flash-image"
    gemini_video_model: str = "gemini-omni-1.2-flash"

    # Gerçek platform yayını (FR-22, K-106/K-107): uygulama kimlikleri yalnızca .env'de.
    # Kimliği girilmeyen platform GERÇEK modda bağlanamaz (hesaplar ekranında gösterilmez).
    youtube_client_id: str | None = None
    youtube_client_secret: SecretStr | None = None
    instagram_app_id: str | None = None
    instagram_app_secret: SecretStr | None = None
    instagram_config_id: str | None = None  # birleşik giriş yapılandırması (K-122)
    tiktok_client_key: str | None = None
    tiktok_client_secret: SecretStr | None = None
    tiktok_audited: bool = False  # denetlenmemiş uygulama yalnızca SELF_ONLY paylaşır
    # Kullanıcının uygulamayı açtığı adres (OAuth sonrası buraya dönülür) ve https tüneli
    app_base_url: str = "http://localhost:5173"
    public_base_url: str | None = None

    # Video başı maliyet sınırı ve birim fiyatlar, ABD doları (BR-19, K-81, K-96)
    video_cost_limit_usd: Decimal = Field(
        default=Decimal("1.00"), ge=Decimal("0.10"), le=Decimal("5.00")
    )
    price_image_usd: Decimal = Field(default=Decimal("0.067"), ge=0)
    price_clip_second_usd: Decimal = Field(default=Decimal("0.07"), ge=0)
    price_speech_1k_chars_usd: Decimal = Field(default=Decimal("0.035"), ge=0)
    price_text_call_usd: Decimal = Field(default=Decimal("0.005"), ge=0)

    # Mock hata enjeksiyonu (yalnızca manuel test; otomatik testler fikstürle açar)
    fault_llm: TextFault = TextFault.NONE
    fault_tts: TextFault = TextFault.NONE
    fault_visual: TextFault = TextFault.NONE
    fault_trend: TextFault = TextFault.NONE  # v2.0 trend adaptörleri (video arama, analiz, fikir)
    fault_publish: PublishFault = PublishFault.NONE
    fault_latency_ms: int = Field(default=0, ge=0, le=120_000)

    @field_validator("secret_key")
    @classmethod
    def _secret_key_long_enough(cls, value: SecretStr) -> SecretStr:
        if len(value.get_secret_value()) < SECRET_KEY_MIN_LENGTH:
            raise ValueError(f"en az {SECRET_KEY_MIN_LENGTH} karakter olmalı")
        return value

    @field_validator("encryption_key")
    @classmethod
    def _encryption_key_is_32_bytes(cls, value: SecretStr) -> SecretStr:
        try:
            raw = base64.b64decode(value.get_secret_value(), validate=True)
        except (binascii.Error, ValueError):
            raise ValueError("geçerli bir base64 metni değil") from None
        if len(raw) != ENCRYPTION_KEY_BYTES:
            raise ValueError(f"base64 çözülünce tam {ENCRYPTION_KEY_BYTES} bayt olmalı")
        return value

    @field_validator(
        "gemini_api_key",
        "pixabay_api_key",
        "youtube_api_key",
        "youtube_client_id",
        "youtube_client_secret",
        "instagram_app_id",
        "instagram_app_secret",
        "instagram_config_id",
        "tiktok_client_key",
        "tiktok_client_secret",
        "public_base_url",
        "gemini_text_fallback_model",
        "gemini_tts_fallback_model",
        mode="before",
    )
    @classmethod
    def _empty_key_is_none(cls, value: object) -> object:
        return None if value == "" else value

    @model_validator(mode="after")
    def _real_mode_needs_keys(self) -> "Settings":
        if self.adapter_mode is AdapterMode.REAL:
            missing = [
                name
                for name, key in (
                    ("GEMINI_API_KEY", self.gemini_api_key),
                    # K-97: Pixabay yalnızca GEMINI_IMAGE_MODEL boşsa görsel kaynağıdır
                    *(
                        ()
                        if self.gemini_image_model.strip()
                        else (("PIXABAY_API_KEY", self.pixabay_api_key),)
                    ),
                )
                if key is None or not key.get_secret_value().strip()
            ]
            if missing:
                raise ValueError(f"ADAPTER_MODE=real için {', '.join(missing)} tanımlı olmalı")
            self._check_platform_keys()
        return self

    def _check_platform_keys(self) -> None:
        if (self.instagram_app_id or self.tiktok_client_key) and not self.public_base_url:
            # Instagram ve TikTok yalnızca https dönüş adresi kabul eder (K-106)
            raise ValueError("Instagram/TikTok için PUBLIC_BASE_URL (https) tanımlı olmalı")
        if self.instagram_app_id and not self.instagram_config_id:
            # Birleşik girişte izinler panel yapılandırmasındadır (K-122)
            raise ValueError("Instagram için INSTAGRAM_CONFIG_ID tanımlı olmalı")

    @field_validator("font_path", mode="before")
    @classmethod
    def _empty_font_path_is_none(cls, value: object) -> object:
        return None if value == "" else value

    @field_validator("media_dir", "log_dir", "platform_profiles_path", "font_path")
    @classmethod
    def _resolve_relative_to_root(cls, value: Path | None) -> Path | None:
        if value is None:
            return None
        return value if value.is_absolute() else (ROOT_DIR / value).resolve()

    @field_validator("database_url")
    @classmethod
    def _resolve_sqlite_path(cls, value: str) -> str:
        prefix = "sqlite:///"
        if value.startswith(prefix) and not value.startswith(prefix + "/"):
            relative = value.removeprefix(prefix)
            if relative and relative != ":memory:":
                return prefix + str((ROOT_DIR / relative).resolve())
        return value

    @property
    def encryption_key_bytes(self) -> bytes:
        return base64.b64decode(self.encryption_key.get_secret_value())


@dataclass(frozen=True)
class PlatformProfile:
    """SRS 5.2'deki bir platform satırı."""

    min_duration_s: int
    max_duration_s: int
    caption_max_length: int
    max_hashtags: int


_PROFILE_FIELDS = ("min_duration_s", "max_duration_s", "caption_max_length", "max_hashtags")


def _parse_profile(name: str, raw: Any) -> PlatformProfile:
    if not isinstance(raw, dict) or set(raw) != set(_PROFILE_FIELDS):
        raise ConfigError(
            f"Platform profili {name}: alanlar tam olarak {', '.join(_PROFILE_FIELDS)} olmalı."
        )
    values: dict[str, int] = {}
    for field in _PROFILE_FIELDS:
        number = raw[field]
        if type(number) is not int or number <= 0:
            raise ConfigError(f"Platform profili {name}.{field}: pozitif tamsayı olmalı.")
        values[field] = number
    profile = PlatformProfile(**values)
    if profile.min_duration_s > profile.max_duration_s:
        raise ConfigError(f"Platform profili {name}: asgari süre azami süreden büyük olamaz.")
    return profile


def load_platform_profiles(path: Path) -> dict[Platform, PlatformProfile]:
    """YAML'dan SRS 5.2 profillerini okur; her platform tam bir kez tanımlı olmalıdır."""
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
    except OSError as exc:
        raise ConfigError(f"Platform profili dosyası okunamadı: {path} ({exc.strerror})") from None
    except yaml.YAMLError:
        raise ConfigError(f"Platform profili dosyası geçerli YAML değil: {path}") from None
    if not isinstance(data, dict):
        raise ConfigError(f"Platform profili dosyası bir eşleme (mapping) olmalı: {path}")

    expected = {p.value for p in Platform}
    missing = sorted(expected - set(data))
    unknown = sorted(set(data) - expected)
    if missing or unknown:
        raise ConfigError(
            "Platform profilleri hatalı."
            + (f" Eksik: {', '.join(missing)}." if missing else "")
            + (f" Bilinmeyen: {', '.join(map(str, unknown))}." if unknown else "")
        )
    return {Platform(name): _parse_profile(name, data[name]) for name in sorted(expected)}


def _format_validation_error(exc: ValidationError) -> str:
    lines = []
    for err in exc.errors():
        env_name = "_".join(str(part) for part in err["loc"]).upper()
        if not env_name:  # model düzeyi kural (ör. gerçek modda eksik anahtar)
            lines.append(f"  - {err['msg'].removeprefix('Value error, ')}")
        elif err["type"] == "missing":
            lines.append(f"  - {env_name}: zorunlu ama tanımlı değil")
        else:
            lines.append(f"  - {env_name}: {err['msg'].removeprefix('Value error, ')}")
    return (
        "Yapılandırma hatası — uygulama başlatılamadı. Şu ortam değişkenlerini düzeltin "
        "(kök dizindeki .env dosyası; örnek: .env.example):\n" + "\n".join(lines)
    )


def load_settings(**overrides: Any) -> Settings:
    """Ortamdan `Settings` üretir; hata varsa okunabilir `ConfigError` fırlatır."""
    try:
        return Settings(**overrides)
    except ValidationError as exc:
        raise ConfigError(_format_validation_error(exc)) from None


@lru_cache
def get_settings() -> Settings:
    return load_settings()
