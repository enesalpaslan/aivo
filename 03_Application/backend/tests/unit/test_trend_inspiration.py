"""FR-24(a): fikirden oluşan projenin senaryo istemine fikrin kancası, sahne taslağı ve kaynak
analizleri eklenir."""

import json

import pytest

from app.adapters.real.gemini import GeminiScriptGenerator
from app.enums import Language
from tests.unit.test_real_adapters import BRAND, FakeHttp, client, gemini_text

pytestmark = pytest.mark.req("FR-24")
SCRIPT = {
    "title": "Kahvenin sırrı",
    "hook": "Kahven neden acı?",
    "palette": "kehribar, krem",
    "scenes": [
        {
            "narration": "Kahven neden acı? Cevap öğütmede.",
            "subject": "kahve",
            "camera": "yakın",
            "lighting": "sıcak",
        }
    ]
    * 3,
}


def test_inspiration_is_added_to_script_prompt() -> None:
    http = FakeHttp(gemini_text(SCRIPT))
    GeminiScriptGenerator(client(http)).generate_script(
        topic="Kahvenin sırrı — Kahven neden acı?",
        language=Language.TR,
        target_duration_s=30,
        brand=BRAND,
        inspiration="Kanca: Kahven neden acı?\nSahne taslağı: Açılış; Gösterim; Kapanış",
    )
    prompt = json.loads(http.calls[0]["body"])["contents"][0]["parts"][0]["text"]
    assert "Sahne taslağı: Açılış; Gösterim; Kapanış" in prompt and "ilham" in prompt.lower()


def test_without_inspiration_prompt_is_unchanged() -> None:
    http = FakeHttp(gemini_text(SCRIPT))
    GeminiScriptGenerator(client(http)).generate_script(
        topic="Kahvenin sırrı", language=Language.TR, target_duration_s=30, brand=BRAND
    )
    prompt = json.loads(http.calls[0]["body"])["contents"][0]["parts"][0]["text"]
    assert "ilham" not in prompt.lower()


def test_inspiration_text_from_idea_and_sources(db) -> None:  # type: ignore[no-untyped-def]
    from sqlalchemy import select

    from app.models.trend import TrendIdea
    from app.services.trend_production import trend_inspiration
    from tests.unit.test_trend_service import FakeWriter, idea, run

    run(db, FakeWriter([idea(1, ("v4", "v3"))]))
    stored = db.scalars(select(TrendIdea)).one()
    text = trend_inspiration(db, stored.id)
    assert "Bunu bilmeden kahve demleme" in text  # kanca
    assert "Açılış; Gösterim; Kapanış" in text  # sahne taslağı
    assert text.count("Neden ilgi gördü: Neden") == 2  # iki kaynak analizi
    assert "Kaynak video 4" not in text  # kaynak başlığı kopyalanmasın diye verilmez
