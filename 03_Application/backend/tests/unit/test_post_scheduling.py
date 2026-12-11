"""T9.2 — elle yayın planlama: SRS 5.3 karar tablosu (R1–R8) ve BR-04/05/06/07 sınırları."""

from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.clock import FakeClock
from app.config import DEFAULT_PLATFORM_PROFILES, load_platform_profiles
from app.enums import Language, Platform, PostStatus, ProjectStatus, Role, VisualStyle, Voice
from app.errors import AppError
from app.models.caption import Caption
from app.models.post import ScheduledPost
from app.models.project import VideoProject
from app.models.social_account import SocialAccount
from app.models.user import User
from app.services.posts import CaptionInput, PostRequest, schedule_post

T0 = datetime(2027, 1, 10, 9, 0, 30, tzinfo=UTC)  # saniyeli sunucu zamanı
PAST = datetime(2027, 1, 10, 9, 0, tzinfo=UTC)  # pencere dışı, tam dakika
PROFILES = load_platform_profiles(DEFAULT_PLATFORM_PROFILES)
BANNED = ["ucuz"]
GOOD = CaptionInput(text="Kış menümüz", hashtags=["#kahve"])
pytestmark = pytest.mark.req("FR-10")


class World:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.clock = FakeClock(T0)
        self.user = self.add_user("elif@kahveci.test")

    def add_user(self, email: str) -> User:
        user = User(email=email, password_hash="x", role=Role.BUSINESS, created_at=PAST)
        self.db.add(user)
        self.db.flush()
        return user

    def project(
        self,
        *,
        user: User | None = None,
        status: ProjectStatus = ProjectStatus.RENDERED,
        platforms: tuple[Platform, ...] = (Platform.YOUTUBE_SHORTS, Platform.TIKTOK),
        duration: float | None = 45.0,
    ) -> VideoProject:
        p = VideoProject(
            user_id=(user or self.user).id,
            topic="Filtre kahve nasıl demlenir?",
            target_platforms=list(platforms),
            language=Language.TR,
            voice=Voice.TR_FEMALE,
            visual_style=VisualStyle.MINIMAL,
            target_duration=30,
            status=status,
            video_path="videos/x.mp4" if duration else None,
            video_duration=duration,
            created_at=PAST,
            updated_at=PAST,
        )
        self.db.add(p)
        self.db.flush()
        return p

    def account(
        self,
        platform: Platform = Platform.YOUTUBE_SHORTS,
        *,
        user: User | None = None,
        expires: datetime | None = None,
        handle: str = "modakahve",
    ) -> SocialAccount:
        self.n = getattr(self, "n", 0) + 1
        a = SocialAccount(
            user_id=(user or self.user).id,
            platform=platform,
            platform_account_id=f"{platform.value}-{handle}-{self.n}",
            handle=f"@{handle}",
            token_encrypted="v1:x",
            token_expires_at=expires or T0 + timedelta(days=60),
            created_at=PAST,
        )
        self.db.add(a)
        self.db.flush()
        return a

    def post_at(
        self, account: SocialAccount, at: datetime, status: PostStatus, caption: str = "x"
    ) -> ScheduledPost:
        post = ScheduledPost(
            project_id=self.project(user=self.db.get(User, account.user_id)).id,
            social_account_id=account.id,
            platform=account.platform,
            account_handle=account.handle,
            scheduled_at=at,
            caption_text=caption,
            status=status,
            created_at=PAST,
        )
        self.db.add(post)
        self.db.flush()
        return post

    def schedule(
        self,
        project: VideoProject,
        account: SocialAccount,
        at: datetime | None = None,
        caption: CaptionInput | None = GOOD,
        user: User | None = None,
    ) -> ScheduledPost:
        req = PostRequest(
            project_id=project.id,
            social_account_id=account.id,
            scheduled_at=at or datetime(2027, 1, 11, 9, 0, tzinfo=UTC),
            caption=caption,
        )
        return schedule_post(self.db, self.clock, user or self.user, PROFILES, BANNED, req)

    def code(self, *args: object, **kwargs: object) -> str:
        with pytest.raises(AppError) as err:
            self.schedule(*args, **kwargs)  # type: ignore[arg-type]
        assert self.db.scalars(select(ScheduledPost)).all() == self.before
        return err.value.code


@pytest.fixture
def w(db: Session) -> World:
    world = World(db)
    world.before = []  # type: ignore[attr-defined]
    return world


def _count(db: Session) -> int:
    return len(db.scalars(select(ScheduledPost)).all())


# --- R8: kabul ----------------------------------------------------------------


def test_r8_accepted_as_scheduled(w: World) -> None:
    """AC-08.1."""
    project, account = w.project(), w.account()
    post = w.schedule(project, account)
    assert post.status is PostStatus.SCHEDULED
    assert post.scheduled_at == datetime(2027, 1, 11, 9, 0, tzinfo=UTC)
    assert post.caption_text == "Kış menümüz #kahve"
    assert (post.platform, post.account_handle) == (Platform.YOUTUBE_SHORTS, "@modakahve")
    assert (post.attempt_count, post.next_attempt_at, post.created_at) == (0, None, T0)


# --- Sahiplik önkoşulu (404) ----------------------------------------------------


def test_other_users_project_is_404(w: World) -> None:
    other = w.add_user("baska@x.test")
    assert w.code(w.project(user=other), w.account()) == "NOT_FOUND"


def test_other_users_account_is_404_even_if_project_not_rendered(w: World) -> None:
    other = w.add_user("baska@x.test")
    project = w.project(status=ProjectStatus.DRAFT, duration=None)
    assert w.code(project, w.account(user=other)) == "NOT_FOUND"


# --- R1…R7: her kural ve öncelik sırası -----------------------------------------


@pytest.mark.parametrize("status", [s for s in ProjectStatus if s is not ProjectStatus.RENDERED])
def test_r1_video_not_rendered(w: World, status: ProjectStatus) -> None:
    """AC-08.2; C1 başarısızsa diğer koşullar (süresi dolmuş hesap) önemsizdir."""
    project = w.project(status=status, duration=None)
    expired = w.account(expires=T0 - timedelta(days=1))
    assert w.code(project, expired, at=PAST) == "VIDEO_NOT_RENDERED"


@pytest.mark.parametrize(
    ("offset", "code"),
    [(timedelta(seconds=-1), None), (timedelta(0), None), (timedelta(seconds=1), "x")],
)
def test_r2_account_expiry_boundary(w: World, offset: timedelta, code: str | None) -> None:
    """AC-08.6; FR-04b: son geçerlilik **geçmiş** hesap EXPIRED."""
    account = w.account(expires=T0 - offset if offset else T0)
    if offset <= timedelta(0):
        assert w.schedule(w.project(), account).status is PostStatus.SCHEDULED
    else:
        assert w.code(w.project(), account, at=PAST) == "ACCOUNT_NOT_AVAILABLE"


def test_r3_platform_not_targeted(w: World) -> None:
    """AC-08.7; süre de pencere de bozuk olsa C3 önce gelir."""
    project = w.project(platforms=(Platform.TIKTOK,), duration=200.0)
    assert w.code(project, w.account(Platform.INSTAGRAM_REELS), at=PAST) == "PLATFORM_NOT_TARGETED"


@pytest.mark.req("BR-04")
@pytest.mark.parametrize(
    ("platform", "duration", "ok"),
    [
        (Platform.INSTAGRAM_REELS, 14.9, False),
        (Platform.INSTAGRAM_REELS, 15.0, True),
        (Platform.INSTAGRAM_REELS, 90.0, True),
        (Platform.INSTAGRAM_REELS, 90.1, False),
        (Platform.INSTAGRAM_REELS, 92.0, False),  # AC-08.3
        (Platform.TIKTOK, 92.0, True),  # AC-08.3
        (Platform.YOUTUBE_SHORTS, 60.0, True),
        (Platform.YOUTUBE_SHORTS, 60.1, False),
    ],
)
def test_r4_duration(w: World, platform: Platform, duration: float, ok: bool) -> None:
    project = w.project(platforms=tuple(Platform), duration=duration)
    if ok:
        assert w.schedule(project, w.account(platform)).id
    else:
        assert w.code(project, w.account(platform), at=PAST) == "DURATION_OUT_OF_RANGE"


@pytest.mark.req("BR-05")
@pytest.mark.parametrize(
    ("minutes", "ok"),
    [
        (-60, False),
        (14, False),  # AC-08.4
        (15, True),  # AC-08.4
        (43_200, True),
        (43_201, False),
    ],
)
def test_r5_window(w: World, minutes: int, ok: bool) -> None:
    """Sınır: sunucu zamanı 09:00:30 → en erken 09:15:30; dakikalık zamanlarda 09:16."""
    base = datetime(2027, 1, 10, 9, 0, tzinfo=UTC)
    at = base + timedelta(minutes=minutes)
    w.clock.set(base)
    if ok:
        assert w.schedule(w.project(), w.account(), at=at).id
    else:
        assert w.code(w.project(), w.account(), at=at) == "SCHEDULE_OUT_OF_WINDOW"


@pytest.mark.req("BR-05")
def test_r5_window_uses_seconds_of_server_time(w: World) -> None:
    """09:00:30'da 09:15 = 14 dk 30 sn sonra → pencere dışı; 09:16 kabul."""
    assert w.code(w.project(), w.account(), at=datetime(2027, 1, 10, 9, 15, tzinfo=UTC)) == (
        "SCHEDULE_OUT_OF_WINDOW"
    )
    assert w.schedule(w.project(), w.account(), at=datetime(2027, 1, 10, 9, 16, tzinfo=UTC)).id


@pytest.mark.req("BR-06")
@pytest.mark.parametrize(
    ("delta", "ok"),
    [(59, False), (60, True), (-59, False), (-60, True), (0, False)],
)
def test_r6_conflict_boundaries(w: World, delta: int, ok: bool) -> None:
    """AC-08.5: 20:00 doluyken 20:59 reddedilir, 21:00 kabul (iki yön)."""
    account = w.account()
    existing = datetime(2027, 1, 11, 20, 0, tzinfo=UTC)
    w.post_at(account, existing, PostStatus.SCHEDULED)
    w.before = w.db.scalars(select(ScheduledPost)).all()  # type: ignore[attr-defined]
    at = existing + timedelta(minutes=delta)
    if ok:
        assert w.schedule(w.project(), account, at=at).id
    else:
        assert w.code(w.project(), account, at=at) == "SCHEDULE_CONFLICT"


@pytest.mark.req("BR-06")
@pytest.mark.parametrize("status", list(PostStatus))
def test_r6_statuses_in_comparison(w: World, status: PostStatus) -> None:
    account = w.account()
    at = datetime(2027, 1, 11, 20, 0, tzinfo=UTC)
    w.post_at(account, at + timedelta(minutes=30), status)
    w.before = w.db.scalars(select(ScheduledPost)).all()  # type: ignore[attr-defined]
    blocking = status not in {
        PostStatus.CANCELLED,
        PostStatus.FAILED,
        PostStatus.REJECTED,
        PostStatus.EXPIRED,
    }
    if blocking:
        assert w.code(w.project(), account, at=at) == "SCHEDULE_CONFLICT"
    else:
        assert w.schedule(w.project(), account, at=at).id


@pytest.mark.req("BR-06")
def test_r6_other_account_does_not_conflict(w: World) -> None:
    at = datetime(2027, 1, 11, 20, 0, tzinfo=UTC)
    w.post_at(w.account(Platform.TIKTOK), at, PostStatus.SCHEDULED)
    assert w.schedule(w.project(), w.account(), at=at).id


@pytest.mark.req("BR-07")
@pytest.mark.parametrize(
    ("caption", "field"),
    [
        (CaptionInput(text="   ", hashtags=[]), "caption.text"),
        (CaptionInput(text="a" * 101, hashtags=[]), "caption.text"),  # YouTube 100
        (CaptionInput(text="a", hashtags=["#Kahve", "#kahve"]), "caption.hashtags.1"),
        (CaptionInput(text="a", hashtags=["kahve"]), "caption.hashtags.0"),
    ],
)
def test_r7_caption_invalid(w: World, caption: CaptionInput, field: str) -> None:
    with pytest.raises(AppError) as err:
        w.schedule(w.project(), w.account(), caption=caption)
    assert err.value.code == "CAPTION_INVALID"
    assert err.value.fields[field] == "CAPTION_INVALID"
    assert _count(w.db) == 0


@pytest.mark.req("BR-07")
def test_r7_publish_text_limit_boundary(w: World) -> None:
    """Yayın metni = açıklama + boşluk + hashtag'ler; YouTube 100 dâhil."""
    ok = CaptionInput(text="a" * 93, hashtags=["#kahve"])  # 93 + 1 + 6 = 100
    assert w.schedule(w.project(), w.account(), caption=ok).caption_text.endswith("#kahve")
    too_long = CaptionInput(text="a" * 94, hashtags=["#kahve"])
    with pytest.raises(AppError) as err:
        w.schedule(
            w.project(), w.account(), at=datetime(2027, 1, 12, 9, 0, tzinfo=UTC), caption=too_long
        )
    assert err.value.code == "CAPTION_INVALID"


@pytest.mark.req("BR-13")
def test_r7_banned_word_is_caption_invalid(w: World) -> None:
    """K-38: karar tablosu C7 (BR-07, BR-13) → CAPTION_INVALID; alan nedeni BRAND_WORD_VIOLATION."""
    with pytest.raises(AppError) as err:
        w.schedule(
            w.project(),
            w.account(),
            caption=CaptionInput(text="En ucuz kahve", hashtags=["#ucuzluk", "#kahve"]),
        )
    assert err.value.code == "CAPTION_INVALID"
    assert err.value.fields == {
        "caption.text": "BRAND_WORD_VIOLATION",
        "caption.hashtags.0": "BRAND_WORD_VIOLATION",
    }


def test_r6_before_r7(w: World) -> None:
    account = w.account()
    at = datetime(2027, 1, 11, 20, 0, tzinfo=UTC)
    w.post_at(account, at, PostStatus.SCHEDULED)
    w.before = w.db.scalars(select(ScheduledPost)).all()  # type: ignore[attr-defined]
    bad = CaptionInput(text="", hashtags=[])
    assert w.code(w.project(), account, at=at, caption=bad) == "SCHEDULE_CONFLICT"


def test_r5_before_r6_and_r4_before_r5(w: World) -> None:
    project = w.project(duration=61.0)
    assert w.code(project, w.account(), at=PAST) == "DURATION_OUT_OF_RANGE"
    assert w.code(w.project(), w.account(), at=PAST) == "SCHEDULE_OUT_OF_WINDOW"


# --- FR-10b: kayıtlı açıklama --------------------------------------------------


def _saved(w: World, project: VideoProject, platform: Platform, text: str, tags: list[str]) -> None:
    w.db.add(Caption(project_id=project.id, platform=platform, text=text, hashtags=tags))
    w.db.flush()


def test_saved_caption_used_when_none_given(w: World) -> None:
    project = w.project()
    _saved(w, project, Platform.TIKTOK, "TikTok metni", ["#tiktok"])
    _saved(w, project, Platform.YOUTUBE_SHORTS, "YouTube metni", ["#shorts", "#kahve"])
    post = w.schedule(project, w.account(), caption=None)
    assert post.caption_text == "YouTube metni #shorts #kahve"


def test_no_saved_caption_means_empty_and_invalid(w: World) -> None:
    project = w.project()
    _saved(w, project, Platform.TIKTOK, "TikTok metni", [])  # başka platformunki kullanılmaz
    with pytest.raises(AppError) as err:
        w.schedule(project, w.account(), caption=None)
    assert (err.value.code, err.value.fields) == (
        "CAPTION_INVALID",
        {"caption.text": "CAPTION_INVALID"},
    )


@pytest.mark.req("BR-13")
def test_saved_caption_not_rechecked_for_banned_words(w: World) -> None:
    """BR-13: önceden kaydedilmiş içerik yeniden denetlenmez (profil sonradan değişmiş olabilir)."""
    project = w.project()
    _saved(w, project, Platform.YOUTUBE_SHORTS, "Ucuz değil, uygun", [])
    assert w.schedule(project, w.account(), caption=None).caption_text == "Ucuz değil, uygun"


def test_given_caption_is_trimmed(w: World) -> None:
    post = w.schedule(
        w.project(), w.account(), caption=CaptionInput(text="  Merhaba ", hashtags=[" #a "])
    )
    assert post.caption_text == "Merhaba #a"


# --- FR-10a: zaman biçimi --------------------------------------------------------


@pytest.mark.parametrize(
    "at",
    [
        datetime(2027, 1, 11, 9, 0, 1, tzinfo=UTC),
        datetime(2027, 1, 11, 9, 0, 0, 500, tzinfo=UTC),
        datetime(2027, 1, 11, 9, 0),  # noqa: DTZ001 — saat dilimsiz
    ],
)
def test_scheduled_at_must_be_whole_minute_with_timezone(w: World, at: datetime) -> None:
    with pytest.raises(AppError) as err:
        w.schedule(w.project(), w.account(), at=at)
    assert (err.value.code, err.value.fields) == (
        "VALIDATION_ERROR",
        {"scheduled_at": "VALIDATION_ERROR"},
    )
