"""Senaryo servisi: AI ile üretim (FR-06a–d, BR-13).

Sıra: durum denetimi → (en fazla 3 deneme) adaptör çağrısı → yapı denetimi →
yasaklı kelime denetimi → kayıt. Hata hâlinde projeye dokunulmadan istisna fırlar
ve istek oturumu geri alınır; proje durumu ve önceki senaryo korunur (FR-06d).
"""

import logging

from sqlalchemy.orm import Session

from app.adapters.base import LLM_TIMEOUT_S, BrandContext, ScriptGenerator
from app.adapters.guard import call_ai
from app.clock import Clock
from app.errors import AppError
from app.models.brand_profile import BrandProfile
from app.models.project import Scene, VideoProject
from app.rules.project_states import ProjectEvent, next_status
from app.rules.script import (
    ScriptText,
    banned_word_fields,
    edited_script,
    manual_banned_fields,
    manual_script,
    manual_script_errors,
    normalize_script,
    script_errors,
)
from app.services.post_links import has_active_posts

log = logging.getLogger("aivo.scripts")

AI_ATTEMPTS = 3  # BR-13: ilk deneme + en fazla 2 tekrar


def brand_context(profile: BrandProfile) -> BrandContext:
    """FR-15c: AI'ya giden bağlam, o anki marka profilidir."""
    return BrandContext(
        business_name=profile.business_name,
        sector=profile.sector,
        audience=profile.audience,
        tone=profile.tone,
        cta=profile.cta,
        banned_words=tuple(profile.banned_words),
    )


def save_script(session: Session, clock: Clock, project: VideoProject, script: ScriptText) -> None:
    """Önceki senaryonun yerine yazar (sahne sırası 1'den)."""
    project.scenes.clear()
    session.flush()  # eski sahneler silinsin; (project_id, position) benzersiz
    project.scenes = [
        Scene(position=i, narration=s.narration, visual_description=s.visual_description)
        for i, s in enumerate(script.scenes, start=1)
    ]
    project.script_title = script.title
    project.updated_at = clock.now()
    session.flush()


def _ai_script(
    generator: ScriptGenerator,
    project: VideoProject,
    brand: BrandContext,
    timeout_s: float,
    inspiration: str | None = None,
) -> ScriptText:
    extra = {"inspiration": inspiration} if inspiration else {}
    for attempt in range(1, AI_ATTEMPTS + 1):
        raw = call_ai(
            generator.generate_script,
            timeout_s=timeout_s,
            topic=project.topic,
            language=project.language,
            target_duration_s=project.target_duration,
            brand=brand,
            **extra,
        )
        script = normalize_script(
            raw.title, [(s.narration, s.visual_description) for s in raw.scenes]
        )
        if script_errors(script):
            log.warning("AI senaryosu FR-06b'ye uymuyor", extra={"project_id": project.id})
            raise AppError("AI_INVALID_OUTPUT")
        if not banned_word_fields(script, brand.banned_words):
            return script
        log.info(
            "AI senaryosunda yasaklı kelime",
            extra={"project_id": project.id, "attempt": attempt},
        )
    raise AppError("AI_INVALID_OUTPUT")


def generate_script(
    session: Session,
    clock: Clock,
    project: VideoProject,
    profile: BrandProfile,
    generator: ScriptGenerator,
    *,
    timeout_s: float = LLM_TIMEOUT_S,
) -> VideoProject:
    new_status = next_status(project.status, ProjectEvent.SCRIPT_GENERATED)
    inspiration = None
    if project.trend_idea_id is not None:  # FR-24(a)
        from app.services.trend_production import trend_inspiration

        inspiration = trend_inspiration(session, project.trend_idea_id)
    script = _ai_script(generator, project, brand_context(profile), timeout_s, inspiration)
    save_script(session, clock, project, script)
    project.status = new_status
    return project


def enter_manual_script(
    session: Session,
    clock: Clock,
    project: VideoProject,
    profile: BrandProfile,
    title: object,
    text: object,
) -> VideoProject:
    """FR-06e: DRAFT/SCRIPT_READY projede kullanıcının kendi senaryosu.

    Sıra: durum → biçim (VALIDATION_ERROR) → yasaklı kelime (BRAND_WORD_VIOLATION).
    """
    new_status = next_status(project.status, ProjectEvent.SCRIPT_GENERATED)
    errors = manual_script_errors(title, text)
    if errors:
        raise AppError("VALIDATION_ERROR", fields=errors)
    script = manual_script(str(title), str(text))  # biçim denetiminden geçti: ikisi de metin
    violations = manual_banned_fields(script, profile.banned_words)
    if violations:
        raise AppError("BRAND_WORD_VIOLATION", fields=violations)
    save_script(session, clock, project, script)
    project.status = new_status
    return project


def edit_script(
    session: Session,
    clock: Clock,
    project: VideoProject,
    profile: BrandProfile,
    title: object,
    scenes: object,
) -> VideoProject:
    """FR-07: SCRIPT_READY/RENDERED/RENDER_FAILED projede senaryoyu düzenler.

    Sahne ekleme, silme ve sıralama gönderilen listeyle yapılır (sıra = liste sırası).
    RENDERED/RENDER_FAILED → SCRIPT_READY; RENDERED projenin videosu geçersiz sayılır
    (video bilgisi temizlenir). Sıra: durum → (d) aktif yayın → biçim → yasaklı kelime.
    """
    new_status = next_status(project.status, ProjectEvent.SCRIPT_EDITED)
    if has_active_posts(session, project.id):
        raise AppError("PROJECT_HAS_ACTIVE_POSTS")
    script, errors = edited_script(title, scenes)
    if script is None or errors:
        raise AppError("VALIDATION_ERROR", fields=errors)
    violations = banned_word_fields(script, profile.banned_words)
    if violations:
        raise AppError("BRAND_WORD_VIOLATION", fields=violations)
    save_script(session, clock, project, script)
    project.status = new_status
    project.video_path = None
    project.video_duration = None
    return project
