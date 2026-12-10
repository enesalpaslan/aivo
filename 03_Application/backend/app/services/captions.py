"""Açıklama ve hashtag servisi (FR-09, BR-07, BR-13; T7.2).

Üretim: SCRIPT_READY/RENDERED projede her hedef platform için AI önerisi alınır; önce
hepsi üretilip denetlenir, sonra kaydedilir. Herhangi bir platformda AI hatası olursa
hiçbir açıklama değişmez (FR-09a). Yapısal olarak BR-07'ye uymayan AI çıktısı hemen
`AI_INVALID_OUTPUT`; yasaklı kelime içeren çıktı en fazla 2 kez daha istenir (BR-13).

Kaydetme: sıra durum → platform → BR-07 (`CAPTION_INVALID`) → BR-13
(`BRAND_WORD_VIOLATION`). Proje `updated_at` değişmez (senaryo/video sürümü değildir).
"""

import logging

from sqlalchemy.orm import Session

from app.adapters.base import LLM_TIMEOUT_S, BrandContext, CaptionGenerator, Script, ScriptScene
from app.adapters.guard import call_ai
from app.config import PlatformProfile
from app.enums import Platform, ProjectStatus
from app.errors import AppError
from app.models.brand_profile import BrandProfile
from app.models.caption import Caption
from app.models.project import VideoProject
from app.rules.banned_words import find_violations
from app.rules.caption import caption_errors, normalize_caption
from app.services.scripts import AI_ATTEMPTS, brand_context

CAPTION_STATES = (ProjectStatus.SCRIPT_READY, ProjectStatus.RENDERED)  # FR-09a

log = logging.getLogger("aivo.captions")


def _ensure_state(project: VideoProject) -> None:
    if project.status not in CAPTION_STATES:
        raise AppError("PROJECT_STATE_INVALID")


def _script(project: VideoProject) -> Script:
    return Script(
        title=project.script_title or "",
        scenes=tuple(ScriptScene(s.narration, s.visual_description) for s in project.scenes),
    )


def banned_fields(text: str, hashtags: list[str], banned_words: list[str]) -> dict[str, str]:
    """BR-13: yayın metninin parçalarında (açıklama, her hashtag) yasaklı kelime."""
    fields: dict[str, str] = {}
    if find_violations(text, banned_words):
        fields["text"] = "BRAND_WORD_VIOLATION"
    for i, tag in enumerate(hashtags):
        if find_violations(tag, banned_words):
            fields[f"hashtags.{i}"] = "BRAND_WORD_VIOLATION"
    return fields


def _ai_caption(
    generator: CaptionGenerator,
    project: VideoProject,
    platform: Platform,
    brand: BrandContext,
    profile: PlatformProfile,
    timeout_s: float,
) -> tuple[str, list[str]]:
    script = _script(project)
    for attempt in range(1, AI_ATTEMPTS + 1):
        raw = call_ai(
            generator.generate_caption,
            timeout_s=timeout_s,
            script=script,
            platform=platform,
            brand=brand,
        )
        text, tags = normalize_caption(raw.text, list(raw.hashtags))
        if caption_errors(text, tags, profile):
            log.warning("AI açıklaması BR-07'ye uymuyor", extra={"project_id": project.id})
            raise AppError("AI_INVALID_OUTPUT")
        if not banned_fields(text, tags, list(brand.banned_words)):
            return text, tags
        log.info(
            "AI açıklamasında yasaklı kelime",
            extra={"project_id": project.id, "attempt": attempt},
        )
    raise AppError("AI_INVALID_OUTPUT")


def _store(project: VideoProject, platform: Platform, text: str, hashtags: list[str]) -> None:
    existing = next((c for c in project.captions if c.platform == platform), None)
    if existing is None:
        project.captions.append(Caption(platform=platform, text=text, hashtags=hashtags))
    else:
        existing.text, existing.hashtags = text, hashtags
    project.captions.sort(key=lambda c: c.platform)  # yüklemedeki sırayla aynı (order_by)


def generate_captions(
    session: Session,
    project: VideoProject,
    profile: BrandProfile,
    generator: CaptionGenerator,
    profiles: dict[Platform, PlatformProfile],
    *,
    timeout_s: float = LLM_TIMEOUT_S,
) -> VideoProject:
    """FR-09a: her hedef platform için öneri üretip kaydeder (öncekilerin yerine)."""
    _ensure_state(project)
    brand = brand_context(profile)
    results = {
        Platform(p): _ai_caption(
            generator, project, Platform(p), brand, profiles[Platform(p)], timeout_s
        )
        for p in project.target_platforms
    }
    for platform, (text, tags) in results.items():
        _store(project, platform, text, tags)
    session.flush()
    return project


def _clean(text: object, hashtags: object) -> tuple[object, object]:
    clean_text = text.strip() if isinstance(text, str) else text
    if isinstance(hashtags, list):
        hashtags = [t.strip() if isinstance(t, str) else t for t in hashtags]
    return clean_text, hashtags


def save_caption(
    session: Session,
    project: VideoProject,
    profile: BrandProfile,
    platform: str,
    text: object,
    hashtags: object,
    profiles: dict[Platform, PlatformProfile],
) -> VideoProject:
    """FR-09b: kullanıcının düzenlediği açıklamayı platform bazında kaydeder."""
    _ensure_state(project)
    if platform not in project.target_platforms:
        raise AppError("VALIDATION_ERROR", fields={"platform": "VALIDATION_ERROR"})
    target = Platform(platform)
    clean_text, clean_tags = _clean(text, hashtags)
    errors = caption_errors(clean_text, clean_tags, profiles[target])
    if errors:
        raise AppError("CAPTION_INVALID", fields=errors)
    # BR-07 denetiminden geçti: açıklama metin, hashtag'ler metin listesi
    final_text, final_tags = str(clean_text), [str(t) for t in clean_tags]  # type: ignore[attr-defined]
    violations = banned_fields(final_text, final_tags, profile.banned_words)
    if violations:
        raise AppError("BRAND_WORD_VIOLATION", fields=violations)
    _store(project, target, final_text, final_tags)
    session.flush()
    return project
