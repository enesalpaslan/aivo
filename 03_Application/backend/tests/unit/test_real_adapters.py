"""T19.2–T19.4 — İsteğe bağlı gerçek demo modu: Gemini + Pixabay adaptörleri (K-75, K-76, CR-02).

Testler ağa çıkmaz: `FakeHttp` istekleri kaydeder ve önceden verilen yanıtları döndürür.
Doğrulanan: istek biçimi (adres, model, başlık, gövde), yanıt ayrıştırma, SRS sınırlarına
uydurma (FR-06b, BR-07, BR-01), hata eşleme (servis hatası → AdapterUnavailable, bozuk
yanıt → AdapterInvalidOutput), mod seçimi ve eksik anahtar denetimi.
"""

import base64
import http.client
import io
import json
import shutil
import urllib.error
import wave
from collections.abc import Callable, Mapping
from dataclasses import replace
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlsplit

import pytest
from PIL import Image

from app.adapters.base import (
    AdapterInvalidOutput,
    AdapterKind,
    AdapterTimeout,
    AdapterUnavailable,
    BrandContext,
    Script,
    ScriptScene,
)
from app.adapters.factory import AdapterFactory, AdapterNotAvailable
from app.adapters.faults import FaultInjector
from app.adapters.ffmpeg.composer import FfmpegVideoComposer
from app.adapters.mock.visual import find_font
from app.adapters.real.gemini import (
    NARRATION_MAX,
    RETRY_DELAY_S,
    SCENE_PAUSE_S,
    GeminiCaptionGenerator,
    GeminiClient,
    GeminiScriptGenerator,
    GeminiSpeechSynthesizer,
    GeminiTopicSuggester,
    clip,
    scene_count,
)
from app.adapters.real.google_clip import GoogleClipProvider
from app.adapters.real.google_image import GoogleImageProvider
from app.adapters.real.http import (
    DEFAULT_USER_AGENT,
    HttpResponse,
    UrllibHttpClient,
    ensure_https,
)
from app.adapters.real.pixabay import PixabayVisualProvider, gemini_query_builder
from app.config import (
    DEFAULT_PLATFORM_PROFILES,
    AdapterMode,
    ConfigError,
    Settings,
    load_platform_profiles,
    load_settings,
)
from app.enums import Language, Platform, Sector, Tone, VisualStyle, Voice
from app.rules.caption import caption_errors
from app.rules.script import normalize_script, script_errors
from app.services.render import RenderAdapters, RenderPlan, produce_video
from tests.conftest import TEST_ENCRYPTION_KEY, TEST_SECRET_KEY, make_settings

GEMINI_KEY = "gem-test-key-123"
PIXABAY_KEY = "pix-test-key-456"
BRAND = BrandContext(
    business_name="Palermo Kafe",
    sector=Sector.FOOD_BEVERAGE,
    audience="Genç profesyoneller",
    tone=Tone.FRIENDLY,
    cta="Bugün uğrayın!",
    banned_words=("ucuz",),
)
PROFILES = load_platform_profiles(DEFAULT_PLATFORM_PROFILES)

Responder = Callable[[str, str, Mapping[str, str], bytes | None], HttpResponse]


class FakeHttp:
    """Sırayla verilen yanıtları döndürür (yanıt bir fonksiyonsa isteğe göre üretir)."""

    def __init__(self, *responses: HttpResponse | Responder) -> None:
        self.responses = list(responses)
        self.calls: list[dict[str, Any]] = []

    def request(
        self,
        method: str,
        url: str,
        *,
        headers: Mapping[str, str],
        body: bytes | None = None,
        timeout_s: float,
    ) -> HttpResponse:
        ensure_https(url)
        self.calls.append(
            {
                "method": method,
                "url": url,
                "headers": dict(headers),
                "body": body,
                "timeout": timeout_s,
            }
        )
        if not self.responses:
            raise AssertionError(f"beklenmeyen istek: {method} {url}")
        nxt = self.responses.pop(0)
        return nxt(method, url, headers, body) if callable(nxt) else nxt

    def payload(self, i: int = 0) -> Any:
        body = self.calls[i]["body"]
        assert body is not None
        return json.loads(body)


def gemini_text(data: object) -> HttpResponse:
    text = data if isinstance(data, str) else json.dumps(data, ensure_ascii=False)
    body = {"candidates": [{"content": {"parts": [{"text": text}]}}]}
    return HttpResponse(200, json.dumps(body).encode())


def gemini_audio(pcm: bytes, mime: str = "audio/L16;codec=pcm;rate=24000") -> HttpResponse:
    part = {"inlineData": {"mimeType": mime, "data": base64.b64encode(pcm).decode()}}
    return HttpResponse(200, json.dumps({"candidates": [{"content": {"parts": [part]}}]}).encode())


def pixabay_search(*ids: int) -> HttpResponse:
    hits = [{"id": i, "largeImageURL": f"https://pixabay.com/get/g{i}_1280.jpg"} for i in ids]
    return HttpResponse(200, json.dumps({"total": len(hits), "hits": hits}).encode())


def jpeg(size: tuple[int, int] = (800, 1200)) -> HttpResponse:
    buf = io.BytesIO()
    Image.new("RGB", size, "#8B5A2B").save(buf, "JPEG")
    return HttpResponse(200, buf.getvalue())


def _no_sleep(_seconds: float) -> None:
    return None


def client(http: FakeHttp, **kwargs: Any) -> GeminiClient:
    """Testlerde yeniden deneme beklemesi yapılmaz; yedek model yalnızca verilirse."""
    return GeminiClient(
        http, GEMINI_KEY, text_model="text-m", tts_model="tts-m", sleep=_no_sleep, **kwargs
    )


def scenes_json(
    n: int, narration: str = "Palermo Kafe'de güne güzel bir kahveyle başlayın."
) -> dict[str, Any]:
    return {
        "title": "Palermo Kafe — İmza Kahveler",
        "scenes": [
            {"narration": narration, "visual_description": f"latte fincanı, ahşap masa {i}"}
            for i in range(n)
        ],
    }


# --- Yapılandırma ve mod seçimi -----------------------------------------------------


def _load(**overrides: object) -> Settings:
    return load_settings(
        _env_file=None,
        secret_key=TEST_SECRET_KEY,
        encryption_key=TEST_ENCRYPTION_KEY,
        **overrides,
    )


@pytest.mark.req("C-01", "C-02")
def test_real_mode_is_opt_in_and_default_stays_mock() -> None:
    settings = _load()
    assert settings.adapter_mode is AdapterMode.MOCK
    assert settings.gemini_api_key is None and settings.pixabay_api_key is None


@pytest.mark.req("C-02")
@pytest.mark.parametrize(
    ("keys", "missing"),
    [
        ({}, ["GEMINI_API_KEY"]),
        # K-97: Pixabay anahtarı yalnızca görsel modeli boşsa (görseller Pixabay'den) gerekir
        ({"gemini_image_model": ""}, ["GEMINI_API_KEY", "PIXABAY_API_KEY"]),
        ({"gemini_api_key": GEMINI_KEY, "gemini_image_model": ""}, ["PIXABAY_API_KEY"]),
        ({"gemini_api_key": "", "pixabay_api_key": PIXABAY_KEY}, ["GEMINI_API_KEY"]),
        ({"gemini_api_key": "  ", "pixabay_api_key": PIXABAY_KEY}, ["GEMINI_API_KEY"]),
    ],
)
def test_real_mode_without_keys_does_not_start(keys: dict[str, str], missing: list[str]) -> None:
    with pytest.raises(ConfigError) as err:
        _load(adapter_mode="real", **keys)
    message = str(err.value)
    assert all(name in message for name in missing)
    assert "ADAPTER_MODE=real" in message


@pytest.mark.req("C-02")
def test_keys_are_secret_in_settings_repr() -> None:
    settings = _load(adapter_mode="real", gemini_api_key=GEMINI_KEY, pixabay_api_key=PIXABAY_KEY)
    assert GEMINI_KEY not in repr(settings) and PIXABAY_KEY not in repr(settings)


@pytest.mark.req("C-01")
def test_factory_selects_real_adapters_and_shares_composer(
    tmp_path: Path,
) -> None:
    settings = make_settings(
        tmp_path, adapter_mode="real", gemini_api_key=GEMINI_KEY, pixabay_api_key=PIXABAY_KEY
    )
    factory = AdapterFactory(settings=settings, faults=FaultInjector(), http_client=FakeHttp())
    assert isinstance(factory.script_generator(), GeminiScriptGenerator)
    assert isinstance(factory.caption_generator(), GeminiCaptionGenerator)
    assert isinstance(factory.topic_suggester(), GeminiTopicSuggester)
    assert isinstance(factory.speech_synthesizer(), GeminiSpeechSynthesizer)
    assert isinstance(factory.visual_provider(), GoogleImageProvider)  # K-97
    assert isinstance(factory.video_clip_provider(), GoogleClipProvider)
    assert type(factory.video_analyzer()).__name__ == "GeminiVideoAnalyzer"  # FR-23d
    assert isinstance(factory.video_composer(), FfmpegVideoComposer)
    # FR-22a (K-107): GERÇEK modda yayın gerçek OAuth ile; kimliği girilmeyen platform bağlanamaz
    publisher = factory.platform_publisher()
    assert type(publisher).__name__ == "RealPlatformPublisher"
    assert publisher.configured == set()  # type: ignore[attr-defined]
    configured = AdapterFactory(
        settings=make_settings(
            tmp_path,
            adapter_mode="real",
            gemini_api_key=GEMINI_KEY,
            youtube_client_id="yt-id",
            youtube_client_secret="yt-secret",
            tiktok_client_key="tt-key",
            tiktok_client_secret="tt-secret",
            public_base_url="https://ornek.ngrok-free.app",
        ),
        faults=FaultInjector(),
        http_client=FakeHttp(),
    ).platform_publisher()
    assert configured.configured == {Platform.YOUTUBE_SHORTS, Platform.TIKTOK}
    assert set(configured._uploaders) == configured.configured  # type: ignore[attr-defined]


@pytest.mark.req("C-01")
def test_pixabay_only_when_image_model_is_empty(tmp_path: Path) -> None:
    settings = make_settings(
        tmp_path,
        adapter_mode="real",
        gemini_api_key=GEMINI_KEY,
        pixabay_api_key=PIXABAY_KEY,
        gemini_image_model="",
    )
    factory = AdapterFactory(settings=settings, faults=FaultInjector(), http_client=FakeHttp())
    assert isinstance(factory.visual_provider(), PixabayVisualProvider)


@pytest.mark.req("C-01")
def test_trial_mode_has_no_clip_provider(tmp_path: Path) -> None:
    factory = AdapterFactory(settings=make_settings(tmp_path), faults=FaultInjector())
    with pytest.raises(AdapterNotAvailable):
        factory.video_clip_provider()


@pytest.mark.req("C-01")
def test_factory_uses_https_client_when_none_given(tmp_path: Path) -> None:
    settings = make_settings(
        tmp_path, adapter_mode="real", gemini_api_key=GEMINI_KEY, pixabay_api_key=PIXABAY_KEY
    )
    factory = AdapterFactory.from_settings(settings)
    script = factory._get(AdapterKind.SCRIPT)
    assert isinstance(script._client._http, UrllibHttpClient)


# --- HTTPS istemcisi ---------------------------------------------------------------


class _Resp:
    status = 200
    headers = {"Location": "https://x.test/oturum"}  # noqa: RUF012

    def __enter__(self) -> "_Resp":
        return self

    def __exit__(self, *_: object) -> None:
        return None

    def read(self) -> bytes:
        return b'{"ok": true}'


@pytest.mark.req("C-01", "C-02")
def test_https_client_rejects_plain_http() -> None:
    with pytest.raises(ValueError, match="https"):
        UrllibHttpClient().request("GET", "http://example.com", headers={}, timeout_s=1)


@pytest.mark.req("C-01")
def test_https_client_success(monkeypatch: pytest.MonkeyPatch) -> None:
    seen: dict[str, Any] = {}

    def fake_urlopen(req: Any, timeout: float) -> _Resp:
        seen.update(url=req.full_url, timeout=timeout, key=req.get_header("X-goog-api-key"))
        seen["ua"] = req.get_header("User-agent")
        return _Resp()

    monkeypatch.setattr("urllib.request.urlopen", fake_urlopen)
    resp = UrllibHttpClient().request(
        "POST", "https://x.test/a", headers={"x-goog-api-key": "k"}, body=b"{}", timeout_s=5
    )
    assert (resp.status, resp.json()) == (200, {"ok": True})
    assert resp.headers == {"location": "https://x.test/oturum"}  # başlık adları küçük harf
    assert seen == {
        "url": "https://x.test/a",
        "timeout": 5,
        "key": "k",
        "ua": DEFAULT_USER_AGENT,  # Python-urllib kimliği Pixabay'de 403 (K-76)
    }


@pytest.mark.req("NFR-05")
@pytest.mark.parametrize(
    ("raised", "expected"),
    [
        (TimeoutError(), AdapterTimeout),
        (urllib.error.URLError(TimeoutError()), AdapterTimeout),
        (urllib.error.URLError("dns"), AdapterUnavailable),
        # D-013: sunucu yanıt vermeden bağlantıyı kapattı (MT-24'te Gemini) → geçici hata
        (http.client.RemoteDisconnected("closed"), AdapterUnavailable),
        (ConnectionResetError(), AdapterUnavailable),
    ],
)
def test_https_client_maps_network_errors(
    monkeypatch: pytest.MonkeyPatch, raised: Exception, expected: type[Exception]
) -> None:
    def fake_urlopen(req: Any, timeout: float) -> _Resp:
        raise raised

    monkeypatch.setattr("urllib.request.urlopen", fake_urlopen)
    with pytest.raises(expected):
        UrllibHttpClient().request("GET", "https://x.test", headers={}, timeout_s=1)


@pytest.mark.req("NFR-05")
def test_https_client_returns_http_errors_as_responses(monkeypatch: pytest.MonkeyPatch) -> None:
    def fake_urlopen(req: Any, timeout: float) -> _Resp:
        raise urllib.error.HTTPError(req.full_url, 429, "Too Many", {}, io.BytesIO(b"slow"))  # type: ignore[arg-type]

    monkeypatch.setattr("urllib.request.urlopen", fake_urlopen)
    resp = UrllibHttpClient().request("GET", "https://x.test", headers={}, timeout_s=1)
    assert (resp.status, resp.body, resp.ok) == (429, b"slow", False)


@pytest.mark.req("NFR-05")
def test_non_json_response_is_invalid_output() -> None:
    with pytest.raises(AdapterInvalidOutput):
        HttpResponse(200, b"<html>").json()


# --- Gemini istemcisi ----------------------------------------------------------------


@pytest.mark.req("C-01")
def test_gemini_request_format() -> None:
    http = FakeHttp(gemini_text({"query": "coffee"}))
    assert client(http).generate_json("istem", {"type": "OBJECT"}) == {"query": "coffee"}
    call = http.calls[0]
    assert call["method"] == "POST"
    assert call["url"] == (
        "https://generativelanguage.googleapis.com/v1beta/models/text-m:generateContent"
    )
    assert call["headers"]["x-goog-api-key"] == GEMINI_KEY
    payload = http.payload()
    assert payload["contents"][0]["parts"][0]["text"] == "istem"
    assert payload["generationConfig"]["responseMimeType"] == "application/json"
    assert payload["generationConfig"]["responseSchema"] == {"type": "OBJECT"}
    assert GEMINI_KEY not in json.dumps(payload)  # anahtar gövdede/adreste değil
    assert GEMINI_KEY not in call["url"]


@pytest.mark.req("NFR-05")
@pytest.mark.parametrize(
    ("status", "calls"),
    [(400, 1), (401, 1), (403, 1), (404, 1), (429, 2), (500, 2), (502, 2), (503, 2), (504, 2)],
)
def test_gemini_http_errors_are_unavailable_without_leaking_key(status: int, calls: int) -> None:
    """Kalıcı hata tek denemede, geçici hata (429/5xx) iki denemede vazgeçer (yedek yokken)."""
    http = FakeHttp(*[HttpResponse(status, b'{"error": "x"}')] * calls)
    with pytest.raises(AdapterUnavailable) as err:
        client(http).generate_json("p", {})
    assert len(http.calls) == calls
    assert str(status) in str(err.value)
    assert GEMINI_KEY not in str(err.value)


@pytest.mark.req("NFR-05")
def test_gemini_transient_error_is_retried_after_short_wait() -> None:
    waits: list[float] = []
    http = FakeHttp(HttpResponse(503, b"{}"), gemini_text({"q": "ok"}))
    gem = GeminiClient(http, GEMINI_KEY, text_model="text-m", tts_model="tts-m", sleep=waits.append)
    assert gem.generate_json("p", {}) == {"q": "ok"}
    assert [c["url"].rsplit("/", 1)[1] for c in http.calls] == ["text-m:generateContent"] * 2
    assert waits == [RETRY_DELAY_S]


@pytest.mark.req("NFR-05")
def test_gemini_retries_when_connection_drops() -> None:
    """D-013: bağlantı yanıtsız kapanınca (AdapterUnavailable) 503 gibi yeniden denenir."""

    def dropped(*_: Any) -> HttpResponse:
        raise AdapterUnavailable("bağlantı yanıtsız kapandı")

    http = FakeHttp(dropped, gemini_text({"q": "ok"}))
    gem = client(http)
    assert gem.generate_json("p", {}) == {"q": "ok"}
    assert len(http.calls) == 2


@pytest.mark.req("NFR-05")
def test_gemini_falls_back_to_backup_model_after_two_transient_errors() -> None:
    http = FakeHttp(HttpResponse(503, b"{}"), HttpResponse(429, b"{}"), gemini_text({"q": "ok"}))
    gem = client(http, text_fallback_model="yedek-m")
    assert gem.generate_json("p", {}) == {"q": "ok"}
    models = [c["url"].rsplit("/", 1)[1].split(":")[0] for c in http.calls]
    assert models == ["text-m", "text-m", "yedek-m"]
    assert http.payload(0) == http.payload(2)  # aynı istek gövdesi


@pytest.mark.req("NFR-05")
def test_gemini_gives_up_after_backup_also_fails() -> None:
    http = FakeHttp(*[HttpResponse(503, b"{}")] * 3)
    with pytest.raises(AdapterUnavailable):
        client(http, text_fallback_model="yedek-m").generate_json("p", {})
    assert len(http.calls) == 3


@pytest.mark.req("NFR-05")
@pytest.mark.parametrize("fallback", [None, "", "text-m"])
def test_gemini_no_distinct_backup_means_two_attempts(fallback: str | None) -> None:
    http = FakeHttp(*[HttpResponse(500, b"{}")] * 2)
    with pytest.raises(AdapterUnavailable):
        client(http, text_fallback_model=fallback).generate_json("p", {})
    assert len(http.calls) == 2


@pytest.mark.req("FR-08", "NFR-05")
def test_tts_uses_its_own_backup_model(tmp_path: Path) -> None:
    http = FakeHttp(
        HttpResponse(503, b"{}"), HttpResponse(503, b"{}"), gemini_audio(b"\x01\x00" * 2400)
    )
    gem = client(http, text_fallback_model="yedek-m", tts_fallback_model="tts-yedek")
    GeminiSpeechSynthesizer(gem).synthesize(
        text="x", voice=Voice.TR_FEMALE, output_path=tmp_path / "s.wav"
    )
    assert http.calls[2]["url"].endswith("/tts-yedek:generateContent")


@pytest.mark.req("C-01")
def test_backup_models_default_and_can_be_disabled() -> None:
    settings = _load()
    assert settings.gemini_text_fallback_model == "gemini-3.1-flash-lite"
    assert settings.gemini_tts_fallback_model == "gemini-3.8-flash-tts"
    off = _load(gemini_text_fallback_model="", gemini_tts_fallback_model="")
    assert off.gemini_text_fallback_model is None and off.gemini_tts_fallback_model is None


@pytest.mark.req("NFR-05")
@pytest.mark.parametrize(
    "body",
    [
        b"{}",
        b'{"candidates": []}',
        b'{"candidates": [{"content": {"parts": ["x"]}}]}',
        json.dumps({"candidates": [{"content": {"parts": [{"inlineData": {}}]}}]}).encode(),
    ],
)
def test_gemini_malformed_envelope_is_invalid_output(body: bytes) -> None:
    with pytest.raises(AdapterInvalidOutput):
        client(FakeHttp(HttpResponse(200, body))).generate_json("p", {})


@pytest.mark.req("NFR-05")
@pytest.mark.parametrize("text", ["düz metin", "[1, 2]"])
def test_gemini_non_object_json_is_invalid_output(text: str) -> None:
    with pytest.raises(AdapterInvalidOutput):
        client(FakeHttp(gemini_text(text))).generate_json("p", {})


# --- Senaryo ------------------------------------------------------------------------


@pytest.mark.req("FR-06a", "FR-06b", "FR-15c")
def test_script_prompt_carries_brand_topic_language_and_duration() -> None:
    http = FakeHttp(gemini_text(scenes_json(4)))
    GeminiScriptGenerator(client(http)).generate_script(
        topic="İmza kahveler", language=Language.TR, target_duration_s=30, brand=BRAND
    )
    prompt = http.payload()["contents"][0]["parts"][0]["text"]
    for expected in (
        "Palermo Kafe",
        "İmza kahveler",
        "Türkçe",
        "30 saniye",
        "Bugün uğrayın!",
        "ucuz",
    ):
        assert expected in prompt
    assert f"tam {scene_count(30)} sahne" in prompt


@pytest.mark.req("FR-06a", "FR-20")
def test_script_prompt_asks_for_hook_shots_and_palette() -> None:
    http = FakeHttp(gemini_text(scenes_json(4)))
    GeminiScriptGenerator(client(http)).generate_script(
        topic="İmza kahveler", language=Language.TR, target_duration_s=30, brand=BRAND
    )
    payload = http.payload()
    prompt = payload["contents"][0]["parts"][0]["text"]
    for expected in ("hook", "camera", "lighting", "palette", "ilk 2 saniye"):
        assert expected in prompt
    schema = payload["generationConfig"]["responseSchema"]
    assert {"hook", "palette"} <= set(schema["properties"])
    scene_props = schema["properties"]["scenes"]["items"]["properties"]
    assert {"narration", "subject", "camera", "lighting"} <= set(scene_props)


RICH = {
    "title": "Palermo Kafe — Sabah Kahvesi",
    "hook": "Bu kahveyi denemeden geçme!",
    "palette": "sıcak kehribar, krem, koyu ahşap",
    "scenes": [
        {
            "narration": "Sabahın ilk kahvesi burada hazırlanıyor.",
            "subject": "barista latte dökerken",
            "camera": "yakın çekim, üstten",
            "lighting": "pencere ışığı, sabah",
        },
        {
            "narration": "Taze çekilmiş çekirdekler, özenle demleniyor.",
            "subject": "kahve çekirdekleri öğütücüde",
            "camera": "makro",
            "lighting": "sıcak tezgâh ışığı",
        },
        {
            "narration": "Hafta sonu dostlarınla gel.",
            "subject": "kafede gülümseyen arkadaşlar",
            "camera": "geniş açı",
            "lighting": "yumuşak gün ışığı",
        },
    ],
}


@pytest.mark.req("FR-06b", "FR-20")
def test_script_builds_shot_descriptions_hook_and_cta() -> None:
    script = GeminiScriptGenerator(client(FakeHttp(gemini_text(RICH)))).generate_script(
        topic="Sabah kahvesi", language=Language.TR, target_duration_s=15, brand=BRAND
    )
    first, _, last = script.scenes
    assert first.visual_description == (
        "barista latte dökerken — yakın çekim, üstten; pencere ışığı, sabah; "
        "renkler: sıcak kehribar, krem, koyu ahşap"
    )
    assert first.narration.startswith("Bu kahveyi denemeden geçme! Sabahın ilk kahvesi")
    assert last.narration.endswith("Bugün uğrayın!")  # marka CTA'sı son cümle
    normalized = normalize_script(
        script.title, [(s.narration, s.visual_description) for s in script.scenes]
    )
    assert script_errors(normalized) == {}


@pytest.mark.req("FR-06b")
def test_hook_and_cta_are_not_duplicated_and_fit_limits() -> None:
    data = {
        **RICH,
        "scenes": [
            {**RICH["scenes"][0], "narration": "Bu kahveyi denemeden geçme! Sabah burada."},
            RICH["scenes"][1],
            {**RICH["scenes"][2], "narration": "kelime " * 60 + "Bugün uğrayın!"},
        ],
    }
    script = GeminiScriptGenerator(client(FakeHttp(gemini_text(data)))).generate_script(
        topic="Sabah kahvesi", language=Language.TR, target_duration_s=15, brand=BRAND
    )
    assert script.scenes[0].narration.count("denemeden geçme") == 1
    assert script.scenes[2].narration.count("Bugün uğrayın!") == 1
    # Model CTA'yı farklı büyük harf/noktalamayla yazmışsa yeniden eklenmez (gerçek çıktıda görüldü)
    data["scenes"][2] = {**RICH["scenes"][2], "narration": "Bu tadı kaçırma, bugün uğrayın."}
    script = GeminiScriptGenerator(client(FakeHttp(gemini_text(data)))).generate_script(
        topic="Sabah kahvesi", language=Language.TR, target_duration_s=15, brand=BRAND
    )
    assert script.scenes[2].narration == "Bu tadı kaçırma, bugün uğrayın."
    assert all(len(s.narration) <= NARRATION_MAX for s in script.scenes)
    long_cta = "kelime " * 60
    data["scenes"][2] = {**RICH["scenes"][2], "narration": "Hadi gel. " * 40}
    brand = replace(BRAND, cta=long_cta.strip())
    script = GeminiScriptGenerator(client(FakeHttp(gemini_text(data)))).generate_script(
        topic="Sabah kahvesi", language=Language.TR, target_duration_s=15, brand=brand
    )
    assert len(script.scenes[2].narration) <= NARRATION_MAX


@pytest.mark.req("FR-06b")
def test_script_output_is_valid_per_srs_rules() -> None:
    script = GeminiScriptGenerator(client(FakeHttp(gemini_text(scenes_json(4))))).generate_script(
        topic="t" * 20, language=Language.TR, target_duration_s=30, brand=BRAND
    )
    normalized = normalize_script(
        script.title, [(s.narration, s.visual_description) for s in script.scenes]
    )
    assert script_errors(normalized) == {}
    assert len(script.scenes) == 4


@pytest.mark.req("FR-06b")
def test_script_is_clipped_to_limits() -> None:
    long = "kelime " * 120
    data = {
        "title": "Başlık " * 40,
        "scenes": [{"narration": long, "visual_description": long} for _ in range(11)],
    }
    script = GeminiScriptGenerator(client(FakeHttp(gemini_text(data)))).generate_script(
        topic="konu", language=Language.TR, target_duration_s=60, brand=BRAND
    )
    assert len(script.scenes) == 8
    assert len(script.title) <= 100
    assert all(len(s.narration) <= NARRATION_MAX for s in script.scenes)
    assert all(len(s.visual_description) <= 200 for s in script.scenes)
    assert all(not s.narration.endswith(" ") for s in script.scenes)


@pytest.mark.req("FR-06d")
def test_script_without_scene_list_is_invalid_output() -> None:
    with pytest.raises(AdapterInvalidOutput):
        GeminiScriptGenerator(client(FakeHttp(gemini_text({"title": "x"})))).generate_script(
            topic="konu", language=Language.TR, target_duration_s=30, brand=BRAND
        )


@pytest.mark.req("FR-06b")
def test_too_few_scenes_reach_service_rule_check() -> None:
    """Uydurulamayan çıktı adaptörde düzeltilmez; servis FR-06b ile reddeder (AI_INVALID_OUTPUT)."""
    script = GeminiScriptGenerator(client(FakeHttp(gemini_text(scenes_json(2))))).generate_script(
        topic="konu", language=Language.TR, target_duration_s=30, brand=BRAND
    )
    normalized = normalize_script(
        script.title, [(s.narration, s.visual_description) for s in script.scenes]
    )
    assert script_errors(normalized)


@pytest.mark.req("FR-06b")
@pytest.mark.parametrize(("seconds", "scenes"), [(15, 3), (30, 4), (60, 8), (180, 8)])
def test_scene_count_stays_within_3_to_8(seconds: int, scenes: int) -> None:
    assert scene_count(seconds) == scenes


@pytest.mark.req("FR-06b")
def test_clip_cuts_at_word_boundary() -> None:
    assert clip("bir  iki\nüç", 100) == "bir iki üç"
    assert clip("merhaba dünya güzel", 15) == "merhaba dünya"


# --- Açıklama ------------------------------------------------------------------------


SCRIPT = Script("Palermo Kafe", (ScriptScene("Kahve zamanı.", "fincan"),) * 3)


@pytest.mark.req("BR-07", "FR-09")
@pytest.mark.parametrize("platform", list(Platform))
def test_caption_is_cleaned_and_fits_platform(platform: Platform) -> None:
    data = {
        "text": "Palermo Kafe'de   imza latte keyfi! " * 20,
        "hashtags": ["kahve", "#Kahve", "#latte art", "#☕", "#palermo_kafe", "#a-b"] * 10,
    }
    caption = GeminiCaptionGenerator(
        client(FakeHttp(gemini_text(data))), PROFILES
    ).generate_caption(script=SCRIPT, platform=platform, brand=BRAND)
    profile = PROFILES[platform]
    assert caption_errors(caption.text, list(caption.hashtags), profile) == {}
    assert caption.hashtags[:1] == ("#kahve",)  # tekrar eden #Kahve atıldı
    assert "#Kahve" not in caption.hashtags
    assert "#" not in caption.hashtags  # yalnızca emoji olan atıldı


@pytest.mark.req("BR-07")
def test_caption_prompt_mentions_platform_limits() -> None:
    http = FakeHttp(gemini_text({"text": "Merhaba", "hashtags": []}))
    GeminiCaptionGenerator(client(http), PROFILES).generate_caption(
        script=SCRIPT, platform=Platform.YOUTUBE_SHORTS, brand=BRAND
    )
    prompt = http.payload()["contents"][0]["parts"][0]["text"]
    profile = PROFILES[Platform.YOUTUBE_SHORTS]
    assert "YouTube Shorts" in prompt
    assert str(profile.caption_max_length) in prompt
    assert "Kahve zamanı." in prompt


@pytest.mark.req("BR-07")
@pytest.mark.parametrize("data", [{"text": "  ", "hashtags": []}, {"text": "x", "hashtags": "y"}])
def test_caption_invalid_output(data: dict[str, Any]) -> None:
    with pytest.raises(AdapterInvalidOutput):
        GeminiCaptionGenerator(client(FakeHttp(gemini_text(data))), PROFILES).generate_caption(
            script=SCRIPT, platform=Platform.TIKTOK, brand=BRAND
        )


# --- Konu önerisi -------------------------------------------------------------------


@pytest.mark.req("FR-17", "BR-01")
def test_topics_filter_excluded_short_and_duplicates() -> None:
    topics = [
        "Latte sanatının sırları",
        "kısa",
        "LATTE SANATININ SIRLARI",
        "Filtre kahve nasıl demlenir?",
        "Soğuk demleme rehberi",
        "Kahve çekirdeği seçimi",
        "Espresso ile güne başlamak",
        "Mevsimin tatlıları ve kahve eşleşmeleri",
    ]
    http = FakeHttp(gemini_text({"topics": topics}))
    result = GeminiTopicSuggester(client(http)).suggest_topics(
        brand=BRAND, pillar="Kahve kültürü", exclude=("Filtre kahve nasıl demlenir?",)
    )
    assert result == [
        "Latte sanatının sırları",
        "Soğuk demleme rehberi",
        "Kahve çekirdeği seçimi",
        "Espresso ile güne başlamak",
        "Mevsimin tatlıları ve kahve eşleşmeleri",
    ]
    prompt = http.payload()["contents"][0]["parts"][0]["text"]
    assert "Kahve kültürü" in prompt and "Filtre kahve nasıl demlenir?" in prompt


@pytest.mark.req("FR-17")
def test_topics_none_valid_is_invalid_output() -> None:
    with pytest.raises(AdapterInvalidOutput):
        GeminiTopicSuggester(client(FakeHttp(gemini_text({"topics": ["x"]})))).suggest_topics(
            brand=BRAND, pillar="p", exclude=()
        )


# --- Seslendirme --------------------------------------------------------------------


@pytest.mark.req("FR-08", "BR-18")
@pytest.mark.parametrize(
    ("voice", "name"),
    [(Voice.TR_FEMALE, "Kore"), (Voice.TR_MALE, "Charon"), (Voice.EN_MALE, "Charon")],
)
def test_speech_writes_wav_with_pause(tmp_path: Path, voice: Voice, name: str) -> None:
    pcm = b"\x01\x00" * 24_000  # 1 sn
    http = FakeHttp(gemini_audio(pcm))
    speech = GeminiSpeechSynthesizer(client(http)).synthesize(
        text="Merhaba", voice=voice, output_path=tmp_path / "s.wav"
    )
    assert speech.duration_s == pytest.approx(1 + SCENE_PAUSE_S, abs=0.01)
    with wave.open(str(speech.path)) as wav:
        assert (wav.getnchannels(), wav.getsampwidth(), wav.getframerate()) == (1, 2, 24_000)
    payload = http.payload()
    assert http.calls[0]["url"].endswith("/tts-m:generateContent")
    assert payload["generationConfig"]["responseModalities"] == ["AUDIO"]
    voice_cfg = payload["generationConfig"]["speechConfig"]["voiceConfig"]
    assert voice_cfg["prebuiltVoiceConfig"]["voiceName"] == name


@pytest.mark.req("FR-08")
def test_speech_reads_sample_rate_from_mime(tmp_path: Path) -> None:
    http = FakeHttp(gemini_audio(b"\x00\x00" * 16_000 + b"\x00", mime="audio/L16;rate=16000"))
    speech = GeminiSpeechSynthesizer(client(http)).synthesize(
        text="x", voice=Voice.TR_FEMALE, output_path=tmp_path / "s.wav"
    )
    with wave.open(str(speech.path)) as wav:
        assert wav.getframerate() == 16_000


@pytest.mark.req("FR-08")
@pytest.mark.parametrize(
    "resp",
    [
        gemini_audio(b""),
        HttpResponse(
            200,
            json.dumps(
                {"candidates": [{"content": {"parts": [{"inlineData": {"data": "@@@"}}]}}]}
            ).encode(),
        ),
        gemini_text("metin"),
    ],
)
def test_speech_invalid_audio(tmp_path: Path, resp: HttpResponse) -> None:
    with pytest.raises(AdapterInvalidOutput):
        GeminiSpeechSynthesizer(client(FakeHttp(resp))).synthesize(
            text="x", voice=Voice.TR_FEMALE, output_path=tmp_path / "s.wav"
        )


# --- Pixabay görsel ------------------------------------------------------------------


def pixabay(http: FakeHttp, query: str = "latte coffee cup") -> PixabayVisualProvider:
    return PixabayVisualProvider(http, PIXABAY_KEY, lambda _d: query)


@pytest.mark.req("FR-08", "C-01")
@pytest.mark.parametrize(
    ("style", "image_type", "word"),
    [
        (VisualStyle.REALISTIC, "photo", ""),
        (VisualStyle.ILLUSTRATION, "illustration", ""),
        (VisualStyle.MINIMAL, "photo", " minimal"),
    ],
)
def test_pixabay_search_download_and_full_frame(
    tmp_path: Path, style: VisualStyle, image_type: str, word: str
) -> None:
    http = FakeHttp(pixabay_search(11, 22, 33), jpeg())
    path = pixabay(http).get_visual(
        description="İmza kahvemiz", style=style, output_path=tmp_path / "g.png"
    )
    with Image.open(path) as image:
        assert (image.format, image.size) == ("PNG", (1080, 1920))
    search = urlsplit(http.calls[0]["url"])
    params = parse_qs(search.query)
    assert (search.netloc, search.path) == ("pixabay.com", "/api/")
    assert params["key"] == [PIXABAY_KEY]
    assert params["q"] == [f"latte coffee cup{word}"]
    assert params["image_type"] == [image_type]
    assert params["orientation"] == ["vertical"]
    assert params["safesearch"] == ["true"]
    download = urlsplit(http.calls[1]["url"])
    assert download.netloc == "pixabay.com" and download.path.startswith("/get/")
    assert PIXABAY_KEY not in http.calls[1]["url"]  # anahtar görsel adresine gitmez


@pytest.mark.req("FR-08")
def test_pixabay_falls_back_to_webformat_url(tmp_path: Path) -> None:
    hit = {"webformatURL": "https://cdn.pixabay.com/photo/x_640.jpg"}
    http = FakeHttp(HttpResponse(200, json.dumps({"hits": [hit]}).encode()), jpeg())
    pixabay(http).get_visual(
        description="d", style=VisualStyle.REALISTIC, output_path=tmp_path / "g.png"
    )
    assert http.calls[1]["url"] == hit["webformatURL"]


@pytest.mark.req("FR-08")
def test_pixabay_pick_is_deterministic_per_description(tmp_path: Path) -> None:
    def download_url(desc: str) -> str:
        http = FakeHttp(pixabay_search(*range(1, 11)), jpeg())
        pixabay(http).get_visual(
            description=desc, style=VisualStyle.REALISTIC, output_path=tmp_path / "g.png"
        )
        return str(http.calls[1]["url"])

    assert download_url("sahne bir") == download_url("sahne bir")
    urls = {download_url(f"sahne {i}") for i in range(8)}
    assert len(urls) > 1  # farklı sahneler farklı görsel alabilir


@pytest.mark.req("FR-08")
def test_pixabay_retries_with_shorter_query_then_fails(tmp_path: Path) -> None:
    http = FakeHttp(pixabay_search(), pixabay_search(5), jpeg())
    pixabay(http, "warm cozy cafe interior").get_visual(
        description="d", style=VisualStyle.REALISTIC, output_path=tmp_path / "g.png"
    )
    assert parse_qs(urlsplit(http.calls[1]["url"]).query)["q"] == ["warm cozy"]

    empty = FakeHttp(pixabay_search(), pixabay_search())
    with pytest.raises(AdapterInvalidOutput):
        pixabay(empty, "warm cozy cafe").get_visual(
            description="d", style=VisualStyle.REALISTIC, output_path=tmp_path / "h.png"
        )


@pytest.mark.req("FR-08")
@pytest.mark.parametrize(
    "responses",
    [
        (
            HttpResponse(
                200, json.dumps({"hits": [{"largeImageURL": "https://evil.test/x.jpg"}]}).encode()
            ),
        ),
        (
            HttpResponse(
                200, json.dumps({"hits": [{"largeImageURL": "http://pixabay.com/x.jpg"}]}).encode()
            ),
        ),
        (
            HttpResponse(
                200,
                json.dumps({"hits": [{"largeImageURL": "https://notpixabay.com/x.jpg"}]}).encode(),
            ),
        ),
        (HttpResponse(200, json.dumps({"hits": [{}]}).encode()),),
        (HttpResponse(200, json.dumps({"hits": ["x"]}).encode()),),
        (HttpResponse(200, b"[]"), HttpResponse(200, b"[]")),
        (pixabay_search(1), HttpResponse(200, b"not an image")),
    ],
)
def test_pixabay_invalid_results(tmp_path: Path, responses: tuple[HttpResponse, ...]) -> None:
    with pytest.raises(AdapterInvalidOutput):
        pixabay(FakeHttp(*responses), "a b c").get_visual(
            description="d", style=VisualStyle.REALISTIC, output_path=tmp_path / "g.png"
        )


@pytest.mark.req("NFR-05", "C-02")
@pytest.mark.parametrize("status", [400, 429, 500])
def test_pixabay_http_errors_are_unavailable_without_leaking_key(
    tmp_path: Path, status: int, caplog: pytest.LogCaptureFixture
) -> None:
    with pytest.raises(AdapterUnavailable) as err:
        pixabay(FakeHttp(HttpResponse(status, b"[ERROR 400] Invalid API key"))).get_visual(
            description="d", style=VisualStyle.REALISTIC, output_path=tmp_path / "g.png"
        )
    assert PIXABAY_KEY not in str(err.value)
    assert PIXABAY_KEY not in caplog.text


@pytest.mark.req("FR-08")
def test_query_builder_uses_gemini() -> None:
    http = FakeHttp(gemini_text({"query": "  latte   art  "}))
    assert gemini_query_builder(client(http))("Latte sanatı olan fincan") == "latte art"
    assert "Latte sanatı olan fincan" in http.payload()["contents"][0]["parts"][0]["text"]


# --- Render ile birlikte (gerçek FFmpeg) ---------------------------------------------


@pytest.mark.ffmpeg
@pytest.mark.req("FR-08")
@pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="ffmpeg yok")
def test_render_with_real_adapters_produces_video_with_audio(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr("app.services.render.MAX_PARALLEL_VISUALS", 1)  # sıralı sahte yanıtlar
    pcm = b"\x10\x00\xf0\xff" * 12_000  # 1 sn kare dalga benzeri ses
    http = FakeHttp(
        gemini_text({"query": "coffee"}), pixabay_search(1), jpeg(),
        gemini_text({"query": "cafe"}), pixabay_search(2), jpeg((1200, 800)),
        gemini_audio(pcm), gemini_audio(pcm),
    )  # fmt: skip
    gem = client(http)
    adapters = RenderAdapters(
        GeminiSpeechSynthesizer(gem),
        PixabayVisualProvider(http, PIXABAY_KEY, gemini_query_builder(gem)),
        FfmpegVideoComposer(find_font(None)),
    )
    plan = RenderPlan(
        scenes=(("Hoş geldiniz.", "kahve"), ("Sizi bekliyoruz!", "kafe")),
        voice=Voice.TR_FEMALE,
        style=VisualStyle.REALISTIC,
        cta="Bugün uğrayın!",
        work_dir=tmp_path / "work",
        output_path=tmp_path / "out.mp4",
    )
    video = produce_video(plan, adapters)
    assert video.duration_s == pytest.approx(2 * (1 + SCENE_PAUSE_S), abs=0.2)
    assert video.path.stat().st_size > 0


def _wav_bytes(frames: bytes, rate: int, channels: int = 1, width: int = 2) -> bytes:
    buf = io.BytesIO()
    with wave.open(buf, "wb") as wav:
        wav.setnchannels(channels)
        wav.setsampwidth(width)
        wav.setframerate(rate)
        wav.writeframes(frames)
    return buf.getvalue()


@pytest.mark.req("FR-08")
def test_speech_accepts_wav_with_header(tmp_path: Path) -> None:
    """Bazı Gemini TTS modelleri `audio/wav` döndürür: başlık ses olarak okunmaz, hız başlıktan."""
    http = FakeHttp(gemini_audio(_wav_bytes(b"\x01\x00" * 16_000, 16_000), mime="audio/wav"))
    speech = GeminiSpeechSynthesizer(client(http)).synthesize(
        text="x", voice=Voice.TR_FEMALE, output_path=tmp_path / "s.wav"
    )
    assert speech.duration_s == pytest.approx(1 + SCENE_PAUSE_S, abs=0.01)
    with wave.open(str(speech.path)) as wav:
        assert wav.getframerate() == 16_000


@pytest.mark.req("FR-08")
@pytest.mark.parametrize(
    "data", [_wav_bytes(b"\x00\x00" * 10, 24_000, channels=2), b"RIFF" + b"\x00" * 40]
)
def test_speech_rejects_unsupported_wav(tmp_path: Path, data: bytes) -> None:
    with pytest.raises(AdapterInvalidOutput):
        GeminiSpeechSynthesizer(client(FakeHttp(gemini_audio(data, mime="audio/wav")))).synthesize(
            text="x", voice=Voice.TR_FEMALE, output_path=tmp_path / "s.wav"
        )


@pytest.mark.req("FR-22")
def test_instagram_uploader_gets_signed_public_video_url(tmp_path: Path) -> None:
    from app.media_links import MediaLinkSigner

    settings = make_settings(
        tmp_path,
        adapter_mode="real",
        gemini_api_key=GEMINI_KEY,
        instagram_app_id="ig-id",
        instagram_app_secret="ig-secret",
        instagram_config_id="cfg",
        public_base_url="https://ornek.ngrok-free.app/",
    )
    factory = AdapterFactory(settings=settings, faults=FaultInjector(), http_client=FakeHttp())
    uploader = factory.platform_publisher()._uploaders[Platform.INSTAGRAM_REELS]  # type: ignore[attr-defined]
    url = uploader._video_url(settings.media_dir / "videos" / "render_3.mp4")
    prefix = "https://ornek.ngrok-free.app/api/public/media/"
    assert url.startswith(prefix)
    token = url.removeprefix(prefix)
    assert (
        MediaLinkSigner.from_settings(settings, factory.clock).verify(token)
        == "videos/render_3.mp4"
    )
