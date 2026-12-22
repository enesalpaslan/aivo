"""Video analiz adaptörü (FR-23d, K-115): Gemini'ye YouTube adresi + JSON şema; mock karşılığı."""

import json

import pytest

from app.adapters.base import AdapterInvalidOutput, AdapterKind, AdapterUnavailable
from app.adapters.faults import FaultInjector
from app.adapters.mock.trends import MockVideoAnalyzer
from app.adapters.real.gemini import GeminiVideoAnalyzer
from app.adapters.real.http import HttpResponse
from app.config import TextFault
from app.rules.trends import analysis_is_valid
from tests.unit.test_real_adapters import BRAND, FakeHttp, client, gemini_text

pytestmark = pytest.mark.req("FR-23")
ANALYSIS = {
    "topic": "Evde filtre kahve demleme",
    "hook": "Kahven neden acı oluyor?",
    "style": "Hızlı kesmelerle adım adım anlatım",
    "visual": "Yakın çekim, sıcak ışık",
    "why": "Pratik ve merak uyandıran bir soruyla açılıyor",
}


def test_sends_youtube_url_as_file_data_and_reads_analysis() -> None:
    http = FakeHttp(gemini_text(ANALYSIS))
    result = GeminiVideoAnalyzer(client(http)).analyze_video(
        video_url="https://www.youtube.com/shorts/a1", brand=BRAND
    )
    assert result.as_dict() == ANALYSIS
    payload = json.loads(http.calls[0]["body"])
    video_part, text_part = payload["contents"][0]["parts"]
    assert video_part == {"fileData": {"fileUri": "https://www.youtube.com/watch?v=a1"}}
    prompt = text_part["text"]
    assert BRAND.audience in prompt and "Türkçe" in prompt
    assert BRAND.business_name not in prompt  # analiz videoyla ilgili; işletme adı gerekmez
    schema = payload["generationConfig"]["responseSchema"]
    assert set(schema["required"]) == {"topic", "hook", "style", "visual", "why"}


def test_long_fields_are_clipped_to_300() -> None:
    http = FakeHttp(gemini_text({**ANALYSIS, "why": "çok " * 200}))
    result = GeminiVideoAnalyzer(client(http)).analyze_video(
        video_url="https://www.youtube.com/watch?v=a1", brand=BRAND
    )
    assert len(result.why) <= 300 and analysis_is_valid(result.as_dict())


def test_empty_field_is_invalid_output() -> None:
    http = FakeHttp(gemini_text({**ANALYSIS, "hook": " "}))
    with pytest.raises(AdapterInvalidOutput):
        GeminiVideoAnalyzer(client(http)).analyze_video(
            video_url="https://www.youtube.com/watch?v=a1", brand=BRAND
        )


def test_inaccessible_video_is_unavailable() -> None:
    http = FakeHttp(HttpResponse(400, b'{"error": {"message": "video erisilemez"}}'))
    with pytest.raises(AdapterUnavailable):
        GeminiVideoAnalyzer(client(http)).analyze_video(
            video_url="https://www.youtube.com/watch?v=yok", brand=BRAND
        )


# --- mock ---------------------------------------------------------------------------


def test_mock_analysis_is_deterministic_and_valid() -> None:
    analyzer = MockVideoAnalyzer(FaultInjector())
    url = "https://www.youtube.com/results?search_query=Evde+3+adımda+filtre+kahve"
    first = analyzer.analyze_video(video_url=url, brand=BRAND)
    assert first == analyzer.analyze_video(video_url=url, brand=BRAND)
    assert analysis_is_valid(first.as_dict())
    assert "Evde 3 adımda filtre kahve" in first.topic


def test_mock_invalid_output_fault_breaks_analysis() -> None:
    faults = FaultInjector()
    faults.set_text(AdapterKind.VIDEO_ANALYZER, TextFault.INVALID_OUTPUT)
    result = MockVideoAnalyzer(faults).analyze_video(video_url="https://x.test/v", brand=BRAND)
    assert not analysis_is_valid(result.as_dict())
