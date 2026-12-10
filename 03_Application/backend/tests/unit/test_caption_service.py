"""T7.2 — Açıklama servisi (FR-09, BR-07, BR-13)."""

from collections.abc import Iterator
from datetime import UTC, datetime

import pytest
from sqlalchemy.orm import Session

from app.adapters.base import AdapterUnavailable, Caption, Script
from app.config import PlatformProfile
from app.enums import Language, Platform, ProjectStatus, Role, Sector, Tone, VisualStyle, Voice
from app.errors import AppError
from app.models import BrandProfile, Scene, User, VideoProject
from app.services.captions import generate_captions, save_caption

T0 = datetime(2026, 12, 11, 9, 0, tzinfo=UTC)
PROFILES = {
    Platform.YOUTUBE_SHORTS: PlatformProfile(15, 60, 100, 30),
    Platform.TIKTOK: PlatformProfile(15, 180, 2200, 30),
    Platform.INSTAGRAM_REELS: PlatformProfile(15, 90, 2200, 30),
}
GOOD = Caption("Kış menümüz hazır", ("#kahve", "#ModaKahve"))
BANNED = Caption("En ucuz kahve", ("#kahve",))


class FakeCaptions:
    def __init__(self, *responses: Caption | Exception) -> None:
        self.responses: Iterator[Caption | Exception] = iter(responses)
        self.calls: list[dict[str, object]] = []

    def generate_caption(self, **kwargs: object) -> Caption:
        self.calls.append(kwargs)
        item = next(self.responses)
        if isinstance(item, Exception):
            raise item
        return item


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


def make_project(
    db: Session,
    profile: BrandProfile,
    status: ProjectStatus = ProjectStatus.SCRIPT_READY,
    platforms: tuple[Platform, ...] = (Platform.YOUTUBE_SHORTS, Platform.TIKTOK),
) -> VideoProject:
    p = VideoProject(
        user_id=profile.user_id,
        topic="Tarçınlı latte",
        target_platforms=list(platforms),
        language=Language.TR,
        voice=Voice.TR_FEMALE,
        visual_style=VisualStyle.MINIMAL,
        target_duration=30,
        status=status,
        script_title="Tarçınlı latte zamanı",
        created_at=T0,
        updated_at=T0,
    )
    p.scenes = [
        Scene(position=i, narration=f"Anlatım {i}", visual_description="g") for i in (1, 2, 3)
    ]
    db.add(p)
    db.commit()
    return p


def stored(project: VideoProject) -> dict[str, tuple[str, list[str]]]:
    return {c.platform: (c.text, list(c.hashtags)) for c in project.captions}


# --- üretim (FR-09a) ---


@pytest.mark.req("FR-09")
@pytest.mark.parametrize("status", [ProjectStatus.SCRIPT_READY, ProjectStatus.RENDERED])
def test_generate_for_each_platform(
    db: Session, profile: BrandProfile, status: ProjectStatus
) -> None:
    project = make_project(db, profile, status)
    gen = FakeCaptions(GOOD, Caption("  TikTok metni ", (" #kahve ",)))
    generate_captions(db, project, profile, gen, PROFILES)
    assert stored(project) == {
        Platform.YOUTUBE_SHORTS: ("Kış menümüz hazır", ["#kahve", "#ModaKahve"]),
        Platform.TIKTOK: ("TikTok metni", ["#kahve"]),
    }
    assert [c["platform"] for c in gen.calls] == [Platform.YOUTUBE_SHORTS, Platform.TIKTOK]
    script = gen.calls[0]["script"]
    assert isinstance(script, Script)
    assert script.title == "Tarçınlı latte zamanı"
    assert [s.narration for s in script.scenes] == ["Anlatım 1", "Anlatım 2", "Anlatım 3"]
    assert gen.calls[0]["brand"].business_name == "Moda Kahve"  # type: ignore[attr-defined]
    assert project.updated_at == T0  # senaryo/video sürümü değişmez


@pytest.mark.req("FR-09")
@pytest.mark.parametrize(
    "status", [ProjectStatus.DRAFT, ProjectStatus.RENDERING, ProjectStatus.RENDER_FAILED]
)
def test_generate_rejected_states(
    db: Session, profile: BrandProfile, status: ProjectStatus
) -> None:
    project = make_project(db, profile, status)
    gen = FakeCaptions()
    with pytest.raises(AppError) as err:
        generate_captions(db, project, profile, gen, PROFILES)
    assert err.value.code == "PROJECT_STATE_INVALID"
    assert gen.calls == []


@pytest.mark.req("FR-09")
def test_generate_replaces_previous(db: Session, profile: BrandProfile) -> None:
    project = make_project(db, profile, platforms=(Platform.TIKTOK,))
    generate_captions(db, project, profile, FakeCaptions(GOOD), PROFILES)
    generate_captions(db, project, profile, FakeCaptions(Caption("Yeni", ())), PROFILES)
    db.commit()
    assert stored(project) == {Platform.TIKTOK: ("Yeni", [])}
    assert len(project.captions) == 1


@pytest.mark.req("FR-09")
def test_ai_error_on_second_platform_changes_nothing(db: Session, profile: BrandProfile) -> None:
    project = make_project(db, profile)
    generate_captions(db, project, profile, FakeCaptions(GOOD, GOOD), PROFILES)
    db.commit()
    before = stored(project)
    with pytest.raises(AppError) as err:
        generate_captions(
            db,
            project,
            profile,
            FakeCaptions(Caption("Yeni", ()), AdapterUnavailable("5xx")),
            PROFILES,
        )
    assert err.value.code == "AI_SERVICE_UNAVAILABLE"
    assert stored(project) == before


@pytest.mark.req("FR-09", "BR-07")
@pytest.mark.parametrize(
    "bad",
    [
        Caption("", ("#kahve",)),
        Caption("metin", ("#",)),
        Caption("metin", ("#kahve", "#Kahve")),
        Caption("a" * 101, ()),  # YouTube 100
    ],
)
def test_invalid_ai_output(db: Session, profile: BrandProfile, bad: Caption) -> None:
    project = make_project(db, profile, platforms=(Platform.YOUTUBE_SHORTS,))
    gen = FakeCaptions(bad, GOOD)
    with pytest.raises(AppError) as err:
        generate_captions(db, project, profile, gen, PROFILES)
    assert err.value.code == "AI_INVALID_OUTPUT"
    assert len(gen.calls) == 1  # yapısal hata tekrar edilmez
    assert project.captions == []


@pytest.mark.req("FR-09", "BR-13")
@pytest.mark.parametrize(("banned_count", "ok"), [(1, True), (2, True), (3, False)])
def test_banned_word_retries(
    db: Session, profile: BrandProfile, banned_count: int, ok: bool
) -> None:
    project = make_project(db, profile, platforms=(Platform.TIKTOK,))
    gen = FakeCaptions(*([BANNED] * banned_count), GOOD)
    if ok:
        generate_captions(db, project, profile, gen, PROFILES)
        assert stored(project)[Platform.TIKTOK][0] == GOOD.text
    else:
        with pytest.raises(AppError) as err:
            generate_captions(db, project, profile, gen, PROFILES)
        assert err.value.code == "AI_INVALID_OUTPUT"
    assert len(gen.calls) == min(banned_count + 1, 3)


@pytest.mark.req("FR-09", "BR-13")
def test_banned_word_in_ai_hashtag_retries(db: Session, profile: BrandProfile) -> None:
    project = make_project(db, profile, platforms=(Platform.TIKTOK,))
    gen = FakeCaptions(Caption("Kahve", ("#ucuzkahve",)), GOOD)
    generate_captions(db, project, profile, gen, PROFILES)
    assert len(gen.calls) == 2


# --- kaydetme (FR-09b) ---


def save(
    db: Session,
    profile: BrandProfile,
    project: VideoProject,
    platform: str,
    text: object,
    tags: object,
) -> None:
    save_caption(db, project, profile, platform, text, tags, PROFILES)


@pytest.mark.req("FR-09")
def test_save_and_update(db: Session, profile: BrandProfile) -> None:
    project = make_project(db, profile)
    save(db, profile, project, "TIKTOK", "  Kış menümüz  ", [" #kahve", "#çay "])
    save(db, profile, project, "YOUTUBE_SHORTS", "Kısa", [])
    save(db, profile, project, "TIKTOK", "Güncel", ["#kahve"])
    db.commit()
    assert stored(project) == {
        Platform.TIKTOK: ("Güncel", ["#kahve"]),
        Platform.YOUTUBE_SHORTS: ("Kısa", []),
    }


@pytest.mark.req("FR-09")
@pytest.mark.parametrize("platform", ["INSTAGRAM_REELS", "FACEBOOK", "tiktok", ""])
def test_save_platform_must_be_targeted(db: Session, profile: BrandProfile, platform: str) -> None:
    project = make_project(db, profile)
    with pytest.raises(AppError) as err:
        save(db, profile, project, platform, "metin", [])
    assert (err.value.code, err.value.fields) == (
        "VALIDATION_ERROR",
        {"platform": "VALIDATION_ERROR"},
    )


@pytest.mark.req("FR-09")
@pytest.mark.parametrize(
    "status", [ProjectStatus.DRAFT, ProjectStatus.RENDERING, ProjectStatus.RENDER_FAILED]
)
def test_save_rejected_states(db: Session, profile: BrandProfile, status: ProjectStatus) -> None:
    project = make_project(db, profile, status)
    with pytest.raises(AppError) as err:
        save(db, profile, project, "TIKTOK", "metin", [])
    assert err.value.code == "PROJECT_STATE_INVALID"


@pytest.mark.req("FR-09", "BR-07")
@pytest.mark.parametrize(
    ("platform", "text", "tags", "fields"),
    [
        ("YOUTUBE_SHORTS", "a" * 101, [], {"text": "CAPTION_INVALID"}),
        ("YOUTUBE_SHORTS", "a" * 100, [], {}),
        ("TIKTOK", "metin", ["#Kahve", "#kahve"], {"hashtags.1": "CAPTION_INVALID"}),
        ("TIKTOK", "   ", [], {"text": "CAPTION_INVALID"}),
        ("TIKTOK", None, None, {"text": "CAPTION_INVALID", "hashtags": "CAPTION_INVALID"}),
        ("TIKTOK", "metin", ["#a", 5], {"hashtags.1": "CAPTION_INVALID"}),
    ],
)
def test_save_br07(
    db: Session,
    profile: BrandProfile,
    platform: str,
    text: object,
    tags: object,
    fields: dict[str, str],
) -> None:
    project = make_project(db, profile)
    if not fields:
        save(db, profile, project, platform, text, tags)
        return
    with pytest.raises(AppError) as err:
        save(db, profile, project, platform, text, tags)
    assert (err.value.code, err.value.fields) == ("CAPTION_INVALID", fields)
    assert project.captions == []


@pytest.mark.req("FR-09", "BR-13")
def test_save_banned_words(db: Session, profile: BrandProfile) -> None:
    project = make_project(db, profile)
    with pytest.raises(AppError) as err:
        save(db, profile, project, "TIKTOK", "En UCUZA kahve", ["#kahve", "#ucuzluk"])
    assert err.value.code == "BRAND_WORD_VIOLATION"
    assert err.value.fields == {
        "text": "BRAND_WORD_VIOLATION",
        "hashtags.1": "BRAND_WORD_VIOLATION",
    }
    save(db, profile, project, "TIKTOK", "kucuz bir fincan", ["#kahve"])  # kelime başı değil


@pytest.mark.req("FR-09", "BR-07", "BR-13")
def test_save_br07_checked_before_br13(db: Session, profile: BrandProfile) -> None:
    project = make_project(db, profile)
    with pytest.raises(AppError) as err:
        save(db, profile, project, "YOUTUBE_SHORTS", "ucuz " + "a" * 100, [])
    assert err.value.code == "CAPTION_INVALID"
