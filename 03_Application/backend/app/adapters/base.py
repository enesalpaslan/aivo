"""Dış servis adaptör arayüzleri (C-01, SRS 6.3).

Servisler yalnızca bu Protocol'leri ve veri tiplerini görür; hangi uygulamanın
(mock, sandbox, ileride gerçek) kullanılacağına `adapters/factory.py` karar verir.
Adaptörler hata durumunda yalnızca bu modüldeki istisnaları fırlatır; SRS hata
kodlarına (`AI_SERVICE_UNAVAILABLE`, `AI_INVALID_OUTPUT`, BR-09 yeniden deneme…)
çeviri servis katmanında yapılır.
"""

from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum
from pathlib import Path
from typing import Protocol

from app.enums import Language, Platform, Sector, Tone, VisualStyle, Voice

# Zaman aşımları (ARCHITECTURE §5): servisler bu sürelerle çağırır.
LLM_TIMEOUT_S = 30  # FR-06d
PLATFORM_TIMEOUT_S = 60
RENDER_TIMEOUT_S = 600


class AdapterKind(StrEnum):
    SCRIPT = "script"
    CAPTION = "caption"
    TOPIC = "topic"
    SPEECH = "speech"
    VISUAL = "visual"
    PUBLISHER = "publisher"
    COMPOSER = "composer"
    CLIP = "clip"  # v2.0 açılış klibi (FR-20(b)); yalnızca gerçek modda
    VIDEO_SEARCH = "video_search"  # v2.0 trend kaynakları (FR-23c)
    VIDEO_ANALYZER = "video_analyzer"  # v2.0 trend videosu analizi (FR-23d)
    TREND_WRITER = "trend_writer"  # v2.0 arama ifadeleri ve fikir uyarlama (FR-23b, e)


# --- Hatalar -------------------------------------------------------------------


class AdapterError(Exception):
    """Adaptör çağrısı başarısız (tüm adaptör hatalarının tabanı)."""


class AdapterTimeout(AdapterError):
    """Servis süresi içinde yanıt vermedi."""


class AdapterUnavailable(AdapterError):
    """Servis hata döndürdü (5xx vb.)."""


class AdapterInvalidOutput(AdapterError):
    """Servis yanıtı beklenen biçimde değil (ayrıştırılamadı)."""


class ComposeError(AdapterError):
    """Video birleştirme başarısız (geçersiz girdi veya FFmpeg hatası)."""


class PublishError(AdapterError):
    """Platform yüklemesi başarısız; `transient` BR-09 yeniden deneme sınıfıdır."""

    def __init__(self, error_code: str, *, transient: bool) -> None:
        super().__init__(error_code)
        self.error_code = error_code  # PublishAttempt.error_code olarak kaydedilir
        self.transient = transient


# --- Veri tipleri ----------------------------------------------------------------


@dataclass(frozen=True)
class BrandContext:
    """Marka profilinin AI'ya giden bağlamı (FR-15c)."""

    business_name: str
    sector: Sector
    audience: str
    tone: Tone
    cta: str | None = None
    banned_words: tuple[str, ...] = ()


@dataclass(frozen=True)
class ScriptScene:
    narration: str
    visual_description: str


@dataclass(frozen=True)
class Script:
    title: str
    scenes: tuple[ScriptScene, ...]


@dataclass(frozen=True)
class Caption:
    text: str
    hashtags: tuple[str, ...] = ()


@dataclass(frozen=True)
class Speech:
    path: Path
    duration_s: float


@dataclass(frozen=True)
class AuthorizedAccount:
    platform_account_id: str
    handle: str
    access_token: str
    expires_at: datetime
    # v2.0 (FR-22a/e): yenileme kimliği, verilen kapsamlar, platformun görünürlük kısıtı
    refresh_token: str | None = None
    scopes: str | None = None
    visibility_limit: str | None = None


@dataclass(frozen=True)
class TokenGrant:
    """Yenilemenin sonucu (BR-23). `refresh_token` None ise eskisi geçerli kalır."""

    access_token: str
    expires_at: datetime
    refresh_token: str | None = None


@dataclass(frozen=True)
class UploadResult:
    platform_post_id: str
    url: str
    visibility: str | None = None  # platformun bildirdiği görünürlük (ör. private), K-106


@dataclass(frozen=True)
class ComposeScene:
    image_path: Path
    audio_path: Path
    subtitle: str


@dataclass(frozen=True)
class ComposedVideo:
    path: Path
    duration_s: float


@dataclass(frozen=True)
class ComposeRequest:
    scenes: tuple[ComposeScene, ...]
    output_path: Path
    cta: str | None = None  # son sahnede gösterilir (FR-08)
    opening_clip: Path | None = None  # ilk sahnenin görseli yerine (FR-20(b)); sesi kullanılmaz


# --- Arayüzler -------------------------------------------------------------------


class ScriptGenerator(Protocol):
    def generate_script(
        self,
        *,
        topic: str,
        language: Language,
        target_duration_s: int,
        brand: BrandContext,
        inspiration: str | None = None,  # FR-24(a): trend fikri bağlamı
    ) -> Script: ...


class CaptionGenerator(Protocol):
    def generate_caption(
        self, *, script: Script, platform: Platform, brand: BrandContext
    ) -> Caption: ...


class TopicSuggester(Protocol):
    def suggest_topics(
        self, *, brand: BrandContext, pillar: str, exclude: tuple[str, ...]
    ) -> list[str]: ...


class SpeechSynthesizer(Protocol):
    def synthesize(self, *, text: str, voice: Voice, output_path: Path) -> Speech: ...


class VisualProvider(Protocol):
    def get_visual(self, *, description: str, style: VisualStyle, output_path: Path) -> Path: ...


class VideoClipProvider(Protocol):
    """Açılış klibi (FR-20(b), v2.0): ilk sahnenin tanımından 9:16, `duration_s` saniyelik MP4."""

    def generate_clip(
        self, *, description: str, style: VisualStyle, duration_s: int, output_path: Path
    ) -> Path: ...


class PlatformPublisher(Protocol):
    def authorize_url(self, *, platform: Platform, state: str, redirect_uri: str) -> str: ...

    def exchange_code(
        self, *, platform: Platform, code: str, redirect_uri: str
    ) -> AuthorizedAccount: ...

    def refresh(self, *, platform: Platform, refresh_token: str) -> TokenGrant: ...

    def upload(
        self,
        *,
        platform: Platform,
        access_token: str,
        video_path: Path,
        caption: str,
        title: str | None = None,
    ) -> UploadResult: ...


@dataclass(frozen=True)
class FoundVideo:
    """Video arama sonucu (SRS 6.3 VideoSearch çıktısı; BR-22 için dil ve görünürlük)."""

    platform_video_id: str
    title: str
    channel: str
    duration_s: int
    views: int
    published_at: datetime
    thumbnail_url: str
    url: str
    is_public: bool = True
    language: str | None = None


class VideoSearch(Protocol):
    def search_short_videos(
        self, *, query: str, region: str, language: str, published_after: datetime
    ) -> list[FoundVideo]: ...


@dataclass(frozen=True)
class VideoAnalysis:
    """FR-23(d): her alan 1–300 karakter (denetim `rules.trends.analysis_is_valid`)."""

    topic: str
    hook: str
    style: str  # anlatım biçimi
    visual: str  # görsel üslup
    why: str  # neden ilgi gördüğü

    def as_dict(self) -> dict[str, str]:
        return {
            "topic": self.topic,
            "hook": self.hook,
            "style": self.style,
            "visual": self.visual,
            "why": self.why,
        }


class VideoAnalyzer(Protocol):
    def analyze_video(self, *, video_url: str, brand: BrandContext) -> VideoAnalysis: ...


@dataclass(frozen=True)
class SourceBrief:
    """Fikir uyarlamaya giden kaynak video özeti (FR-23e)."""

    video_id: str  # platform kimliği; fikir `source_ids` ile buna bağlanır
    title: str
    analysis: VideoAnalysis


@dataclass(frozen=True)
class IdeaProposal:
    title: str
    hook: str
    outline: tuple[str, ...]
    source_ids: tuple[str, ...]


class TrendWriter(Protocol):
    def research_queries(self, *, brand: BrandContext) -> list[str]: ...

    def adapt_ideas(
        self,
        *,
        brand: BrandContext,
        sources: list[SourceBrief],
        count: int,
        rejected: tuple[str, ...] = (),
    ) -> list[IdeaProposal]: ...


class VideoComposer(Protocol):
    def compose(self, request: ComposeRequest) -> ComposedVideo: ...
