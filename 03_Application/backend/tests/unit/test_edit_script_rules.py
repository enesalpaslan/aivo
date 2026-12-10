"""T5.5 — Senaryo düzenleme girdisi (FR-07b)."""

import pytest

from app.rules.script import edited_script

S = {"narration": "anlatım", "visual_description": "görsel"}


@pytest.mark.req("FR-07")
def test_valid_edit() -> None:
    script, errors = edited_script(" Başlık ", [S, S, {**S, "narration": " son "}])
    assert errors == {}
    assert script is not None
    assert script.title == "Başlık"
    assert script.scenes[2].narration == "son"


@pytest.mark.req("FR-07")
@pytest.mark.parametrize(("n", "ok"), [(2, False), (3, True), (8, True), (9, False)])
def test_scene_count(n: int, ok: bool) -> None:
    assert ("scenes" not in edited_script("Başlık", [S] * n)[1]) is ok


@pytest.mark.req("FR-07")
def test_bad_types() -> None:
    assert edited_script(None, "x") == (
        None,
        {
            "title": "VALIDATION_ERROR",
            "scenes": "VALIDATION_ERROR",
        },
    )
    _, errors = edited_script("Başlık", [S, "metin", {"narration": 5}])
    assert errors == {
        "scenes.2.narration": "VALIDATION_ERROR",
        "scenes.2.visual_description": "VALIDATION_ERROR",
        "scenes.3.narration": "VALIDATION_ERROR",
        "scenes.3.visual_description": "VALIDATION_ERROR",
    }


@pytest.mark.req("FR-07")
@pytest.mark.parametrize(
    ("field", "length", "ok"),
    [
        ("narration", 300, True),
        ("narration", 301, False),
        ("visual_description", 200, True),
        ("visual_description", 201, False),
        ("narration", 0, False),
    ],
)
def test_scene_field_limits(field: str, length: int, ok: bool) -> None:
    _, errors = edited_script("Başlık", [S, S, {**S, field: "x" * length}])
    assert (f"scenes.3.{field}" not in errors) is ok
