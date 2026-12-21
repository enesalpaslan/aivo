"""Sağlık kontrolü ve sistem bilgisi (SRS v2.0 6.2 — Herkes)."""

from typing import Literal

from fastapi import APIRouter, Request
from pydantic import BaseModel

from app import APP_VERSION
from app.config import AdapterMode

router = APIRouter(tags=["health"])


@router.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


class SystemInfo(BaseModel):
    # Çalışma modu (SRS 1.3): mock adaptörler DENEME, gerçek servisler GERÇEK (K-94).
    mode: Literal["DENEME", "GERCEK"]
    version: str


@router.get("/system/info", response_model=SystemInfo)
def system_info(request: Request) -> SystemInfo:
    """FR-25(a): arayüz DENEME modunda kalıcı şerit gösterir."""
    real = request.app.state.settings.adapter_mode is AdapterMode.REAL
    return SystemInfo(mode="GERCEK" if real else "DENEME", version=APP_VERSION)
