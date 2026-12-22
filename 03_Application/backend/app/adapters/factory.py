"""Adaptör fabrikası (C-01, ARCHITECTURE §5).

Uygulama `ADAPTER_MODE`'a göre seçilir: `mock` (varsayılan, K-02) veya `real`
(isteğe bağlı demo modu: Gemini + Pixabay, K-75/K-76). Metin metotları `user` parametresini
kabul eder; Faz 18'de kullanıcının kendi LLM anahtarı için (K-03). Bugün kullanılmaz.

Uygulamalar `Builder` kayıtlarıyla bağlanır: her mod için `AdapterKind → builder`
sözlüğü. Mock: `app/adapters/mock` → `MOCK_BUILDERS`; gerçek: `app/adapters/real` →
`REAL_BUILDERS`.
"""

import time
from collections.abc import Callable, Mapping
from typing import Any, cast

from fastapi import Request

from app.adapters.base import (
    AdapterKind,
    CaptionGenerator,
    PlatformPublisher,
    ScriptGenerator,
    SpeechSynthesizer,
    TopicSuggester,
    TrendWriter,
    VideoAnalyzer,
    VideoClipProvider,
    VideoComposer,
    VideoSearch,
    VisualProvider,
)
from app.adapters.faults import FaultInjector
from app.adapters.real.http import HttpClient
from app.clock import Clock, SystemClock
from app.config import AdapterMode, Settings
from app.models.user import User

Builder = Callable[["AdapterFactory"], Any]


class AdapterNotAvailable(RuntimeError):
    """Seçilen mod için bu adaptörün uygulaması kayıtlı değil (yapılandırma/geliştirme hatası)."""


def _builders_for(mode: AdapterMode) -> Mapping[AdapterKind, Builder]:
    from app.adapters.mock import MOCK_BUILDERS
    from app.adapters.real import REAL_BUILDERS

    return {AdapterMode.MOCK: MOCK_BUILDERS, AdapterMode.REAL: REAL_BUILDERS}[mode]


class AdapterFactory:
    def __init__(
        self,
        *,
        settings: Settings,
        faults: FaultInjector,
        clock: Clock | None = None,
        builders: Mapping[AdapterKind, Builder] | None = None,
        http_client: HttpClient | None = None,
    ) -> None:
        self.settings = settings
        self.http_client = http_client  # gerçek mod; testlerde sahte istemci
        self.faults = faults
        self.clock: Clock = clock or SystemClock()
        self._builders = builders if builders is not None else _builders_for(settings.adapter_mode)
        self._cache: dict[AdapterKind, Any] = {}

    @classmethod
    def from_settings(cls, settings: Settings, clock: Clock | None = None) -> "AdapterFactory":
        faults = FaultInjector.from_settings(settings, time.sleep)
        return cls(settings=settings, faults=faults, clock=clock)

    def _get(self, kind: AdapterKind) -> Any:
        if kind not in self._cache:
            builder = self._builders.get(kind)
            if builder is None:
                raise AdapterNotAvailable(
                    f"'{self.settings.adapter_mode}' modunda {kind} adaptörü yok"
                )
            self._cache[kind] = builder(self)
        return self._cache[kind]

    # `user`: v1.1'de kullanıcı bazlı seçim için (K-03); v1.0'da kullanılmaz.
    def script_generator(self, user: User | None = None) -> ScriptGenerator:
        return cast(ScriptGenerator, self._get(AdapterKind.SCRIPT))

    def caption_generator(self, user: User | None = None) -> CaptionGenerator:
        return cast(CaptionGenerator, self._get(AdapterKind.CAPTION))

    def topic_suggester(self, user: User | None = None) -> TopicSuggester:
        return cast(TopicSuggester, self._get(AdapterKind.TOPIC))

    def speech_synthesizer(self) -> SpeechSynthesizer:
        return cast(SpeechSynthesizer, self._get(AdapterKind.SPEECH))

    def visual_provider(self) -> VisualProvider:
        return cast(VisualProvider, self._get(AdapterKind.VISUAL))

    def platform_publisher(self) -> PlatformPublisher:
        return cast(PlatformPublisher, self._get(AdapterKind.PUBLISHER))

    def video_composer(self) -> VideoComposer:
        return cast(VideoComposer, self._get(AdapterKind.COMPOSER))

    def video_clip_provider(self) -> VideoClipProvider:
        """Yalnızca gerçek modda kayıtlı; DENEME'de `AdapterNotAvailable` (K-100)."""
        return cast(VideoClipProvider, self._get(AdapterKind.CLIP))

    def video_search(self) -> VideoSearch:
        """GERÇEK modda `YOUTUBE_API_KEY` yoksa `AdapterNotAvailable` (trend kapalı, K-114)."""
        return cast(VideoSearch, self._get(AdapterKind.VIDEO_SEARCH))

    def video_analyzer(self) -> VideoAnalyzer:
        return cast(VideoAnalyzer, self._get(AdapterKind.VIDEO_ANALYZER))

    def trend_writer(self) -> TrendWriter:
        return cast(TrendWriter, self._get(AdapterKind.TREND_WRITER))


def get_adapters(request: Request) -> AdapterFactory:
    """FastAPI bağımlılığı: uygulamanın adaptör fabrikası."""
    factory: AdapterFactory = request.app.state.adapters
    return factory
