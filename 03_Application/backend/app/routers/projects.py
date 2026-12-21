"""Video projesi uç noktaları (SRS 6.2: /api/projects — BUSINESS, marka profili zorunlu)."""

from datetime import date
from typing import Annotated

from fastapi import APIRouter, Depends, Query, Request
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.adapters.factory import AdapterFactory, get_adapters
from app.clock import Clock, get_clock
from app.db import get_db
from app.deps import require_brand_profile, require_business
from app.enums import Platform, ProjectStatus
from app.models.brand_profile import BrandProfile
from app.models.user import User
from app.schemas.project import (
    CaptionIn,
    CostEstimateOut,
    EditScriptIn,
    ManualScriptIn,
    ProjectIn,
    ProjectOut,
    ProjectPageOut,
    ProjectSummaryOut,
)
from app.services import captions, cost, render, scripts
from app.services import projects as service
from app.services.cost import CostPolicy

router = APIRouter(prefix="/projects", tags=["projects"])


@router.get("")
def list_projects(
    user: Annotated[User, Depends(require_business)],
    db: Annotated[Session, Depends(get_db)],
    status: ProjectStatus | None = None,
    platform: Platform | None = None,
    created_from: date | None = None,
    created_to: date | None = None,
    page: Annotated[int, Query(ge=1)] = 1,
) -> ProjectPageOut:
    """FR-13a: filtreli, en yeniden eskiye, sayfa başına 20 proje."""
    flt = service.ProjectFilter(status, platform, created_from, created_to)
    result = service.list_projects(db, user, flt, page)
    return ProjectPageOut(
        items=[ProjectSummaryOut.model_validate(p, from_attributes=True) for p in result.items],
        page=result.page,
        page_size=result.page_size,
        total=result.total,
    )


@router.get("/{project_id}")
def get_project(
    project_id: int,
    user: Annotated[User, Depends(require_business)],
    db: Annotated[Session, Depends(get_db)],
) -> ProjectOut:
    """Proje detayı (sahnelerle); başkasınınki 404."""
    return ProjectOut.model_validate(
        service.get_project(db, user, project_id), from_attributes=True
    )


@router.post("", status_code=201)
def create_project(
    body: ProjectIn,
    request: Request,
    user: Annotated[User, Depends(require_business)],
    _profile: Annotated[BrandProfile, Depends(require_brand_profile)],
    db: Annotated[Session, Depends(get_db)],
    clock: Annotated[Clock, Depends(get_clock)],
) -> ProjectOut:
    """FR-05: geçerli istekte DRAFT proje (201)."""
    profiles = request.app.state.platform_profiles
    project = service.create_project(db, clock, user, body.model_dump(), profiles)
    return ProjectOut.model_validate(project, from_attributes=True)


@router.post("/{project_id}/script")
def generate_script(
    project_id: int,
    user: Annotated[User, Depends(require_business)],
    profile: Annotated[BrandProfile, Depends(require_brand_profile)],
    db: Annotated[Session, Depends(get_db)],
    clock: Annotated[Clock, Depends(get_clock)],
    adapters: Annotated[AdapterFactory, Depends(get_adapters)],
) -> ProjectOut:
    """FR-06a–d: AI ile senaryo üretir; proje SCRIPT_READY olur."""
    project = service.get_project(db, user, project_id)
    generator = adapters.script_generator(user)
    scripts.generate_script(db, clock, project, profile, generator)
    return ProjectOut.model_validate(project, from_attributes=True)


@router.post("/{project_id}/script/manual")
def enter_manual_script(
    project_id: int,
    body: ManualScriptIn,
    user: Annotated[User, Depends(require_business)],
    profile: Annotated[BrandProfile, Depends(require_brand_profile)],
    db: Annotated[Session, Depends(get_db)],
    clock: Annotated[Clock, Depends(get_clock)],
) -> ProjectOut:
    """FR-06e: kendi senaryosunu girer; proje SCRIPT_READY olur."""
    project = service.get_project(db, user, project_id)
    scripts.enter_manual_script(db, clock, project, profile, body.title, body.text)
    return ProjectOut.model_validate(project, from_attributes=True)


@router.put("/{project_id}/script")
def edit_script(
    project_id: int,
    body: EditScriptIn,
    user: Annotated[User, Depends(require_business)],
    profile: Annotated[BrandProfile, Depends(require_brand_profile)],
    db: Annotated[Session, Depends(get_db)],
    clock: Annotated[Clock, Depends(get_clock)],
) -> ProjectOut:
    """FR-07: başlık ve sahneleri (ekle/sil/sırala) kaydeder; proje SCRIPT_READY olur."""
    project = service.get_project(db, user, project_id)
    scripts.edit_script(db, clock, project, profile, body.title, body.scenes)
    return ProjectOut.model_validate(project, from_attributes=True)


@router.get("/{project_id}/cost-estimate")
def cost_estimate(
    project_id: int,
    user: Annotated[User, Depends(require_business)],
    db: Annotated[Session, Depends(get_db)],
    adapters: Annotated[AdapterFactory, Depends(get_adapters)],
) -> CostEstimateOut:
    """FR-21(a)(e): render planı ve tahmini maliyet (SCRIPT_READY / RENDER_FAILED)."""
    project = service.get_project(db, user, project_id)
    preview = cost.preview_plan(
        project.status,
        [scene.narration for scene in project.scenes],
        CostPolicy.from_settings(adapters.settings),
    )
    plan = preview.plan
    return CostEstimateOut(
        estimate_usd=plan.estimate_usd,
        limit_usd=preview.limit_usd,
        within_limit=preview.within_limit,
        trial=plan.trial,
        images=plan.usage.images,
        clip_seconds=plan.clip_seconds,
        speech_chars=plan.usage.speech_chars,
    )


@router.post("/{project_id}/render", status_code=202)
def start_render(
    project_id: int,
    user: Annotated[User, Depends(require_business)],
    db: Annotated[Session, Depends(get_db)],
    clock: Annotated[Clock, Depends(get_clock)],
    adapters: Annotated[AdapterFactory, Depends(get_adapters)],
) -> ProjectOut:
    """FR-08a, FR-21: render işini başlatır (202); proje RENDERING olur, iş arka planda yürür."""
    project = service.get_project(db, user, project_id)
    render.start_render(db, clock, user, project, CostPolicy.from_settings(adapters.settings))
    return ProjectOut.model_validate(project, from_attributes=True)


@router.get(
    "/{project_id}/video",
    response_class=FileResponse,
    responses={200: {"content": {"video/mp4": {}}}},
)
def get_video(
    project_id: int,
    request: Request,
    user: Annotated[User, Depends(require_business)],
    db: Annotated[Session, Depends(get_db)],
) -> FileResponse:
    """FR-08: videoyu önizleme/indirme için verir (Range destekli, video/mp4)."""
    project = service.get_project(db, user, project_id)
    path = render.video_file(project, request.app.state.settings.media_dir)
    # D-011: video yeniden oluşturulunca adres aynı kalır; her seferinde ETag ile doğrulansın
    return FileResponse(
        path,
        media_type="video/mp4",
        filename=f"aivo_proje_{project.id}.mp4",
        headers={"Cache-Control": "private, no-cache"},
    )


@router.post("/{project_id}/captions/generate")
def generate_captions(
    project_id: int,
    request: Request,
    user: Annotated[User, Depends(require_business)],
    profile: Annotated[BrandProfile, Depends(require_brand_profile)],
    db: Annotated[Session, Depends(get_db)],
    adapters: Annotated[AdapterFactory, Depends(get_adapters)],
) -> ProjectOut:
    """FR-09a: her hedef platform için açıklama + hashtag önerisi üretip kaydeder."""
    project = service.get_project(db, user, project_id)
    generator = adapters.caption_generator(user)
    profiles = request.app.state.platform_profiles
    captions.generate_captions(db, project, profile, generator, profiles)
    return ProjectOut.model_validate(project, from_attributes=True)


@router.put("/{project_id}/captions/{platform}")
def save_caption(
    project_id: int,
    platform: str,
    body: CaptionIn,
    request: Request,
    user: Annotated[User, Depends(require_business)],
    profile: Annotated[BrandProfile, Depends(require_brand_profile)],
    db: Annotated[Session, Depends(get_db)],
) -> ProjectOut:
    """FR-09b: platformun açıklama ve hashtag'lerini kaydeder (BR-07, BR-13)."""
    project = service.get_project(db, user, project_id)
    profiles = request.app.state.platform_profiles
    captions.save_caption(db, project, profile, platform, body.text, body.hashtags, profiles)
    return ProjectOut.model_validate(project, from_attributes=True)
