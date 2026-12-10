"""Senaryo kuralları (FR-06b, BR-13; saf fonksiyonlar).

Metinler baştaki/sondaki boşluklar kırpılarak ölçülür ve öyle saklanır (K-26).
BR-13 denetimi başlık ve sahne anlatımlarına uygulanır; görsel tanımı BR-13'te
sayılmadığı için denetlenmez.
"""

from collections.abc import Sequence
from dataclasses import dataclass

from app.rules.banned_words import find_violations

TITLE_LENGTH = (1, 100)
SCENE_COUNT = (3, 8)
NARRATION_LENGTH = (1, 300)
VISUAL_LENGTH = (1, 200)


@dataclass(frozen=True)
class SceneText:
    narration: str
    visual_description: str


@dataclass(frozen=True)
class ScriptText:
    title: str
    scenes: tuple[SceneText, ...]


def normalize_script(title: str, scenes: Sequence[tuple[str, str]]) -> ScriptText:
    return ScriptText(title.strip(), tuple(SceneText(n.strip(), v.strip()) for n, v in scenes))


def _between(value: str, bounds: tuple[int, int]) -> bool:
    return bounds[0] <= len(value) <= bounds[1]


def script_errors(script: ScriptText) -> dict[str, str]:
    """FR-06b sınırları → {"title" | "scenes" | "scenes.<i>.narration" ...: VALIDATION_ERROR}.

    Sahne indisleri 1'den başlar (sahne sırası).
    """
    errors: dict[str, str] = {}
    if not _between(script.title, TITLE_LENGTH):
        errors["title"] = "VALIDATION_ERROR"
    if not SCENE_COUNT[0] <= len(script.scenes) <= SCENE_COUNT[1]:
        errors["scenes"] = "VALIDATION_ERROR"
    for i, scene in enumerate(script.scenes, start=1):
        if not _between(scene.narration, NARRATION_LENGTH):
            errors[f"scenes.{i}.narration"] = "VALIDATION_ERROR"
        if not _between(scene.visual_description, VISUAL_LENGTH):
            errors[f"scenes.{i}.visual_description"] = "VALIDATION_ERROR"
    return errors


def banned_word_fields(script: ScriptText, banned_words: Sequence[str]) -> dict[str, str]:
    """BR-13 ihlalleri → {"title" | "scenes.<i>.narration": "BRAND_WORD_VIOLATION"}."""
    texts = {"title": script.title} | {
        f"scenes.{i}.narration": s.narration for i, s in enumerate(script.scenes, start=1)
    }
    return {
        field: "BRAND_WORD_VIOLATION"
        for field, text in texts.items()
        if find_violations(text, list(banned_words))
    }
