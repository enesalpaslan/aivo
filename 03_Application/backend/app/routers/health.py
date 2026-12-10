"""Sağlık kontrolü (SRS 6.2: GET /api/health — Herkes)."""

from fastapi import APIRouter

router = APIRouter(tags=["health"])


@router.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
