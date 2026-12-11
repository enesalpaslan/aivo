"""NFR-08 zamanlayıcı zamanlılığı ölçümü (T16.8).

Referans verisi (SRS 2.6) üzerinde, gerçek saatle çalışan sunucunun zamanlayıcısı ölçülür:
(a) 20 planlı yayın (her biri ayrı referans hesabında): ilk yükleme denemesinin başlangıcı −
planlanan zaman ≤ 2 dk; (b) 10 slot (10 ayrı ACTIVE seri): çalıştırmanın başlangıcı − BR-16
üretim zamanı (slot − 24 sa) ≤ 2 dk. Hedef %100. Çalıştırma: `tools/perf/run_scheduler_timeliness.sh`.

    python scheduler_timeliness.py prepare <lead_saniye>   # sunucu başlamadan önce
    python scheduler_timeliness.py measure <rapor.md>      # hedefler + 2,5 dk geçince
"""

# ruff: noqa: E501 — rapor şablonu satırları tek satırda okunur kalsın

import json
import os
import platform
import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "03_Application" / "backend"))

from sqlalchemy import select

from app.clock import ISTANBUL
from app.config import get_settings
from app.db import create_db_engine, make_session_factory, session_scope
from app.models.post import PublishAttempt, ScheduledPost
from app.models.project import VideoProject
from app.models.series import Series, SeriesRun
from app.rules.slots import production_time

POSTS = 20
SLOTS = 10
LIMIT = timedelta(minutes=2)
TARGETS = Path(os.environ.get("TIMELINESS_TARGETS", "/tmp/aivo_timeliness.json"))  # noqa: S108
WEEKDAYS = ("MON", "TUE", "WED", "THU", "FRI", "SAT", "SUN")


def _next_minute(at: datetime, plus: timedelta) -> datetime:
    t = at + plus
    return (t + timedelta(minutes=1)).replace(second=0, microsecond=0)


def prepare(lead_s: str) -> int:
    """Hedef zamanları şimdi + lead sonrasına koyar; video dosyalarını oluşturur."""
    settings = get_settings()
    engine = create_db_engine(settings.database_url)
    now = datetime.now(UTC)
    first = _next_minute(now, timedelta(seconds=int(lead_s)))
    targets: dict[str, list] = {"posts": [], "runs": []}
    with session_scope(make_session_factory(engine)) as s:
        posts = s.scalars(
            select(ScheduledPost).order_by(
                ScheduledPost.social_account_id, ScheduledPost.scheduled_at
            )
        ).all()
        chosen: dict[int, ScheduledPost] = {}
        for p in posts:  # her hesabın ilk yayını (BR-06 için hesap başına tek yayın)
            chosen.setdefault(p.social_account_id or 0, p)
        for k, post in enumerate(list(chosen.values())[:POSTS]):
            post.scheduled_at = first + timedelta(minutes=k % 2)  # iki dakikaya yayılır
            project = s.get_one(VideoProject, post.project_id)
            video = settings.media_dir / (project.video_path or "")
            video.parent.mkdir(parents=True, exist_ok=True)
            video.write_bytes(b"mp4")
            targets["posts"].append([post.id, post.scheduled_at.isoformat()])
        active = s.scalars(
            select(Series).where(Series.status == "ACTIVE").order_by(Series.id)
        ).all()
        for k, series in enumerate(active[:SLOTS]):
            prod = first + timedelta(minutes=k % 2)
            slot_local = (prod + timedelta(hours=24)).astimezone(ISTANBUL)
            series.days = [WEEKDAYS[slot_local.weekday()]]
            series.time = slot_local.strftime("%H:%M")
            series.activated_at = now
            targets["runs"].append([series.id, prod.isoformat()])
    engine.dispose()
    TARGETS.write_text(json.dumps(targets), encoding="utf-8")
    print(
        f"Hedefler: {first.isoformat()} ve +1 dk; {len(targets['posts'])} yayın, {len(targets['runs'])} slot"
    )
    return 0


def _rows(kind: str, items: list, lookup) -> tuple[list[str], int]:
    lines, ok = [], 0
    for ident, target_iso in items:
        target = datetime.fromisoformat(target_iso)
        started = lookup(ident, target)
        if started is None:
            lines.append(
                f"| {kind} {ident} | {target.astimezone(ISTANBUL):%H:%M:%S} | — | başlamadı | Kaldı |"
            )
            continue
        delay = (started.replace(tzinfo=UTC) - target).total_seconds()
        good = 0 <= delay <= LIMIT.total_seconds()
        ok += good
        lines.append(
            f"| {kind} {ident} | {target.astimezone(ISTANBUL):%H:%M:%S} | {started.replace(tzinfo=UTC).astimezone(ISTANBUL):%H:%M:%S} | {delay:.1f} | {'Geçti' if good else 'Kaldı'} |"
        )
    return lines, ok


def measure(report: str) -> int:
    targets = json.loads(TARGETS.read_text(encoding="utf-8"))
    settings = get_settings()
    engine = create_db_engine(settings.database_url)
    with session_scope(make_session_factory(engine)) as s:

        def first_attempt(post_id: int, _t: datetime) -> datetime | None:
            return s.scalar(
                select(PublishAttempt.started_at).where(
                    PublishAttempt.post_id == post_id, PublishAttempt.attempt_no == 1
                )
            )

        def run_start(series_id: int, prod: datetime) -> datetime | None:
            runs = s.scalars(select(SeriesRun).where(SeriesRun.series_id == series_id)).all()
            match = [r for r in runs if production_time(r.slot_at.replace(tzinfo=UTC)) == prod]
            return match[0].created_at if match else None

        post_lines, post_ok = _rows("Yayın", targets["posts"], first_attempt)
        run_lines, run_ok = _rows("Seri", targets["runs"], run_start)
        statuses = sorted(
            {
                str(st)
                for st in s.scalars(
                    select(ScheduledPost.status).where(
                        ScheduledPost.id.in_([p[0] for p in targets["posts"]])
                    )
                )
            }
        )
    engine.dispose()
    n_posts, n_runs = len(targets["posts"]), len(targets["runs"])
    passed = post_ok == n_posts >= POSTS and run_ok == n_runs >= SLOTS
    head = "| Kayıt | Hedef zaman | Başlangıç | Gecikme (sn) | Sonuç |\n|---|---|---|---|---|"
    text = f"""# NFR-08 — Zamanlayıcı zamanlılığı

- **Tarih:** {datetime.now(ZoneInfo("Europe/Istanbul")).strftime("%d.%m.%Y %H:%M")} · **Görev:** T16.8 · **Sonuç:** {"Geçti" if passed else "Kaldı"} (yayın {post_ok}/{n_posts}, seri {run_ok}/{n_runs} ≤ 2 dk)
- **Hedef (SRS NFR-08):** (a) ≥ 20 planlı yayının her birinin ilk yükleme denemesi planlanan zamandan en geç 2 dk sonra başlamalı; (b) ≥ 10 slotun her birinde seri çalıştırması BR-16 üretim zamanından (slot − 24 sa) en geç 2 dk sonra başlamalı; %100.
- **Yöntem:** Referans verisi (50 işletme, 1.000 proje, 100 seri, 2.000 planlı yayın) kurulur; 20 hesabın birer yayını ve 10 ACTIVE serinin slotu, sunucu başladıktan sonraki iki ardışık tam dakikaya alınır (her yayın ayrı hesapta → BR-06). Sunucu gerçek saatle çalışır (test modu kapalı; zamanlayıcı tick aralığı 30 sn). Ölçüm: `publish_attempts.started_at` (deneme 1) − `scheduled_at`; `series_runs.created_at` − üretim zamanı. Yayınlar sandbox platforma yüklenir (gecikme enjeksiyonu kapalı); son yayın durumları: {", ".join(statuses)}.
- **Ortam (SRS 2.6):** {platform.system()} {platform.release()}, {os.cpu_count()} çekirdek; Python {platform.python_version()}; uvicorn tek süreç + arka plan iş kuyruğu + SQLite aynı makinede.

## (a) Planlı yayınlar

{head}
{chr(10).join(post_lines)}

## (b) Seri slotları

{head}
{chr(10).join(run_lines)}

Yeniden üretmek için: `tools/perf/run_scheduler_timeliness.sh` (≈ 6 dk).
"""
    Path(report).write_text(text, encoding="utf-8")
    print(text)
    return 0 if passed else 1


if __name__ == "__main__":
    command, arg = sys.argv[1], sys.argv[2]
    sys.exit(prepare(arg) if command == "prepare" else measure(arg))
