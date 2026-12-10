"""T5.1 — Video projesi durum makinesi (SRS 5.4 Şekil 2)."""

import itertools

import pytest

from app.enums import ProjectStatus as S
from app.errors import AppError
from app.rules.project_states import TRANSITIONS, ProjectEvent, allowed, next_status

E = ProjectEvent

# Şekil 2'nin birebir karşılığı (başlangıç → olay → hedef)
VALID = [
    (S.DRAFT, E.SCRIPT_GENERATED, S.SCRIPT_READY),
    (S.SCRIPT_READY, E.SCRIPT_GENERATED, S.SCRIPT_READY),  # yeniden üret
    (S.SCRIPT_READY, E.SCRIPT_EDITED, S.SCRIPT_READY),
    (S.SCRIPT_READY, E.RENDER_STARTED, S.RENDERING),
    (S.RENDERING, E.RENDER_SUCCEEDED, S.RENDERED),
    (S.RENDERING, E.RENDER_FAILED, S.RENDER_FAILED),
    (S.RENDER_FAILED, E.RENDER_STARTED, S.RENDERING),
    (S.RENDER_FAILED, E.SCRIPT_EDITED, S.SCRIPT_READY),
    (S.RENDERED, E.SCRIPT_EDITED, S.SCRIPT_READY),
]


@pytest.mark.req("FR-05", "FR-06", "FR-07", "FR-08")
@pytest.mark.parametrize(("start", "event", "end"), VALID)
def test_valid_transitions(start: S, event: ProjectEvent, end: S) -> None:
    assert allowed(start, event)
    assert next_status(start, event) is end


@pytest.mark.req("FR-05", "FR-06", "FR-07", "FR-08")
def test_table_matches_diagram_exactly() -> None:
    assert {(s, e): t for s, e, t in VALID} == TRANSITIONS


INVALID = [(s, e) for s, e in itertools.product(S, E) if (s, e) not in TRANSITIONS]


@pytest.mark.req("FR-06", "FR-07", "FR-08")
@pytest.mark.parametrize(("start", "event"), INVALID)
def test_invalid_transitions_rejected(start: S, event: ProjectEvent) -> None:
    assert not allowed(start, event)
    with pytest.raises(AppError) as exc:
        next_status(start, event)
    assert exc.value.code == "PROJECT_STATE_INVALID"


@pytest.mark.req("FR-06", "FR-07", "FR-08")
@pytest.mark.parametrize(
    ("start", "event"),
    [
        (S.RENDERING, E.SCRIPT_GENERATED),  # FR-06a: yalnız DRAFT/SCRIPT_READY
        (S.RENDERED, E.SCRIPT_GENERATED),
        (S.DRAFT, E.SCRIPT_EDITED),  # FR-07a: DRAFT ve RENDERING'de düzenleme yok
        (S.RENDERING, E.SCRIPT_EDITED),
        (S.DRAFT, E.RENDER_STARTED),  # FR-08a: yalnız SCRIPT_READY/RENDER_FAILED
        (S.RENDERED, E.RENDER_STARTED),
        (S.RENDERING, E.RENDER_STARTED),  # aynı anda iki render yok
    ],
)
def test_srs_named_rejections(start: S, event: ProjectEvent) -> None:
    assert (start, event) in INVALID


@pytest.mark.req("NFR-06")
def test_every_state_reachable_from_draft() -> None:
    reached = {S.DRAFT}
    frontier = [S.DRAFT]
    while frontier:
        current = frontier.pop()
        for (start, _), end in TRANSITIONS.items():
            if start is current and end not in reached:
                reached.add(end)
                frontier.append(end)
    assert reached == set(S)
