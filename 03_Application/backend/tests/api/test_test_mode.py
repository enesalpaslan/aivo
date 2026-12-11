"""T10.1 — test modu saati (C-07b): kapalıyken /api/test/* 404, açıkken ADMIN saati ileri alır
ve zamanlayıcı hemen tetiklenir."""

from collections.abc import Iterator
from datetime import datetime, timedelta
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.clock import FakeClock
from app.config import PublishFault
from app.db import Base
from app.enums import Role
from app.main import create_app
from tests.conftest import make_settings
from tests.factories import add_user, auth_header

pytestmark = pytest.mark.req("C-07")
ROUTES = [
    ("GET", "/api/test/clock"),
    ("POST", "/api/test/clock/advance"),
    ("POST", "/api/test/faults/publish"),
]


@pytest.fixture
def tm_client(tmp_path: Path) -> Iterator[TestClient]:
    application = create_app(make_settings(tmp_path, test_mode=True))
    Base.metadata.create_all(application.state.engine)
    with TestClient(application) as c:
        yield c


def _admin(c: TestClient) -> dict[str, str]:
    add_user(c, "admin@aivo.test", role=Role.ADMIN)
    return auth_header(c, "admin@aivo.test")


@pytest.mark.req("NFR-04")
@pytest.mark.parametrize(("method", "path"), ROUTES)
def test_off_by_default_everything_404(client: TestClient, method: str, path: str) -> None:
    """Varsayılan kapalı; yönetici oturumuyla bile 404 (varlık sızmaz)."""
    assert client.app.state.settings.test_mode is False  # type: ignore[attr-defined]
    assert not isinstance(client.app.state.clock, FakeClock)  # type: ignore[attr-defined]
    resp = client.request(method, path, json={"minutes": 5}, headers=_admin(client))
    assert resp.status_code == 404
    assert resp.json()["error"]["code"] == "NOT_FOUND"


def test_admin_reads_and_advances_clock(tm_client: TestClient) -> None:
    h = _admin(tm_client)
    clock: FakeClock = tm_client.app.state.clock  # type: ignore[attr-defined]
    before = clock.now()
    got = tm_client.get("/api/test/clock", headers=h).json()
    assert datetime.fromisoformat(got["now"]) == before
    resp = tm_client.post("/api/test/clock/advance", json={"minutes": 90}, headers=h)
    assert resp.status_code == 200
    assert clock.now() == before + timedelta(minutes=90)
    assert datetime.fromisoformat(resp.json()["now"]) == clock.now()


def test_advance_triggers_scheduler_tick(tm_client: TestClient) -> None:
    seen: list[datetime] = []

    def task(session: Session, now: datetime) -> None:
        seen.append(now)

    tm_client.app.state.jobs.add_tick_task("t10_1_probe", task)  # type: ignore[attr-defined]
    h = _admin(tm_client)
    resp = tm_client.post("/api/test/clock/advance", json={"minutes": 15}, headers=h)
    assert resp.status_code == 200
    assert seen == [datetime.fromisoformat(resp.json()["now"])]


@pytest.mark.req("NFR-04", "FR-03")
@pytest.mark.parametrize(("method", "path"), ROUTES)
def test_business_forbidden_and_anonymous_401(
    tm_client: TestClient, method: str, path: str
) -> None:
    assert tm_client.request(method, path, json={"minutes": 5}).status_code == 401
    add_user(tm_client, "elif@kahveci.test")
    h = auth_header(tm_client, "elif@kahveci.test")
    resp = tm_client.request(method, path, json={"minutes": 5}, headers=h)
    assert (resp.status_code, resp.json()["error"]["code"]) == (403, "FORBIDDEN")


@pytest.mark.parametrize(
    ("minutes", "ok"),
    [(0, False), (1, True), (86_400, True), (86_401, False), (-5, False), ("x", False)],
)
def test_advance_bounds(tm_client: TestClient, minutes: object, ok: bool) -> None:
    """K-42: 1 dk … 60 gün; saat geri alınamaz."""
    h = _admin(tm_client)
    resp = tm_client.post("/api/test/clock/advance", json={"minutes": minutes}, headers=h)
    if ok:
        assert resp.status_code == 200
    else:
        assert (resp.status_code, resp.json()["error"]["code"]) == (400, "VALIDATION_ERROR")


def test_sessions_follow_test_clock(tm_client: TestClient) -> None:
    """Uygulama saati her yerde aynı: 60 dk'yı geçen ilerleme oturumu da sonlandırır (FR-02)."""
    h = _admin(tm_client)
    tm_client.post("/api/test/clock/advance", json={"minutes": 61}, headers=h)
    assert tm_client.get("/api/test/clock", headers=h).status_code == 401


@pytest.mark.req("FR-12", "C-07")
def test_advancing_clock_publishes_due_post(tm_client: TestClient) -> None:
    """Uçtan uca: planlı yayın → saat ileri → tick yayını alır → iş yükler → PUBLISHED."""
    from app.adapters.sandbox.publisher import TOKEN_PREFIX
    from app.enums import Language, Platform, PostStatus, ProjectStatus, VisualStyle, Voice
    from app.models.post import ScheduledPost
    from app.models.project import VideoProject
    from app.models.social_account import SocialAccount
    from app.security import TokenCipher

    app = tm_client.app
    h = _admin(tm_client)
    uid = add_user(tm_client, "elif@kahveci.test")
    media = app.state.settings.media_dir  # type: ignore[attr-defined]
    (media / "videos").mkdir(parents=True, exist_ok=True)
    (media / "videos" / "v.mp4").write_bytes(b"mp4")
    now = app.state.clock.now()  # type: ignore[attr-defined]
    cipher = TokenCipher.from_settings(app.state.settings)  # type: ignore[attr-defined]
    with app.state.session_factory() as s:  # type: ignore[attr-defined]
        project = VideoProject(
            user_id=uid,
            topic="Kahve",
            target_platforms=[Platform.TIKTOK],
            language=Language.TR,
            voice=Voice.TR_FEMALE,
            visual_style=VisualStyle.MINIMAL,
            target_duration=30,
            status=ProjectStatus.RENDERED,
            video_path="videos/v.mp4",
            video_duration=30.0,
            created_at=now,
            updated_at=now,
        )
        account = SocialAccount(
            user_id=uid,
            platform=Platform.TIKTOK,
            platform_account_id="tt-1",
            handle="@k",
            token_encrypted=cipher.encrypt(TOKEN_PREFIX + "x"),
            token_expires_at=now + timedelta(days=60),
            created_at=now,
        )
        s.add_all([project, account])
        s.flush()
        post = ScheduledPost(
            project_id=project.id,
            social_account_id=account.id,
            platform=Platform.TIKTOK,
            account_handle="@k",
            scheduled_at=now + timedelta(minutes=20),
            caption_text="Kahve",
            status=PostStatus.SCHEDULED,
            created_at=now,
        )
        s.add(post)
        s.commit()
        post_id = post.id
    tm_client.post("/api/test/clock/advance", json={"minutes": 19}, headers=h)
    assert app.state.jobs.drain() == 0  # type: ignore[attr-defined]
    tm_client.post("/api/test/clock/advance", json={"minutes": 1}, headers=h)
    assert app.state.jobs.drain() == 1  # type: ignore[attr-defined]
    with app.state.session_factory() as s:  # type: ignore[attr-defined]
        done = s.get_one(ScheduledPost, post_id)
        assert done.status is PostStatus.PUBLISHED
        assert done.platform_url


@pytest.mark.req("C-01", "C-07", "BR-09")
def test_publish_faults_queue_then_default(tm_client: TestClient) -> None:
    from app.adapters.base import PublishError

    h = _admin(tm_client)
    faults = tm_client.app.state.adapters.faults  # type: ignore[attr-defined]
    faults.queue_publish([PublishFault.TIMEOUT] * 5)  # eski sıra temizlenmeli
    resp = tm_client.post(
        "/api/test/faults/publish",
        json={"next": ["server_error", "rate_limit"], "default": "permanent"},
        headers=h,
    )
    assert resp.status_code == 204
    codes = []
    for _ in range(4):
        with pytest.raises(PublishError) as err:
            faults.check_publish()
        codes.append(err.value.error_code)
    assert codes == ["PLATFORM_5XX", "PLATFORM_429", "PLATFORM_4XX", "PLATFORM_4XX"]
    assert tm_client.post("/api/test/faults/publish", json={}, headers=h).status_code == 204
    faults.check_publish()  # varsayılan: hata yok


@pytest.mark.req("C-07", "NFR-04")
def test_publish_faults_validation_and_roles(tm_client: TestClient) -> None:
    h = _admin(tm_client)
    bad = tm_client.post("/api/test/faults/publish", json={"next": ["boom"]}, headers=h)
    assert bad.status_code == 400
    too_many = tm_client.post("/api/test/faults/publish", json={"next": ["none"] * 11}, headers=h)
    assert too_many.status_code == 400
    add_user(tm_client, "elif@kahveci.test")
    biz = auth_header(tm_client, "elif@kahveci.test")
    assert tm_client.post("/api/test/faults/publish", json={}, headers=biz).status_code == 403
