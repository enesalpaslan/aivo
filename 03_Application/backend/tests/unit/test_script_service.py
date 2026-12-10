"""T5.3 — AI ile senaryo üretimi servisi (FR-06a–d, BR-13)."""

import threading
from collections.abc import Iterator
from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy.orm import Session

from app.adapters.base import AdapterTimeout, BrandContext, Script, ScriptScene
from app.clock import FakeClock
from app.enums import Language, Platform, ProjectStatus, Role, Sector, Tone, VisualStyle, Voice
from app.errors import AppError
from app.models import BrandProfile, Scene, User, VideoProject
from app.services.scripts import AI_ATTEMPTS, brand_context, generate_script

T0 = datetime(2026, 12, 10, 9, 0, tzinfo=UTC)


def good(title: str = "Kış menümüz", n: int = 4) -> Script:
    return Script(title, tuple(ScriptScene(f"Sahne {i} anlatımı", f"Görsel {i}") for i in range(n)))


BANNED = Script("Ucuz kış menüsü", tuple(ScriptScene("anlatım", "görsel") for _ in range(3)))


class FakeGenerator:
    """Sıradaki yanıtları sırayla döndürür; istisna örneği ise fırlatır."""

    def __init__(self, *responses: Script | Exception) -> None:
        self.responses: Iterator[Script | Exception] = iter(responses)
        self.calls: list[dict[str, object]] = []

    def generate_script(self, **kwargs: object) -> Script:
        self.calls.append(kwargs)
        item = next(self.responses)
        if isinstance(item, Exception):
            raise item
        return item


@pytest.fixture
def clock() -> FakeClock:
    return FakeClock(T0)


@pytest.fixture
def profile(db: Session) -> BrandProfile:
    user = User(email="elif@kahveci.test", password_hash="-", role=Role.BUSINESS, created_at=T0)
    db.add(user)
    db.flush()
    p = BrandProfile(
        user_id=user.id,
        business_name="Moda Kahve",
        sector=Sector.FOOD_BEVERAGE,
        audience="Kahve severler",
        tone=Tone.FRIENDLY,
        cta=None,
        banned_words=["ucuz"],
        created_at=T0,
        updated_at=T0,
    )
    db.add(p)
    db.commit()
    return p


def make_project(db: Session, profile: BrandProfile, status: ProjectStatus) -> VideoProject:
    p = VideoProject(
        user_id=profile.user_id,
        topic="Yeni kış menümüzdeki tarçınlı latte",
        target_platforms=[Platform.INSTAGRAM_REELS],
        language=Language.TR,
        voice=Voice.TR_FEMALE,
        visual_style=VisualStyle.MINIMAL,
        target_duration=45,
        status=status,
        created_at=T0,
        updated_at=T0,
    )
    db.add(p)
    db.commit()
    return p


@pytest.mark.req("FR-06", "FR-15")
def test_success_saves_script_and_sends_context(
    db: Session, clock: FakeClock, profile: BrandProfile
) -> None:
    project = make_project(db, profile, ProjectStatus.DRAFT)
    gen = FakeGenerator(good())
    clock.advance(timedelta(minutes=5))
    generate_script(db, clock, project, profile, gen)
    db.commit()
    db.expire_all()
    assert project.status is ProjectStatus.SCRIPT_READY
    assert project.script_title == "Kış menümüz"
    assert [(s.position, s.narration) for s in project.scenes] == [
        (i + 1, f"Sahne {i} anlatımı") for i in range(4)
    ]
    assert project.updated_at == T0 + timedelta(minutes=5)
    call = gen.calls[0]
    assert call["topic"] == "Yeni kış menümüzdeki tarçınlı latte"
    assert (call["language"], call["target_duration_s"]) == (Language.TR, 45)
    assert call["brand"] == brand_context(profile)
    assert isinstance(call["brand"], BrandContext)
    assert call["brand"].banned_words == ("ucuz",)


@pytest.mark.req("FR-06")
def test_regenerate_replaces_previous_script(
    db: Session, clock: FakeClock, profile: BrandProfile
) -> None:
    project = make_project(db, profile, ProjectStatus.DRAFT)
    generate_script(db, clock, project, profile, FakeGenerator(good(n=6)))
    db.commit()
    generate_script(db, clock, project, profile, FakeGenerator(good("İkinci", n=3)))
    db.commit()
    db.expire_all()
    assert project.status is ProjectStatus.SCRIPT_READY
    assert project.script_title == "İkinci"
    assert len(project.scenes) == 3
    assert db.query(Scene).count() == 3


@pytest.mark.req("FR-06")
@pytest.mark.parametrize(
    "status", [ProjectStatus.RENDERING, ProjectStatus.RENDERED, ProjectStatus.RENDER_FAILED]
)
def test_wrong_state_rejected_without_calling_ai(
    db: Session, clock: FakeClock, profile: BrandProfile, status: ProjectStatus
) -> None:
    project = make_project(db, profile, status)
    gen = FakeGenerator(good())
    with pytest.raises(AppError) as err:
        generate_script(db, clock, project, profile, gen)
    assert err.value.code == "PROJECT_STATE_INVALID"
    assert gen.calls == []


@pytest.mark.req("BR-13")
@pytest.mark.parametrize("banned_count", [1, 2])
def test_banned_word_retried_then_succeeds(
    db: Session, clock: FakeClock, profile: BrandProfile, banned_count: int
) -> None:
    project = make_project(db, profile, ProjectStatus.DRAFT)
    gen = FakeGenerator(*[BANNED] * banned_count, good())
    generate_script(db, clock, project, profile, gen)
    assert len(gen.calls) == banned_count + 1
    assert project.status is ProjectStatus.SCRIPT_READY


@pytest.mark.req("BR-13", "FR-06")
def test_banned_word_three_times_is_invalid_output(
    db: Session, clock: FakeClock, profile: BrandProfile
) -> None:
    """AC-12.6: 1 + 2 tekrar, sonra AI_INVALID_OUTPUT; senaryo kaydedilmez."""
    project = make_project(db, profile, ProjectStatus.DRAFT)
    gen = FakeGenerator(BANNED, BANNED, BANNED, good())
    with pytest.raises(AppError) as err:
        generate_script(db, clock, project, profile, gen)
    assert err.value.code == "AI_INVALID_OUTPUT"
    assert len(gen.calls) == AI_ATTEMPTS == 3
    db.rollback()
    assert project.status is ProjectStatus.DRAFT
    assert project.scenes == []


def _with_previous_script(db: Session, clock: FakeClock, profile: BrandProfile) -> VideoProject:
    project = make_project(db, profile, ProjectStatus.DRAFT)
    generate_script(db, clock, project, profile, FakeGenerator(good("Önceki", n=5)))
    db.commit()
    return project


@pytest.mark.req("FR-06")
@pytest.mark.parametrize(
    ("response", "code", "calls"),
    [
        (AdapterTimeout("x"), "AI_SERVICE_UNAVAILABLE", 1),
        (RuntimeError("5xx"), "AI_SERVICE_UNAVAILABLE", 1),
        (good(n=2), "AI_INVALID_OUTPUT", 1),  # AC-04.5: 2 sahne
        (good(title=""), "AI_INVALID_OUTPUT", 1),
        (Script("Başlık", (ScriptScene("x" * 301, "g"),) * 3), "AI_INVALID_OUTPUT", 1),
    ],
)
def test_failure_keeps_status_and_previous_script(
    db: Session,
    clock: FakeClock,
    profile: BrandProfile,
    response: Script | Exception,
    code: str,
    calls: int,
) -> None:
    project = _with_previous_script(db, clock, profile)
    gen = FakeGenerator(response)
    with pytest.raises(AppError) as err:
        generate_script(db, clock, project, profile, gen)
    assert err.value.code == code
    assert len(gen.calls) == calls
    db.rollback()
    db.expire_all()
    assert project.status is ProjectStatus.SCRIPT_READY
    assert project.script_title == "Önceki"
    assert len(project.scenes) == 5


@pytest.mark.req("FR-06", "NFR-05")
def test_slow_ai_times_out(db: Session, clock: FakeClock, profile: BrandProfile) -> None:
    project = make_project(db, profile, ProjectStatus.DRAFT)
    release = threading.Event()

    class Slow:
        def generate_script(self, **_: object) -> Script:
            release.wait(5)
            return good()

    with pytest.raises(AppError) as err:
        generate_script(db, clock, project, profile, Slow(), timeout_s=0.05)
    release.set()
    assert err.value.code == "AI_SERVICE_UNAVAILABLE"
    assert project.status is ProjectStatus.DRAFT
