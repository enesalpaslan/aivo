"""Gerçek adaptörler (isteğe bağlı demo modu, K-75, K-76, CR-02): Gemini + Pixabay.

`REAL_BUILDERS`: AdapterKind → fabrikadan uygulama kurucu. Video birleştirme (FFmpeg)
ve yayın (sandbox) mock moduyla ortaktır.
"""

from typing import TYPE_CHECKING, Any

from app.adapters.base import AdapterKind
from app.adapters.mock import MOCK_BUILDERS
from app.adapters.real.gemini import (
    GeminiCaptionGenerator,
    GeminiClient,
    GeminiScriptGenerator,
    GeminiSpeechSynthesizer,
    GeminiTopicSuggester,
)
from app.adapters.real.http import HttpClient, UrllibHttpClient
from app.adapters.real.pixabay import PixabayVisualProvider, gemini_query_builder
from app.config import load_platform_profiles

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
    return PixabayVisualProvider(
        http_client(f), _secret(f.settings.pixabay_api_key), gemini_query_builder(gemini_client(f))
    )


REAL_BUILDERS: dict[AdapterKind, "Builder"] = {
    AdapterKind.SCRIPT: _script,
    AdapterKind.CAPTION: _caption,
    AdapterKind.TOPIC: _topic,
    AdapterKind.SPEECH: _speech,
    AdapterKind.VISUAL: _visual,
    AdapterKind.COMPOSER: MOCK_BUILDERS[AdapterKind.COMPOSER],
    AdapterKind.PUBLISHER: MOCK_BUILDERS[AdapterKind.PUBLISHER],
}
