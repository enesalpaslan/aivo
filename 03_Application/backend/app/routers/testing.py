"""Test modu uçları (C-07). Yalnızca `TEST_MODE=true` iken uygulamaya eklenir; kapalıyken
`/api/test/*` 404 döner (NFR-04). Seri slotu tetikleme (C-07a) T11'de eklenir."""

from datetime import datetime, timedelta
from typing import Annotated

from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel, Field

from app.clock import FakeClock
from app.deps import require_admin
from app.models.user import User

router = APIRouter(prefix="/test", tags=["test-mode"])

MAX_ADVANCE_MINUTES = 60 * 24 * 60  # 60 gün (K-42)


class AdvanceIn(BaseModel):
    minutes: int = Field(ge=1, le=MAX_ADVANCE_MINUTES, strict=True)


class ClockOut(BaseModel):
    now: datetime


def _clock(request: Request) -> FakeClock:
    clock = request.app.state.clock
    assert isinstance(clock, FakeClock)  # noqa: S101 — router yalnızca test modunda eklenir
    return clock


@router.get("/clock")
def read_clock(request: Request, _: Annotated[User, Depends(require_admin)]) -> ClockOut:
    """Test modunda uygulama saati (yönetici ekranı için)."""
    return ClockOut(now=_clock(request).now())


@router.post("/clock/advance")
def advance_clock(
    body: AdvanceIn, request: Request, _: Annotated[User, Depends(require_admin)]
) -> ClockOut:
    """C-07b: saati ileri al ve zamanlayıcı tick'ini hemen çalıştır (vadesi gelen işler)."""
    clock = _clock(request)
    clock.advance(timedelta(minutes=body.minutes))
    request.app.state.jobs.tick()
    return ClockOut(now=clock.now())
