"""Sağlık kontrolü ve sistem bilgisi (SRS v2.0 6.2 — Herkes)."""

from typing import Literal

from fastapi import APIRouter, Request
from pydantic import BaseModel

from app import APP_VERSION
from app.config import AdapterMode
from app.enums import Platform
from app.services.trends import trends_available

router = APIRouter(tags=["health"])


@router.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


class SystemInfo(BaseModel):
    # Çalışma modu (SRS 1.3): mock adaptörler DENEME, gerçek servisler GERÇEK (K-94).
    mode: Literal["DENEME", "GERCEK"]
    version: str
    # FR-22a (K-107): bağlanabilen platformlar; GERÇEK modda yalnızca kimliği girilmiş olanlar
    platforms: list[Platform]
    # FR-23 (K-114): trend fikirleri kullanılabilir mi (GERÇEK modda YouTube anahtarı gerekir)
    trends: bool


@router.get("/system/info", response_model=SystemInfo)
def system_info(request: Request) -> SystemInfo:
    """FR-25(a): arayüz DENEME modunda kalıcı şerit gösterir."""
    real = request.app.state.settings.adapter_mode is AdapterMode.REAL
    configured = getattr(request.app.state.adapters.platform_publisher(), "configured", None)
    platforms = [p for p in Platform if configured is None or p in configured]
    return SystemInfo(
        mode="GERCEK" if real else "DENEME",
        version=APP_VERSION,
        platforms=platforms,
        trends=trends_available(request.app.state.adapters),
    )
