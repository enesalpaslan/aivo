"""NFR-06b, c: süreç zorla sonlandırılıp (SIGKILL) yeniden başlatılır; işlem öncesi/sonrası
kayıt karşılaştırması (T16.1).

Gerçek bir `uvicorn` süreci geçici bir SQLite dosyasıyla başlatılır. Süreç çalışırken
yarıda kalmış işler (RENDERING proje, PUBLISHING yayın, RUNNING seri çalıştırması) ve
tamamlanmış kayıtlar veritabanına yazılır; süreç SIGKILL ile öldürülür, yeni süreç
başlatılır. Beklenen: commit edilmiş kayıtların %100'ü korunur; yalnızca yarıda kalan üç
kayıt NFR-06c'ye göre değişir ve her biri için bir bildirim oluşur.
"""

import os
import signal
import socket
import subprocess
import sys
import time
import urllib.request
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import pytest
from sqlalchemy import create_engine, select
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session

from app.db import Base
from app.enums import (
    ApprovalMode,
    Language,
    NotificationType,
    Platform,
    PostStatus,
    ProjectStatus,
    RenderJobStatus,
    Role,
    SeriesRunStatus,
    SeriesStatus,
    TopicStatus,
    VisualStyle,
    Voice,
)
from app.models import RenderJob, User, VideoProject
from app.models.notification import Notification
from app.models.post import PublishAttempt, ScheduledPost
from app.models.series import Series, SeriesRun, SeriesTopic
from app.models.social_account import SocialAccount
from tests.conftest import TEST_ENCRYPTION_KEY, TEST_SECRET_KEY

pytestmark = pytest.mark.req("NFR-06")
BACKEND = Path(__file__).resolve().parents[2]


def _free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


class Server:
    def __init__(self, tmp: Path, db_url: str) -> None:
        self.port = _free_port()
        self.env = {
            **os.environ,
            "DATABASE_URL": db_url,
            "SECRET_KEY": TEST_SECRET_KEY,
            "ENCRYPTION_KEY": TEST_ENCRYPTION_KEY,
            "MEDIA_DIR": str(tmp / "media"),
            "LOG_DIR": str(tmp / "logs"),
            "TEST_MODE": "false",
            "BACKGROUND_WORKER": "true",
        }
        self.proc: subprocess.Popen[bytes] | None = None

    def start(self) -> None:
        self.proc = subprocess.Popen(  # noqa: S603 — sabit argümanlar, test süreci
            [
                sys.executable,
                "-m",
                "uvicorn",
                "--factory",
                "app.main:create_app",
                "--host",
                "127.0.0.1",
                "--port",
                str(self.port),
            ],
            cwd=BACKEND,
            env=self.env,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        deadline = time.monotonic() + 30
        while time.monotonic() < deadline:
            try:
                url = f"http://127.0.0.1:{self.port}/api/health"
                with urllib.request.urlopen(url, timeout=1) as resp:
                    if resp.status == 200:
                        return
            except OSError:
                time.sleep(0.2)
        raise AssertionError("sunucu 30 sn içinde açılmadı")

    def kill(self) -> None:
        assert self.proc is not None
        self.proc.send_signal(signal.SIGKILL)  # zorla sonlandırma (temizlik kodu çalışmaz)
        self.proc.wait(timeout=10)


def snapshot(engine: Engine) -> dict[str, dict[Any, dict[str, Any]]]:
    """Tablo → birincil anahtar → satır (tüm sütunlar)."""
    out: dict[str, dict[Any, dict[str, Any]]] = {}
    with engine.connect() as conn:
        for table in Base.metadata.sorted_tables:
            pk = [c.name for c in table.primary_key.columns]
            rows = conn.execute(table.select()).mappings().all()
            out[table.name] = {tuple(r[k] for k in pk): dict(r) for r in rows}
    return out


def seed(engine: Engine) -> dict[str, int]:
    """Süreç çalışırken: tamamlanmış kayıtlar + yarıda kalmış üç iş (commit edilmiş)."""
    now = datetime.now(UTC)
    with Session(engine) as s:
        user = User(
            email="elif@kahveci.test", password_hash="x", role=Role.BUSINESS, created_at=now
        )
        s.add(user)
        s.flush()

        def project(status: ProjectStatus) -> VideoProject:
            p = VideoProject(
                user_id=user.id,
                topic="Filtre kahve",
                target_platforms=[Platform.INSTAGRAM_REELS],
                language=Language.TR,
                voice=Voice.TR_FEMALE,
                visual_style=VisualStyle.MINIMAL,
                target_duration=30,
                status=status,
                created_at=now,
                updated_at=now,
            )
            s.add(p)
            s.flush()
            return p

        done = project(ProjectStatus.RENDERED)
        s.add(RenderJob(project_id=done.id, status=RenderJobStatus.SUCCEEDED, started_at=now))
        rendering = project(ProjectStatus.RENDERING)
        s.add(RenderJob(project_id=rendering.id, status=RenderJobStatus.RUNNING, started_at=now))
        account = SocialAccount(
            user_id=user.id,
            platform=Platform.INSTAGRAM_REELS,
            platform_account_id="ig-1",
            handle="@k",
            token_encrypted="v1:x",
            token_expires_at=now + timedelta(days=60),
            created_at=now,
        )
        s.add(account)
        s.flush()

        def post(status: PostStatus, at: datetime) -> ScheduledPost:
            p = ScheduledPost(
                project_id=done.id,
                social_account_id=account.id,
                platform=Platform.INSTAGRAM_REELS,
                account_handle="@k",
                scheduled_at=at,
                caption_text="Kahve",
                status=status,
                attempt_count=1 if status is PostStatus.PUBLISHING else 0,
                created_at=now,
            )
            s.add(p)
            s.flush()
            return p

        post(PostStatus.SCHEDULED, now + timedelta(days=5))
        publishing = post(PostStatus.PUBLISHING, now - timedelta(minutes=1))
        s.add(PublishAttempt(post_id=publishing.id, attempt_no=1, started_at=now))
        series = Series(
            user_id=user.id,
            name="Demleme",
            pillar="Kahve",
            social_account_id=account.id,
            days=["TUE"],
            time="18:00",
            language=Language.TR,
            voice=Voice.TR_FEMALE,
            visual_style=VisualStyle.MINIMAL,
            target_duration=30,
            approval_mode=ApprovalMode.MANUAL_APPROVAL,
            status=SeriesStatus.PAUSED,  # zamanlayıcı yeni çalıştırma açmasın
            created_at=now,
            updated_at=now,
        )
        s.add(series)
        s.flush()
        queued = SeriesTopic(
            series_id=series.id,
            text="Soğuk demleme",
            position=0,
            status=TopicStatus.QUEUED,
            created_at=now,
        )
        taken = SeriesTopic(
            series_id=series.id,
            text="V60 ile kahve",
            position=0,
            status=TopicStatus.IN_PROGRESS,
            created_at=now,
        )
        s.add_all([queued, taken])
        s.flush()
        run = SeriesRun(
            series_id=series.id,
            slot_at=now + timedelta(days=1),
            topic_id=taken.id,
            status=SeriesRunStatus.RUNNING,
            created_at=now,
        )
        s.add(run)
        s.commit()
        return {
            "user": user.id,
            "rendering": rendering.id,
            "publishing": publishing.id,
            "run": run.id,
            "taken": taken.id,
            "queued": queued.id,
        }


@pytest.mark.skipif(sys.platform == "win32", reason="SIGKILL yalnızca POSIX")
def test_kill_and_restart_preserves_committed_and_recovers_interrupted(tmp_path: Path) -> None:
    db_url = f"sqlite:///{tmp_path / 'aivo.db'}"
    engine = create_engine(db_url)
    Base.metadata.create_all(engine)
    server = Server(tmp_path, db_url)
    server.start()
    try:
        ids = seed(engine)
        server.kill()
        before = snapshot(engine)
        server.start()
    finally:
        if server.proc and server.proc.poll() is None:
            server.kill()
    after = snapshot(engine)

    # (b) commit edilmiş kayıtların %100'ü korunur: hiçbir satır silinmez
    for table, rows in before.items():
        assert set(rows) <= set(after[table]), table

    changed = {(t, k) for t in before for k in before[t] if before[t][k] != after[t][k]}
    required = {
        ("video_projects", (ids["rendering"],)),
        ("render_jobs", (2,)),
        ("scheduled_posts", (ids["publishing"],)),
        ("publish_attempts", (1,)),
        ("series_runs", (ids["run"],)),
        ("series_topics", (ids["taken"],)),
    }
    # Başa dönen konu için öteki QUEUED konunun sırası kayabilir; başka hiçbir satır değişmez.
    assert required <= changed <= required | {("series_topics", (ids["queued"],))}

    # (c) yarıda kalanların yeni durumu
    with Session(engine) as s:
        assert s.get_one(VideoProject, ids["rendering"]).status is ProjectStatus.RENDER_FAILED
        job = s.scalars(select(RenderJob).where(RenderJob.project_id == ids["rendering"])).one()
        assert (job.status, job.error) == (RenderJobStatus.FAILED, "INTERRUPTED")
        post = s.get_one(ScheduledPost, ids["publishing"])
        assert post.status is PostStatus.FAILED
        attempt = s.scalars(select(PublishAttempt)).one()
        assert attempt.error_code == "INTERRUPTED"
        run = s.get_one(SeriesRun, ids["run"])
        assert (run.status, run.reason) == (SeriesRunStatus.SKIPPED, "INTERRUPTED")
        topics = s.scalars(
            select(SeriesTopic)
            .where(SeriesTopic.status == TopicStatus.QUEUED)
            .order_by(SeriesTopic.position)
        ).all()
        assert [t.id for t in topics] == [ids["taken"], ids["queued"]]  # konu kuyruğun başında
        notes = sorted(
            (n.type, n.related_id)
            for n in s.scalars(select(Notification).where(Notification.user_id == ids["user"]))
        )
    new_notes = set(after["notifications"]) - set(before["notifications"])
    assert len(new_notes) == 3
    assert notes == sorted(
        [
            (NotificationType.RENDER_FAILED, ids["rendering"]),
            (NotificationType.POST_FAILED, ids["publishing"]),
            (NotificationType.SERIES_RUN_SKIPPED, 1),
        ]
    )
