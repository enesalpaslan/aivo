"""T5.3 — Senaryo kuralları (FR-06b, BR-13)."""

import pytest

from app.rules.script import ScriptText, banned_word_fields, normalize_script, script_errors


def script(
    title: str = "Kış menüsü", n: int = 3, narration: str = "a", visual: str = "v"
) -> ScriptText:
    return normalize_script(title, [(narration, visual)] * n)


@pytest.mark.req("FR-06")
@pytest.mark.parametrize(("length", "ok"), [(0, False), (1, True), (100, True), (101, False)])
def test_title_length(length: int, ok: bool) -> None:
    assert ("title" not in script_errors(script(title="b" * length))) is ok


@pytest.mark.req("FR-06")
@pytest.mark.parametrize(("n", "ok"), [(2, False), (3, True), (8, True), (9, False)])
def test_scene_count(n: int, ok: bool) -> None:
    assert ("scenes" not in script_errors(script(n=n))) is ok


@pytest.mark.req("FR-06")
@pytest.mark.parametrize(("length", "ok"), [(0, False), (1, True), (300, True), (301, False)])
def test_narration_length(length: int, ok: bool) -> None:
    errors = script_errors(script(narration="n" * length))
    assert ("scenes.1.narration" not in errors) is ok


@pytest.mark.req("FR-06")
@pytest.mark.parametrize(("length", "ok"), [(0, False), (1, True), (200, True), (201, False)])
def test_visual_length(length: int, ok: bool) -> None:
    errors = script_errors(script(visual="g" * length))
    assert ("scenes.3.visual_description" not in errors) is ok


@pytest.mark.req("FR-06")
def test_texts_are_trimmed_before_measuring() -> None:
    s = normalize_script("  ", [("  bir  ", " g "), ("   ", "g"), ("x", "g")])
    assert s.scenes[0].narration == "bir"
    assert script_errors(s) == {
        "title": "VALIDATION_ERROR",
        "scenes.2.narration": "VALIDATION_ERROR",
    }


@pytest.mark.req("BR-13")
def test_banned_words_in_title_and_narration_only() -> None:
    s = normalize_script(
        "Ucuza kahve", [("Her gün taze", "ucuz görsel"), ("En ucuz fincan", "g"), ("kucuz", "g")]
    )
    assert banned_word_fields(s, ["ucuz"]) == {
        "title": "BRAND_WORD_VIOLATION",
        "scenes.2.narration": "BRAND_WORD_VIOLATION",
    }
    assert banned_word_fields(s, []) == {}
