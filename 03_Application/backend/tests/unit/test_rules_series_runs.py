"""SRS 5.5 karar tablosu (FR-18b): her sütun + "–" (önemsiz) hücrelerin kombinasyonları."""

import itertools

import pytest

from app.enums import PauseReason
from app.rules.series_runs import RunDecision, decide_run

pytestmark = pytest.mark.req("FR-18")

CONFLICT = "SCHEDULE_CONFLICT"


@pytest.mark.parametrize(
    ("d1", "d2", "d3", "d4", "expected"),
    [
        (
            False,
            True,
            True,
            None,
            RunDecision("S1", False, "ACCOUNT_NOT_AVAILABLE", PauseReason.ACCOUNT_NOT_AVAILABLE),
        ),
        (True, False, True, None, RunDecision("S2", False, "QUEUE_EMPTY", PauseReason.QUEUE_EMPTY)),
        (
            True,
            True,
            False,
            None,
            RunDecision("S3", False, "QUOTA_EXCEEDED", PauseReason.QUOTA_EXCEEDED),
        ),
        (True, True, True, CONFLICT, RunDecision("S4", False, CONFLICT, None)),
        (True, True, True, None, RunDecision("S5", True, None, None)),
    ],
    ids=["S1", "S2", "S3", "S4", "S5"],
)
def test_decision_table_columns(
    d1: bool, d2: bool, d3: bool, d4: str | None, expected: RunDecision
) -> None:
    assert decide_run(account_active=d1, has_topic=d2, quota_ok=d3, slot_error=d4) == expected


@pytest.mark.parametrize(
    ("d2", "d3", "d4"), list(itertools.product([True, False], [True, False], [None, CONFLICT]))
)
def test_s1_ignores_later_conditions(d2: bool, d3: bool, d4: str | None) -> None:
    assert decide_run(account_active=False, has_topic=d2, quota_ok=d3, slot_error=d4).rule == "S1"


@pytest.mark.parametrize(("d3", "d4"), list(itertools.product([True, False], [None, CONFLICT])))
def test_s2_ignores_later_conditions(d3: bool, d4: str | None) -> None:
    assert decide_run(account_active=True, has_topic=False, quota_ok=d3, slot_error=d4).rule == "S2"


@pytest.mark.parametrize("d4", [None, CONFLICT])
def test_s3_ignores_d4(d4: str | None) -> None:
    assert (
        decide_run(account_active=True, has_topic=True, quota_ok=False, slot_error=d4).rule == "S3"
    )


def test_missed_slot_is_s4_with_window_reason() -> None:
    """K-52: slot zamanı planlanamıyorsa (C5) S4 gibi atlanır, seri ACTIVE kalır."""
    got = decide_run(
        account_active=True, has_topic=True, quota_ok=True, slot_error="SCHEDULE_OUT_OF_WINDOW"
    )
    assert got == RunDecision("S4", False, "SCHEDULE_OUT_OF_WINDOW", None)
