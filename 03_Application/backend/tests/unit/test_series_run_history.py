"""Seri çalıştırma geçmişi (FR-18e; T12.6)."""

from pathlib import Path

import pytest
from sqlalchemy.orm import Session

from app.enums import PostStatus, SeriesRunStatus
from app.services.series_runs import list_runs
from tests.unit.test_series_production import Prod
from tests.unit.test_series_runs import ACTIVATED, NEXT_SLOT, PRODUCTION, SLOT

pytestmark = pytest.mark.req("FR-18")


@pytest.fixture
def p(db: Session, tmp_path: Path) -> Prod:
    return Prod(db, tmp_path)


def test_empty(p: Prod) -> None:
    assert list_runs(p.db, p.series) == []


def test_newest_first_with_topic_project_and_post(p: Prod) -> None:
    run = p.start()
    p.rendered()
    p.series.social_account_id = None  # sonraki slot S1 → SKIPPED
    p.at(NEXT_SLOT - (SLOT - PRODUCTION))
    other = p.add_series(p.ig)  # başka serinin çalıştırması listelenmez
    p.clock.set(ACTIVATED)
    p.at(PRODUCTION)
    runs = list_runs(p.db, p.series)
    assert [r.slot_at for r in runs] == [NEXT_SLOT, SLOT]
    skipped, done = runs
    assert (skipped.status, skipped.reason, skipped.topic_id, skipped.project_id) == (
        SeriesRunStatus.SKIPPED,
        "ACCOUNT_NOT_AVAILABLE",
        None,
        None,
    )
    assert skipped.topic_text is None and skipped.post_status is None
    assert (done.id, done.status, done.topic_text) == (
        run.id,
        SeriesRunStatus.COMPLETED,
        "V60 ile filtre kahve",
    )
    assert (done.project_id, done.post_id) == (run.project_id, run.post_id)
    assert done.post_status is PostStatus.PENDING_APPROVAL
    assert done.created_at == PRODUCTION and done.finished_at is not None
    assert len(list_runs(p.db, other)) == 1
