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


MANUAL_TEXT_LENGTH = (50, 1600)
VISUAL_FROM_PARAGRAPH = 200


def split_paragraphs(text: str) -> list[str]:
    """FR-06e: boş satırlar (yalnızca boşluk içerenler dâhil) paragraf ayırıcıdır;
    ardışık boş satırlar tek ayırıcı sayılır; her paragraf kırpılır."""
    paragraphs: list[str] = []
    current: list[str] = []
    for line in text.splitlines():
        if line.strip():
            current.append(line)
        elif current:
            paragraphs.append("\n".join(current).strip())
            current = []
    if current:
        paragraphs.append("\n".join(current).strip())
    return paragraphs


def manual_script(title: str, text: str) -> ScriptText:
    """Her paragraf bir sahne; görsel tanımı paragrafın ilk 200 karakteri."""
    return normalize_script(title, [(p, p[:VISUAL_FROM_PARAGRAPH]) for p in split_paragraphs(text)])


def manual_script_errors(title: object, text: object) -> dict[str, str]:
    """Kendi senaryosu → {"title" | "text": "VALIDATION_ERROR"} (K-27).

    Metin uzunluğu, paragraf (sahne) sayısı ve paragraf uzunluğu hataları `text`
    alanında bildirilir; formda tek metin kutusu vardır.
    """
    if not isinstance(title, str) or not isinstance(text, str):
        return {
            field: "VALIDATION_ERROR"
            for field, value in (("title", title), ("text", text))
            if not isinstance(value, str)
        }
    errors: dict[str, str] = {}
    if not _between(title.strip(), TITLE_LENGTH):
        errors["title"] = "VALIDATION_ERROR"
    if not _between(text.strip(), MANUAL_TEXT_LENGTH) or script_errors(manual_script("-", text)):
        errors["text"] = "VALIDATION_ERROR"
    return errors


def manual_banned_fields(script: ScriptText, banned_words: Sequence[str]) -> dict[str, str]:
    """BR-13 ihlali kendi senaryosunda `title` / `text` alanlarına eşlenir."""
    return {
        ("title" if field == "title" else "text"): code
        for field, code in banned_word_fields(script, banned_words).items()
    }


def edited_script(title: object, scenes: object) -> tuple[ScriptText | None, dict[str, str]]:
    """FR-07 düzenleme girdisi → (senaryo, biçim hataları).

    `scenes` bir liste ve her öğe `narration` ve `visual_description` metinleri olan
    bir nesne olmalıdır; aksi hâlde ilgili alan VALIDATION_ERROR olur.
    """
    errors: dict[str, str] = {}
    if not isinstance(title, str):
        errors["title"] = "VALIDATION_ERROR"
    if not isinstance(scenes, list):
        errors["scenes"] = "VALIDATION_ERROR"
        return None, errors
    pairs: list[tuple[str, str]] = []
    for i, item in enumerate(scenes, start=1):
        scene = item if isinstance(item, dict) else {}
        narration, visual = scene.get("narration"), scene.get("visual_description")
        for field, value in (("narration", narration), ("visual_description", visual)):
            if not isinstance(value, str):
                errors[f"scenes.{i}.{field}"] = "VALIDATION_ERROR"
        pairs.append((str(narration or ""), str(visual or "")))
    script = normalize_script(title if isinstance(title, str) else "", pairs)
    return script, script_errors(script) | errors
