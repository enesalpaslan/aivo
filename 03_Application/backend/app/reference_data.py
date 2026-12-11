"""SRS 2.6 referans test verisi: 50 işletme, 1.000 proje, 100 seri, 2.000 planlı yayın.

Performans (NFR-01, NFR-02) ve zamanlayıcı (NFR-08) ölçümleri bu veriyle yapılır
(`tools/seed_reference.py`). Veri kurgusaldır ve deterministiktir (aynı saatte aynı veri);
iş kurallarına uyar: BR-05 penceresi, BR-06 (aynı hesapta ≥ 60 dk), BR-14 (aktif seri
sınırı), sahiplik tutarlılığı. Tüm işletmeler Pro plandadır; render işleri geçmiş aylardadır
(bu ayın kotası boş). Var olan referans verisi değiştirilmez.
"""

from dataclasses import dataclass
from datetime import datetime, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.adapters.sandbox.publisher import TOKEN_PREFIX
from app.clock import Clock
from app.enums import (
    ApprovalMode,
    Language,
    Plan,
    Platform,
    PostStatus,
    ProjectStatus,
    RenderJobStatus,
    Role,
    Sector,
    SeriesStatus,
    TopicStatus,
    UserStatus,
    VisualStyle,
    Voice,
)
from app.models.brand_profile import BrandProfile
from app.models.post import ScheduledPost
from app.models.project import Scene, VideoProject
from app.models.render_job import RenderJob
from app.models.series import Series, SeriesTopic
from app.models.social_account import SocialAccount
from app.models.user import User
from app.security import BCRYPT_COST, TokenCipher, hash_password

EMAIL_DOMAIN = "referans.test"
TOPICS_PER_SERIES = 5
POST_GAP = timedelta(hours=12)  # BR-06'nın çok üstünde; 40 yayın ≈ 20 gün (BR-05)
FIRST_POST_AFTER = timedelta(days=1)
SECTORS = tuple(Sector)  # D-005: yalnızca FR-15a listesindeki değerler


@dataclass(frozen=True)
class ReferenceSize:
    businesses: int
    projects: int
    series: int
    posts: int

    def per_business(self) -> tuple[int, int, int]:
        n = self.businesses
        if any(total % n for total in (self.projects, self.series, self.posts)):
            raise ValueError("proje/seri/yayın sayıları işletme sayısına tam bölünmeli")
        return self.projects // n, self.series // n, self.posts // n


REFERENCE = ReferenceSize(businesses=50, projects=1000, series=100, posts=2000)


def reference_email(i: int) -> str:
    return f"isletme{i:02d}@{EMAIL_DOMAIN}"


def _minute(at: datetime) -> datetime:
    return at.replace(second=0, microsecond=0)


def _business(
    session: Session,
    now: datetime,
    i: int,
    password_hash: str,
    size: tuple[int, int, int],
    cipher: TokenCipher,
) -> None:
    projects_n, series_n, posts_n = size
    user = User(
        email=reference_email(i),
        password_hash=password_hash,
        role=Role.BUSINESS,
        plan=Plan.PRO,
        status=UserStatus.ACTIVE,
        created_at=now,
    )
    session.add(user)
    session.flush()
    session.add(
        BrandProfile(
            user_id=user.id,
            business_name=f"Referans İşletme {i:02d}",
            sector=SECTORS[i % len(SECTORS)],
            audience="Mahalledeki düzenli müşteriler",
            tone="FRIENDLY",
            cta="Bizi ziyaret edin",
            banned_words=["ucuz"],
            created_at=now,
            updated_at=now,
        )
    )
    account = SocialAccount(
        user_id=user.id,
        platform=Platform.INSTAGRAM_REELS,
        platform_account_id=f"ref-ig-{i:02d}",
        handle=f"@referans{i:02d}",
        token_encrypted=cipher.encrypt(f"{TOKEN_PREFIX}referans-{i:02d}"),  # sandbox belirteci
        token_expires_at=now + timedelta(days=60),
        created_at=now,
    )
    session.add(account)
    projects = []
    for p in range(projects_n):
        project = VideoProject(
            user_id=user.id,
            topic=f"Referans konu {i:02d}-{p:03d}",
            target_platforms=[Platform.INSTAGRAM_REELS],
            language=Language.TR,
            voice=Voice.TR_FEMALE,
            visual_style=VisualStyle.MINIMAL,
            target_duration=30,
            status=ProjectStatus.RENDERED,
            script_title=f"Referans başlık {i:02d}-{p:03d}",
            video_path=f"videos/referans/{i:02d}-{p:03d}.mp4",
            video_duration=30.0,
            created_at=now - timedelta(days=60),
            updated_at=now - timedelta(days=60),
        )
        project.scenes = [
            Scene(position=s, narration=f"Sahne {s} anlatımı", visual_description=f"Görsel {s}")
            for s in range(1, 4)
        ]
        project.render_jobs = [
            RenderJob(
                status=RenderJobStatus.SUCCEEDED,
                started_at=now - timedelta(days=60),
                finished_at=now - timedelta(days=60),
            )
        ]
        projects.append(project)
    session.add_all(projects)
    session.flush()
    first = _minute(now + FIRST_POST_AFTER)
    session.add_all(
        ScheduledPost(
            project_id=projects[k % projects_n].id,
            social_account_id=account.id,
            platform=Platform.INSTAGRAM_REELS,
            account_handle=account.handle,
            scheduled_at=first + k * POST_GAP,
            caption_text=f"Referans yayın {i:02d}-{k:03d} #referans",
            status=PostStatus.SCHEDULED,
            attempt_count=0,
            created_at=now,
        )
        for k in range(posts_n)
    )
    for s in range(series_n):
        series = Series(
            user_id=user.id,
            name=f"Referans seri {i:02d}-{s}",
            pillar="Mahalle işletmesi ipuçları",
            social_account_id=account.id,
            days=["TUE", "FRI"],
            time=f"{7 + s:02d}:30",  # yayınlarla (tam saat) çakışmaz
            language=Language.TR,
            voice=Voice.TR_FEMALE,
            visual_style=VisualStyle.MINIMAL,
            target_duration=30,
            approval_mode=ApprovalMode.MANUAL_APPROVAL,
            # BR-14: Pro'da en çok 5 aktif; ilk seri aktif, diğerleri duraklatılmış
            status=SeriesStatus.ACTIVE if s == 0 else SeriesStatus.PAUSED,
            activated_at=now if s == 0 else None,
            created_at=now,
            updated_at=now,
        )
        session.add(series)
        session.flush()
        session.add_all(
            SeriesTopic(
                series_id=series.id,
                text=f"Referans seri konusu {i:02d}-{s}-{t}",
                position=t,
                status=TopicStatus.QUEUED,
                created_at=now,
            )
            for t in range(TOPICS_PER_SERIES)
        )


def seed_reference(
    session: Session,
    clock: Clock,
    size: ReferenceSize = REFERENCE,
    *,
    password: str,
    cipher: TokenCipher,
    rounds: int = BCRYPT_COST,
) -> list[str]:
    """Referans verisini kurar; zaten varsa dokunmaz. Parola içermeyen bir rapor döner."""
    per_business = size.per_business()
    if session.scalar(select(User.id).where(User.email == reference_email(1))) is not None:
        return ["referans verisi zaten var; değişiklik yapılmadı"]
    now = clock.now()
    password_hash = hash_password(password, rounds=rounds)  # aynı parola: tek özet yeterli
    for i in range(1, size.businesses + 1):
        _business(session, now, i, password_hash, per_business, cipher)
    session.flush()
    return [
        f"{size.businesses} işletme",
        f"{size.projects} proje",
        f"{size.series} seri",
        f"{size.posts} planlı yayın",
    ]
