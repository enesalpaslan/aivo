"""Mock adaptörler (v1.0, K-02). `MOCK_BUILDERS`: AdapterKind → fabrikadan uygulama kurucu."""

from typing import TYPE_CHECKING, Any

from app.adapters.base import AdapterKind
from app.adapters.ffmpeg.composer import FfmpegVideoComposer
from app.adapters.mock.speech import MockSpeechSynthesizer
from app.adapters.mock.text import MockCaptionGenerator, MockScriptGenerator, MockTopicSuggester
from app.adapters.mock.trends import MockTrendWriter, MockVideoAnalyzer, MockVideoSearch
from app.adapters.mock.visual import MockVisualProvider, find_font
from app.adapters.sandbox.publisher import SandboxPlatformPublisher
from app.config import load_platform_profiles

if TYPE_CHECKING:
    from app.adapters.factory import AdapterFactory, Builder


def _script(f: "AdapterFactory") -> Any:
    return MockScriptGenerator(f.faults)


def _caption(f: "AdapterFactory") -> Any:
    return MockCaptionGenerator(f.faults, load_platform_profiles(f.settings.platform_profiles_path))


def _topic(f: "AdapterFactory") -> Any:
    return MockTopicSuggester(f.faults)


def _speech(f: "AdapterFactory") -> Any:
    return MockSpeechSynthesizer(f.faults)


def _visual(f: "AdapterFactory") -> Any:
    return MockVisualProvider(f.faults, find_font(f.settings.font_path))


def _composer(f: "AdapterFactory") -> Any:
    # v1.0'da birleştirme mock değil, gerçek FFmpeg'dir (K-02).
    return FfmpegVideoComposer(find_font(f.settings.font_path))


def _publisher(f: "AdapterFactory") -> Any:
    return SandboxPlatformPublisher(f.faults, f.clock)


def _video_search(f: "AdapterFactory") -> Any:
    return MockVideoSearch(f.faults)


def _video_analyzer(f: "AdapterFactory") -> Any:
    return MockVideoAnalyzer(f.faults)


def _trend_writer(f: "AdapterFactory") -> Any:
    return MockTrendWriter(f.faults)


MOCK_BUILDERS: dict[AdapterKind, "Builder"] = {
    AdapterKind.SCRIPT: _script,
    AdapterKind.CAPTION: _caption,
    AdapterKind.TOPIC: _topic,
    AdapterKind.SPEECH: _speech,
    AdapterKind.VISUAL: _visual,
    AdapterKind.COMPOSER: _composer,
    AdapterKind.PUBLISHER: _publisher,
    AdapterKind.VIDEO_SEARCH: _video_search,
    AdapterKind.VIDEO_ANALYZER: _video_analyzer,
    AdapterKind.TREND_WRITER: _trend_writer,
}
