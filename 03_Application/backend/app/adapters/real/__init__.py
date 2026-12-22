"""Gerçek adaptörler (K-75, K-76, CR-02; v2.0 K-96, K-97): Gemini (metin, ses, görsel,
açılış klibi); `GEMINI_IMAGE_MODEL` boşsa görseller Pixabay'den.

`REAL_BUILDERS`: AdapterKind → fabrikadan uygulama kurucu. Video birleştirme (FFmpeg)
mock moduyla ortaktır. Yayın (FR-22, K-107): uygulama kimliği .env'de olan platformlar gerçek
OAuth ile bağlanır; kimliği olmayan platform GERÇEK modda bağlanamaz.
"""

from collections.abc import Callable
from pathlib import Path
from typing import TYPE_CHECKING, Any

from app.adapters.base import AdapterKind
from app.adapters.mock import MOCK_BUILDERS
from app.adapters.real.gemini import (
    GeminiCaptionGenerator,
    GeminiClient,
    GeminiScriptGenerator,
    GeminiSpeechSynthesizer,
    GeminiTopicSuggester,
    GeminiTrendWriter,
    GeminiVideoAnalyzer,
)
from app.adapters.real.google_clip import GoogleClipProvider
from app.adapters.real.google_image import GoogleImageProvider
from app.adapters.real.http import HttpClient, UrllibHttpClient
from app.adapters.real.instagram import InstagramUploader
from app.adapters.real.oauth import (
    InstagramOAuth,
    OAuthCredentials,
    OAuthProvider,
    RealPlatformPublisher,
    TikTokOAuth,
    Uploader,
    YouTubeOAuth,
)
from app.adapters.real.pixabay import PixabayVisualProvider, gemini_query_builder
from app.adapters.real.tiktok import TikTokUploader
from app.adapters.real.youtube import YouTubeUploader
from app.adapters.real.youtube_search import YouTubeVideoSearch
from app.config import load_platform_profiles
from app.enums import Platform
from app.media_links import MediaLinkSigner

if TYPE_CHECKING:
    from app.adapters.factory import AdapterFactory, Builder


def _secret(value: Any) -> str:
    # `real` modda anahtarlar yapılandırmada zorunludur (Settings._real_mode_needs_keys).
    return str(value.get_secret_value()) if value is not None else ""


def http_client(f: "AdapterFactory") -> HttpClient:
    """Testler fabrikaya `http_client` verebilir; yoksa gerçek HTTPS istemcisi."""
    return f.http_client or UrllibHttpClient()


def gemini_client(f: "AdapterFactory") -> GeminiClient:
    s = f.settings
    return GeminiClient(
        http_client(f),
        _secret(s.gemini_api_key),
        text_model=s.gemini_text_model,
        tts_model=s.gemini_tts_model,
        text_fallback_model=s.gemini_text_fallback_model,
        tts_fallback_model=s.gemini_tts_fallback_model,
    )


def _script(f: "AdapterFactory") -> Any:
    return GeminiScriptGenerator(gemini_client(f))


def _caption(f: "AdapterFactory") -> Any:
    profiles = load_platform_profiles(f.settings.platform_profiles_path)
    return GeminiCaptionGenerator(gemini_client(f), profiles)


def _topic(f: "AdapterFactory") -> Any:
    return GeminiTopicSuggester(gemini_client(f))


def _speech(f: "AdapterFactory") -> Any:
    return GeminiSpeechSynthesizer(gemini_client(f))


def _visual(f: "AdapterFactory") -> Any:
    s = f.settings
    if s.gemini_image_model:  # K-97: Pixabay yalnızca ayarla seçilir, çalışma anında yedek değil
        return GoogleImageProvider(
            http_client(f), api_key=_secret(s.gemini_api_key), model=s.gemini_image_model
        )
    return PixabayVisualProvider(
        http_client(f), _secret(s.pixabay_api_key), gemini_query_builder(gemini_client(f))
    )


def _clip(f: "AdapterFactory") -> Any:
    s = f.settings
    return GoogleClipProvider(
        http_client(f), api_key=_secret(s.gemini_api_key), model=s.gemini_video_model
    )


def _video_url(f: "AdapterFactory") -> "Callable[[Path], str]":
    """Instagram'ın çekeceği imzalı, süreli video adresi (K-109)."""
    s = f.settings
    signer = MediaLinkSigner.from_settings(s, f.clock)
    base = (s.public_base_url or "").rstrip("/")

    def url(video_path: Path) -> str:
        relative = video_path.resolve().relative_to(s.media_dir.resolve()).as_posix()
        return f"{base}/api/public/media/{signer.sign(relative)}"

    return url


def _publisher(f: "AdapterFactory") -> Any:
    s, http = f.settings, http_client(f)
    profiles = load_platform_profiles(s.platform_profiles_path)
    providers: dict[Platform, OAuthProvider] = {}
    uploaders: dict[Platform, Uploader] = {}
    if s.youtube_client_id and s.youtube_client_secret:
        creds = OAuthCredentials(s.youtube_client_id, _secret(s.youtube_client_secret))
        providers[Platform.YOUTUBE_SHORTS] = YouTubeOAuth(http, creds, f.clock)
        uploaders[Platform.YOUTUBE_SHORTS] = YouTubeUploader(
            http, caption_max_length=profiles[Platform.YOUTUBE_SHORTS].caption_max_length
        )
    if s.instagram_app_id and s.instagram_app_secret and s.instagram_config_id:
        creds = OAuthCredentials(s.instagram_app_id, _secret(s.instagram_app_secret))
        providers[Platform.INSTAGRAM_REELS] = InstagramOAuth(
            http, creds, f.clock, config_id=s.instagram_config_id
        )
        uploaders[Platform.INSTAGRAM_REELS] = InstagramUploader(http, video_url=_video_url(f))
    if s.tiktok_client_key and s.tiktok_client_secret:
        creds = OAuthCredentials(s.tiktok_client_key, _secret(s.tiktok_client_secret))
        providers[Platform.TIKTOK] = TikTokOAuth(http, creds, f.clock, audited=s.tiktok_audited)
        uploaders[Platform.TIKTOK] = TikTokUploader(http, audited=s.tiktok_audited)
    return RealPlatformPublisher(providers, uploaders)


def _video_search(f: "AdapterFactory") -> Any:
    # K-114: YouTube Data API anahtarı yoksa trend özelliği GERÇEK modda kapalıdır
    if not _secret(f.settings.youtube_api_key).strip():
        from app.adapters.factory import AdapterNotAvailable

        raise AdapterNotAvailable("YOUTUBE_API_KEY tanımlı değil")
    return YouTubeVideoSearch(http_client(f), _secret(f.settings.youtube_api_key))


REAL_BUILDERS: dict[AdapterKind, "Builder"] = {
    AdapterKind.SCRIPT: _script,
    AdapterKind.CAPTION: _caption,
    AdapterKind.TOPIC: _topic,
    AdapterKind.SPEECH: _speech,
    AdapterKind.VISUAL: _visual,
    AdapterKind.CLIP: _clip,
    AdapterKind.COMPOSER: MOCK_BUILDERS[AdapterKind.COMPOSER],
    AdapterKind.PUBLISHER: _publisher,
    AdapterKind.VIDEO_SEARCH: _video_search,
    AdapterKind.VIDEO_ANALYZER: lambda f: GeminiVideoAnalyzer(gemini_client(f)),
    AdapterKind.TREND_WRITER: lambda f: GeminiTrendWriter(gemini_client(f)),
}
