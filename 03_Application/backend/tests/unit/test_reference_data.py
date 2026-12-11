"""SRS 2.6 referans test verisi (T16.5)."""

import base64
import itertools
from collections import defaultdict
from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.adapters.sandbox.publisher import TOKEN_PREFIX
from app.clock import FakeClock
from app.enums import (
    Plan,
    PostStatus,
    ProjectStatus,
    Role,
    Sector,
    SeriesStatus,
    TopicStatus,
)
from app.models.brand_profile import BrandProfile
from app.models.post import ScheduledPost
from app.models.project import VideoProject
from app.models.render_job import RenderJob
from app.models.series import Series, SeriesTopic
from app.models.social_account import SocialAccount
from app.models.user import User
from app.reference_data import REFERENCE, ReferenceSize, reference_email, seed_reference
from app.rules.series_states import ACTIVE_LIMIT
from app.security import TokenCipher, verify_password
from app.services.quota import get_quota
from tests.conftest import TEST_ENCRYPTION_KEY

pytestmark = pytest.mark.req("NFR-01", "NFR-08")  # SRS 2.6 referans ortamı
NOW = datetime(2027, 1, 10, 9, 0, tzinfo=UTC)
CIPHER = TokenCipher(base64.b64decode(TEST_ENCRYPTION_KEY))
SMALL = ReferenceSize(businesses=3, projects=12, series=6, posts=24)


def _count(db: Session, model: type) -> int:
    return int(db.scalar(select(func.count()).select_from(model)) or 0)


def test_reference_size_matches_srs() -> None:
    assert ReferenceSize(businesses=50, projects=1000, series=100, posts=2000) == REFERENCE


def test_full_reference_counts(db: Session) -> None:
    report = seed_reference(
        db, FakeClock(NOW), REFERENCE, password="Referans2026", cipher=CIPHER, rounds=4
    )
    assert _count(db, User) == 50
    assert _count(db, VideoProject) == 1000
    assert _count(db, Series) == 100
    assert _count(db, ScheduledPost) == 2000
    assert report == ["50 işletme", "1000 proje", "100 seri", "2000 planlı yayın"]
    # D-005: her profil ORM ile okunabilmeli (geçersiz sektör üretim hattını çökertir)
    sectors = {p.sector for p in db.scalars(select(BrandProfile))}
    assert sectors <= set(Sector)
    assert len(sectors) > 1


@pytest.fixture
def small(db: Session) -> FakeClock:
    clock = FakeClock(NOW)
    seed_reference(db, clock, SMALL, password="Referans2026", cipher=CIPHER, rounds=4)
    return clock


def test_accounts_and_login(db: Session, small: FakeClock) -> None:
    users = db.scalars(select(User).order_by(User.id)).all()
    assert [u.email for u in users] == [reference_email(i) for i in range(1, 4)]
    assert all(u.role is Role.BUSINESS and u.plan is Plan.PRO for u in users)
    assert verify_password("Referans2026", users[0].password_hash)
    assert _count(db, BrandProfile) == 3
    assert _count(db, SocialAccount) == 3
    account = db.scalars(select(SocialAccount)).first()
    assert account is not None
    assert CIPHER.decrypt(account.token_encrypted).startswith(TOKEN_PREFIX)  # sandbox yükler


def test_data_respects_business_rules(db: Session, small: FakeClock) -> None:
    posts = db.scalars(select(ScheduledPost)).all()
    by_account: dict[int, list[datetime]] = defaultdict(list)
    for p in posts:
        project = db.get_one(VideoProject, p.project_id)
        account = db.get_one(SocialAccount, p.social_account_id)
        assert project.user_id == account.user_id  # sahiplik tutarlı
        assert project.status is ProjectStatus.RENDERED
        assert p.status is PostStatus.SCHEDULED
        at = p.scheduled_at.replace(tzinfo=UTC)
        assert NOW + timedelta(minutes=15) <= at <= NOW + timedelta(days=30)  # BR-05
        assert at.second == 0 and at.microsecond == 0
        by_account[p.social_account_id].append(at)
    for times in by_account.values():
        times.sort()
        assert all(b - a >= timedelta(minutes=60) for a, b in itertools.pairwise(times))
    for user in db.scalars(select(User)):
        active = db.scalar(
            select(func.count())
            .select_from(Series)
            .where(Series.user_id == user.id, Series.status == SeriesStatus.ACTIVE)
        )
        assert active <= ACTIVE_LIMIT[user.plan]  # BR-14
        assert get_quota(db, small, user).used == 0  # render işleri geçmiş aylarda
    assert _count(db, RenderJob) == 12
    assert all(t.status is TopicStatus.QUEUED for t in db.scalars(select(SeriesTopic)))
    assert _count(db, SeriesTopic) == 6 * 5


def test_deterministic_and_idempotent(db: Session, small: FakeClock) -> None:
    first = [(p.scheduled_at, p.caption_text) for p in db.scalars(select(ScheduledPost))]
    report = seed_reference(db, small, SMALL, password="Referans2026", cipher=CIPHER, rounds=4)
    assert report == ["referans verisi zaten var; değişiklik yapılmadı"]
    assert _count(db, User) == 3
    assert first == [(p.scheduled_at, p.caption_text) for p in db.scalars(select(ScheduledPost))]


def test_sizes_must_divide_evenly(db: Session) -> None:
    with pytest.raises(ValueError, match="işletme"):
        seed_reference(
            db, FakeClock(NOW), ReferenceSize(3, 10, 6, 24), password="x", cipher=CIPHER, rounds=4
        )
