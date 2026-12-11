"""T11.2 — seri durum makinesi (Şekil 4) ve saat çakışması (FR-16b; K-47)."""

import pytest

from app.enums import Plan, SeriesStatus
from app.errors import AppError
from app.rules.series_states import (
    ACTIVE_LIMIT,
    SeriesEvent,
    next_series_status,
    time_conflict,
)

pytestmark = pytest.mark.req("FR-16")
S, E = SeriesStatus, SeriesEvent

VALID = {
    (S.PAUSED, E.ACTIVATE): S.ACTIVE,
    (S.ACTIVE, E.USER_PAUSE): S.PAUSED,
    (S.ACTIVE, E.SYSTEM_PAUSE): S.PAUSED,
    (S.PAUSED, E.STOP): S.STOPPED,
    (S.ACTIVE, E.STOP): S.STOPPED,
}


@pytest.mark.parametrize(("status", "event"), [(s, e) for s in S for e in E])
def test_every_state_event_pair(status: SeriesStatus, event: SeriesEvent) -> None:
    """Tüm 3 × 4 çift: geçerli 5 geçiş, diğerleri SERIES_STATE_INVALID (STOPPED son durum)."""
    if (status, event) in VALID:
        assert next_series_status(status, event) is VALID[(status, event)]
    else:
        with pytest.raises(AppError) as err:
            next_series_status(status, event)
        assert err.value.code == "SERIES_STATE_INVALID"


@pytest.mark.req("BR-14")
def test_active_limits() -> None:
    assert ACTIVE_LIMIT == {Plan.FREE: 1, Plan.PRO: 5}


@pytest.mark.parametrize(
    ("a", "b", "conflict"),
    [
        ((["TUE"], "18:00"), (["TUE"], "18:30"), True),  # AC-13.5
        ((["TUE"], "18:00"), (["TUE"], "18:59"), True),  # 59 dk
        ((["TUE"], "18:00"), (["TUE"], "19:00"), False),  # 60 dk — AC-13.5 kabul
        ((["TUE"], "18:00"), (["TUE"], "17:01"), True),
        ((["TUE"], "18:00"), (["TUE"], "17:00"), False),
        ((["TUE"], "18:00"), (["TUE"], "18:00"), True),  # aynı saat
        ((["TUE"], "18:00"), (["WED"], "18:00"), False),  # ortak gün yok
        ((["MON", "FRI"], "09:00"), (["FRI", "SUN"], "09:45"), True),
        ((["MON"], "23:30"), (["TUE"], "00:10"), False),  # gece yarısı aşımı (K-47)
    ],
)
def test_time_conflict(a: tuple[list[str], str], b: tuple[list[str], str], conflict: bool) -> None:
    assert time_conflict(a[0], a[1], b[0], b[1]) is conflict
    assert time_conflict(b[0], b[1], a[0], a[1]) is conflict
