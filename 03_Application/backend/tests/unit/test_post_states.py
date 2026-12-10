"""T9.1 — planlı yayın durum makinesi (SRS Şekil 3), aktif yayın (1.3), BR-06 kapsamı, BR-09."""

from datetime import timedelta
from itertools import product

import pytest

from app.enums import PostStatus as S
from app.errors import AppError
from app.rules.post_states import (
    ACTIVE_STATUSES,
    INITIAL_STATUSES,
    MAX_ATTEMPTS,
    SLOT_STATUSES,
    TRANSITIONS,
    PostEvent,
    failure_outcome,
    is_active,
    next_status,
)

E = PostEvent

# Şekil 3'teki her ok: (kaynak, olay) → hedef
EXPECTED = {
    (S.PENDING_APPROVAL, E.APPROVE): S.SCHEDULED,
    (S.PENDING_APPROVAL, E.REJECT): S.REJECTED,
    (S.PENDING_APPROVAL, E.APPROVAL_EXPIRED): S.EXPIRED,
    (S.PENDING_APPROVAL, E.SYSTEM_CANCEL): S.CANCELLED,
    (S.SCHEDULED, E.RESCHEDULE): S.SCHEDULED,
    (S.SCHEDULED, E.USER_CANCEL): S.CANCELLED,
    (S.SCHEDULED, E.SYSTEM_CANCEL): S.CANCELLED,
    (S.SCHEDULED, E.PUBLISH_STARTED): S.PUBLISHING,
    (S.RETRY_WAIT, E.PUBLISH_STARTED): S.PUBLISHING,
    (S.RETRY_WAIT, E.SYSTEM_CANCEL): S.CANCELLED,
    (S.PUBLISHING, E.UPLOAD_SUCCEEDED): S.PUBLISHED,
    (S.PUBLISHING, E.TRANSIENT_FAILURE): S.RETRY_WAIT,
    (S.PUBLISHING, E.PUBLISH_FAILED): S.FAILED,
}


@pytest.mark.req("FR-10", "FR-11", "FR-12", "FR-19", "FR-04")
@pytest.mark.parametrize(("pair", "target"), sorted(EXPECTED.items()))
def test_allowed_transitions(pair: tuple[S, PostEvent], target: S) -> None:
    assert next_status(*pair) is target


@pytest.mark.req("FR-10", "FR-12")
def test_table_matches_diagram_exactly() -> None:
    assert dict(TRANSITIONS) == EXPECTED


INVALID = [p for p in product(S, E) if p not in EXPECTED]


@pytest.mark.req("FR-11", "FR-19")
@pytest.mark.parametrize("pair", INVALID)
def test_every_other_pair_is_rejected(pair: tuple[S, PostEvent]) -> None:
    with pytest.raises(AppError) as err:
        next_status(*pair)
    assert err.value.code == "POST_STATE_INVALID"


@pytest.mark.req("FR-12")
@pytest.mark.parametrize("terminal", [S.PUBLISHED, S.FAILED, S.CANCELLED, S.REJECTED, S.EXPIRED])
def test_terminal_states_have_no_exit(terminal: S) -> None:
    assert not [p for p in TRANSITIONS if p[0] is terminal]


@pytest.mark.req("FR-04", "FR-14")
def test_publishing_cannot_be_cancelled() -> None:
    """FR-04d / FR-14b: PUBLISHING hariç aktif yayınlar iptal edilir."""
    with pytest.raises(AppError):
        next_status(S.PUBLISHING, E.SYSTEM_CANCEL)


@pytest.mark.req("FR-10", "FR-18")
def test_initial_statuses() -> None:
    assert {S.SCHEDULED, S.PENDING_APPROVAL} == INITIAL_STATUSES


# --- Aktif yayın (SRS 1.3) ve BR-06 kapsamı — denklik sınıfları ----------------


@pytest.mark.req("FR-07", "FR-04")
@pytest.mark.parametrize("status", list(S))
def test_active_definition(status: S) -> None:
    expected = status in {S.PENDING_APPROVAL, S.SCHEDULED, S.RETRY_WAIT, S.PUBLISHING}
    assert is_active(status) is expected
    assert (status in ACTIVE_STATUSES) is expected


@pytest.mark.req("BR-06")
@pytest.mark.parametrize("status", list(S))
def test_slot_statuses_for_br06(status: S) -> None:
    included = {S.PENDING_APPROVAL, S.SCHEDULED, S.RETRY_WAIT, S.PUBLISHING, S.PUBLISHED}
    assert (status in SLOT_STATUSES) is (status in included)


# --- BR-09 — karar tablosu ve sınır değerler -----------------------------------


@pytest.mark.req("BR-09")
@pytest.mark.parametrize(
    ("attempt", "transient", "status", "delay"),
    [
        (1, True, S.RETRY_WAIT, timedelta(minutes=1)),
        (2, True, S.RETRY_WAIT, timedelta(minutes=5)),
        (3, True, S.RETRY_WAIT, timedelta(minutes=15)),
        (4, True, S.FAILED, None),
        (1, False, S.FAILED, None),
        (3, False, S.FAILED, None),
        (4, False, S.FAILED, None),
    ],
)
def test_failure_outcome(attempt: int, transient: bool, status: S, delay: timedelta | None) -> None:
    outcome = failure_outcome(attempt, transient=transient)
    assert (outcome.status, outcome.retry_after) == (status, delay)


@pytest.mark.req("BR-09")
@pytest.mark.parametrize("attempt", [0, 5])
def test_failure_outcome_rejects_out_of_range_attempt(attempt: int) -> None:
    assert MAX_ATTEMPTS == 4
    with pytest.raises(ValueError):
        failure_outcome(attempt, transient=True)
