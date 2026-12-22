"""T4.1 — Adaptör arayüzleri, fabrika ve hata enjeksiyonu (C-01, NFR-05d)."""

from collections.abc import Callable
from pathlib import Path
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from app.adapters.base import (
    AdapterError,
    AdapterInvalidOutput,
    AdapterKind,
    AdapterTimeout,
    AdapterUnavailable,
    PublishError,
)
from app.adapters.factory import AdapterFactory, AdapterNotAvailable, Builder, get_adapters
from app.adapters.faults import FaultInjector
from app.adapters.mock import MOCK_BUILDERS
from app.config import PublishFault, Settings, TextFault
from tests.conftest import make_settings


class Dummy:
    def __init__(self, factory: AdapterFactory) -> None:
        self.factory = factory


ALL_KINDS: dict[AdapterKind, Builder] = dict.fromkeys(AdapterKind, Dummy)
GETTERS: dict[AdapterKind, Callable[[AdapterFactory], object]] = {
    AdapterKind.SCRIPT: AdapterFactory.script_generator,
    AdapterKind.CAPTION: AdapterFactory.caption_generator,
    AdapterKind.TOPIC: AdapterFactory.topic_suggester,
    AdapterKind.SPEECH: AdapterFactory.speech_synthesizer,
    AdapterKind.VISUAL: AdapterFactory.visual_provider,
    AdapterKind.PUBLISHER: AdapterFactory.platform_publisher,
    AdapterKind.COMPOSER: AdapterFactory.video_composer,
    AdapterKind.CLIP: AdapterFactory.video_clip_provider,
    AdapterKind.VIDEO_SEARCH: AdapterFactory.video_search,
    AdapterKind.VIDEO_ANALYZER: AdapterFactory.video_analyzer,
    AdapterKind.TREND_WRITER: AdapterFactory.trend_writer,
}


# --- fabrika ---


@pytest.mark.req("C-01")
@pytest.mark.parametrize("kind", list(AdapterKind))
def test_factory_builds_each_kind_once(settings: Settings, kind: AdapterKind) -> None:
    factory = AdapterFactory(settings=settings, faults=FaultInjector(), builders=ALL_KINDS)
    first = GETTERS[kind](factory)
    assert isinstance(first, Dummy)
    assert first.factory is factory
    assert GETTERS[kind](factory) is first


@pytest.mark.req("C-01")
def test_missing_builder_is_reported(settings: Settings) -> None:
    factory = AdapterFactory(settings=settings, faults=FaultInjector(), builders={})
    with pytest.raises(AdapterNotAvailable, match="mock"):
        factory.script_generator()


@pytest.mark.req("C-01")
def test_mock_mode_uses_mock_registry(settings: Settings, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setitem(MOCK_BUILDERS, AdapterKind.TOPIC, Dummy)
    factory = AdapterFactory.from_settings(settings)
    assert isinstance(factory.topic_suggester(), Dummy)


@pytest.mark.req("C-01")
def test_user_parameter_is_accepted_for_text_adapters(settings: Settings) -> None:
    """v1.1 (K-03) kullanıcı bazlı seçime hazırlık: metin adaptörleri `user` alır."""
    factory = AdapterFactory(settings=settings, faults=FaultInjector(), builders=ALL_KINDS)
    assert factory.script_generator(user=None) is factory.script_generator()


@pytest.mark.req("C-01")
def test_app_exposes_factory(client: TestClient) -> None:
    request = SimpleNamespace(app=client.app)
    assert get_adapters(request) is client.app.state.adapters  # type: ignore[arg-type,attr-defined]
    assert isinstance(get_adapters(request), AdapterFactory)  # type: ignore[arg-type]


# --- metin/ses/görsel hata enjeksiyonu ---


@pytest.mark.req("C-01", "NFR-05")
@pytest.mark.parametrize(
    ("fault", "error"),
    [(TextFault.TIMEOUT, AdapterTimeout), (TextFault.SERVER_ERROR, AdapterUnavailable)],
)
def test_text_fault_raises(fault: TextFault, error: type[AdapterError]) -> None:
    faults = FaultInjector()
    faults.set_text(AdapterKind.SCRIPT, fault)
    with pytest.raises(error):
        faults.text_fault(AdapterKind.SCRIPT)
    assert faults.text_fault(AdapterKind.CAPTION) is TextFault.NONE  # yalnızca o adaptör


@pytest.mark.req("C-01", "NFR-05")
@pytest.mark.parametrize("fault", [TextFault.NONE, TextFault.INVALID_OUTPUT, TextFault.BANNED_WORD])
def test_output_faults_are_returned_to_mock(fault: TextFault) -> None:
    faults = FaultInjector()
    faults.set_text(AdapterKind.VISUAL, fault)
    assert faults.text_fault(AdapterKind.VISUAL) is fault


@pytest.mark.req("C-01")
@pytest.mark.parametrize("kind", [AdapterKind.PUBLISHER, AdapterKind.COMPOSER])
def test_text_fault_only_for_text_kinds(kind: AdapterKind) -> None:
    with pytest.raises(ValueError, match="değil"):
        FaultInjector().set_text(kind, TextFault.TIMEOUT)


@pytest.mark.req("C-01")
def test_from_settings_maps_each_fault(tmp_path: Path) -> None:
    settings = make_settings(
        tmp_path,
        fault_llm=TextFault.TIMEOUT,
        fault_tts=TextFault.SERVER_ERROR,
        fault_visual=TextFault.INVALID_OUTPUT,
        fault_publish=PublishFault.PERMANENT,
        fault_latency_ms=250,
    )
    slept: list[float] = []
    faults = FaultInjector.from_settings(settings, slept.append)
    for kind in (AdapterKind.SCRIPT, AdapterKind.CAPTION, AdapterKind.TOPIC):
        with pytest.raises(AdapterTimeout):
            faults.text_fault(kind)
    with pytest.raises(AdapterUnavailable):
        faults.text_fault(AdapterKind.SPEECH)
    assert faults.text_fault(AdapterKind.VISUAL) is TextFault.INVALID_OUTPUT
    with pytest.raises(PublishError):
        faults.check_publish()
    assert slept == [0.25] * 6


@pytest.mark.req("C-01")
def test_no_latency_means_no_sleep() -> None:
    slept: list[float] = []
    FaultInjector(sleep=slept.append).text_fault(AdapterKind.SCRIPT)
    assert slept == []


@pytest.mark.req("C-01")
def test_default_sleep_is_noop() -> None:
    FaultInjector(latency_ms=5).text_fault(AdapterKind.SCRIPT)


# --- platform yükleme hata enjeksiyonu (BR-09 sınıflandırması) ---


@pytest.mark.req("C-01", "BR-09")
@pytest.mark.parametrize(
    ("fault", "code", "transient"),
    [
        (PublishFault.TIMEOUT, "PLATFORM_TIMEOUT", True),
        (PublishFault.SERVER_ERROR, "PLATFORM_5XX", True),
        (PublishFault.RATE_LIMIT, "PLATFORM_429", True),
        (PublishFault.PERMANENT, "PLATFORM_4XX", False),
    ],
)
def test_publish_fault_classification(fault: PublishFault, code: str, transient: bool) -> None:
    faults = FaultInjector()
    faults.set_publish(fault)
    with pytest.raises(PublishError) as exc:
        faults.check_publish()
    assert (exc.value.error_code, exc.value.transient) == (code, transient)


@pytest.mark.req("C-01", "BR-09")
def test_publish_queue_then_default() -> None:
    faults = FaultInjector()
    faults.queue_publish([PublishFault.SERVER_ERROR, PublishFault.NONE, PublishFault.PERMANENT])
    results = []
    for _ in range(4):
        try:
            faults.check_publish()
            results.append("ok")
        except PublishError as exc:
            results.append(exc.error_code)
    assert results == ["PLATFORM_5XX", "ok", "PLATFORM_4XX", "ok"]


@pytest.mark.req("C-01")
def test_reset_clears_everything() -> None:
    faults = FaultInjector(latency_ms=10)
    faults.set_text(AdapterKind.SCRIPT, TextFault.TIMEOUT)
    faults.set_publish(PublishFault.PERMANENT)
    faults.queue_publish([PublishFault.RATE_LIMIT])
    faults.reset()
    assert faults.text_fault(AdapterKind.SCRIPT) is TextFault.NONE
    faults.check_publish()
    assert faults.latency_ms == 0


@pytest.mark.req("C-01")
def test_error_hierarchy() -> None:
    for error in (AdapterTimeout, AdapterUnavailable, AdapterInvalidOutput, PublishError):
        assert issubclass(error, AdapterError)
