"""Trend yazarı (FR-23b, e; K-116): arama ifadeleri ve markaya uyarlanmış fikirler."""

import json

import pytest

from app.adapters.base import AdapterInvalidOutput, AdapterKind, SourceBrief, VideoAnalysis
from app.adapters.faults import FaultInjector
from app.adapters.mock.trends import MockTrendWriter
from app.adapters.real.gemini import GeminiTrendWriter
from app.config import TextFault
from app.rules.trends import IdeaDraft, idea_problems
from tests.unit.test_real_adapters import BRAND, FakeHttp, client, gemini_text

pytestmark = pytest.mark.req("FR-23")
ANALYSIS = VideoAnalysis("Filtre kahve", "Neden acı?", "Adım adım", "Yakın çekim", "Pratik")
SOURCES = [
    SourceBrief("a1", "Evde filtre kahve", ANALYSIS),
    SourceBrief("b2", "Latte art denemesi", ANALYSIS),
    SourceBrief("c3", "Sabah rutini", ANALYSIS),
]


def test_research_prompt_has_sector_and_audience_but_not_business_name() -> None:
    http = FakeHttp(gemini_text({"queries": [" kahve tarifi ", "filtre kahve", "latte art"]}))
    queries = GeminiTrendWriter(client(http)).research_queries(brand=BRAND)
    assert queries == ["kahve tarifi", "filtre kahve", "latte art"]
    prompt = json.loads(http.calls[0]["body"])["contents"][0]["parts"][0]["text"]
    assert BRAND.audience in prompt and BRAND.business_name not in prompt  # FR-23(b)


def test_ideas_are_clipped_and_carry_sources_and_rejections() -> None:
    raw = {
        "ideas": [
            {
                "title": "T" * 150,
                "hook": "Kanca",
                "outline": ["Bir", "İki", "Üç"],
                "source_ids": ["a1", "c3"],
            }
        ]
    }
    http = FakeHttp(gemini_text(raw))
    ideas = GeminiTrendWriter(client(http)).adapt_ideas(
        brand=BRAND, sources=SOURCES, count=2, rejected=("Eski fikir (copied_title)",)
    )
    assert len(ideas[0].title) <= 100 and ideas[0].source_ids == ("a1", "c3")
    assert ideas[0].outline == ("Bir", "İki", "Üç")
    prompt = json.loads(http.calls[0]["body"])["contents"][0]["parts"][0]["text"]
    assert "[a1] Evde filtre kahve" in prompt and "Eski fikir" in prompt and "2 " in prompt


def test_ideas_without_list_are_invalid() -> None:
    with pytest.raises(AdapterInvalidOutput):
        GeminiTrendWriter(client(FakeHttp(gemini_text({"ideas": "yok"})))).adapt_ideas(
            brand=BRAND, sources=SOURCES, count=5
        )


# --- mock ---------------------------------------------------------------------------


def test_mock_queries_and_ideas_pass_rules() -> None:
    writer = MockTrendWriter(FaultInjector())
    assert 3 <= len(writer.research_queries(brand=BRAND)) <= 5
    ideas = writer.adapt_ideas(brand=BRAND, sources=SOURCES, count=6)
    assert len(ideas) == 6 and len({i.title for i in ideas}) == 6
    known = {s.video_id: (s.title, "Kanal") for s in SOURCES}
    for i in ideas:
        draft = IdeaDraft(i.title, i.hook, list(i.outline), list(i.source_ids))
        assert idea_problems(draft, sources=known, banned_words=list(BRAND.banned_words)) == []


@pytest.mark.parametrize("fault", [TextFault.INVALID_OUTPUT, TextFault.BANNED_WORD])
def test_mock_faults_produce_rejected_ideas(fault: TextFault) -> None:
    faults = FaultInjector()
    faults.set_text(AdapterKind.TREND_WRITER, fault)
    first = MockTrendWriter(faults).adapt_ideas(brand=BRAND, sources=SOURCES, count=5)[0]
    known = {s.video_id: (s.title, "Kanal") for s in SOURCES}
    draft = IdeaDraft(first.title, first.hook, list(first.outline), list(first.source_ids))
    assert idea_problems(draft, sources=known, banned_words=list(BRAND.banned_words))


def test_prompts_use_turkish_sector_and_tone_labels() -> None:
    http = FakeHttp(
        gemini_text({"queries": ["a b", "c d", "e f"]}),
        gemini_text({"ideas": []}),
    )
    writer = GeminiTrendWriter(client(http))
    writer.research_queries(brand=BRAND)
    writer.adapt_ideas(brand=BRAND, sources=SOURCES, count=3)
    for call in http.calls:
        prompt = json.loads(call["body"])["contents"][0]["parts"][0]["text"]
        assert "Kafe ve restoran" in prompt and "FOOD_BEVERAGE" not in prompt
    assert "Samimi" in prompt and "FRIENDLY" not in prompt


def test_adapt_prompt_asks_for_natural_turkish() -> None:
    http = FakeHttp(gemini_text({"ideas": []}))
    GeminiTrendWriter(client(http)).adapt_ideas(brand=BRAND, sources=SOURCES, count=3)
    prompt = json.loads(http.calls[0]["body"])["contents"][0]["parts"][0]["text"]
    assert "İngilizce kelime kullanma" in prompt
