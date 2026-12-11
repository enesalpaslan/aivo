"""NFR-02 render süresi ölçümü (T16.7).

Çalışan bir AIVO sunucusuna (mock adaptörler, gerçek FFmpeg) karşı: 6 sahneli, ≈ 60 sn'lik
videoyu 10 kez art arda render eder. Süre, render işinin başlangıç ve bitiş zaman damgalarından
(RenderJob.started_at → finished_at; proje aynı anda RENDERED olur) okunur. Hedef: 10 ölçümün
en az 9'u ≤ 120 sn. Çalıştırma: `tools/perf/run_render_benchmark.sh`.

    python render_benchmark.py <base_url> <sqlite_db> <rapor.md> <e-posta> <parola>
"""

# ruff: noqa: E501 — rapor şablonu satırları tek satırda okunur kalsın

import json
import os
import platform
import sqlite3
import subprocess
import sys
import time
import urllib.request
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

RUNS = 10
LIMIT_S = 120.0
REQUIRED = 9
WORDS = 25  # mock TTS: kelime başına 0,4 sn → sahne başına 10 sn, 6 sahne ≈ 60 sn
POLL_S = 0.5
GIVE_UP_S = 600


def _call(base: str, method: str, path: str, body: object = None, token: str = "") -> object:
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(base + path, data=data, method=method)  # noqa: S310 — yerel
    req.add_header("Content-Type", "application/json")
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    with urllib.request.urlopen(req, timeout=30) as resp:  # noqa: S310 — yerel
        raw = resp.read()
    return json.loads(raw) if raw else None


def _script_text() -> str:
    """FR-06e: her paragraf bir sahne; 6 paragraf × 25 kelime."""
    return "\n\n".join(" ".join(["kahve"] * WORDS) for _ in range(6))


def _machine() -> str:
    mem = ""
    if sys.platform == "darwin":
        out = subprocess.run(
            ["/usr/sbin/sysctl", "-n", "hw.memsize"], capture_output=True, text=True, check=False
        )
        mem = f", {int(out.stdout.strip()) // 2**30} GB RAM" if out.stdout.strip() else ""
    return f"{platform.system()} {platform.release()}, {os.cpu_count()} çekirdek{mem}"


def _ffmpeg() -> str:
    out = subprocess.run(["ffmpeg", "-version"], capture_output=True, text=True, check=False)  # noqa: S607
    return out.stdout.splitlines()[0] if out.stdout else "bilinmiyor"


def _job_seconds(db: str, project_id: int) -> tuple[float, str]:
    with sqlite3.connect(db) as conn:
        started, finished, status = conn.execute(
            "SELECT started_at, finished_at, status FROM render_jobs WHERE project_id = ? ORDER BY id DESC LIMIT 1",
            (project_id,),
        ).fetchone()
    t0 = datetime.fromisoformat(started)
    t1 = datetime.fromisoformat(finished)
    return (t1 - t0).total_seconds(), status


def main(base: str, db: str, report: str, email: str, password: str) -> int:
    token = _call(base, "POST", "/api/auth/login", {"email": email, "password": password})["token"]  # type: ignore[index]
    rows = []
    for n in range(1, RUNS + 1):
        project = _call(
            base,
            "POST",
            "/api/projects",
            {
                "topic": f"Render ölçümü {n}",
                "target_platforms": ["YOUTUBE_SHORTS"],
                "language": "TR",
                "voice": "TR_FEMALE",
                "visual_style": "MINIMAL",
                "target_duration": 60,
            },
            token,
        )
        pid = project["id"]  # type: ignore[index]
        _call(
            base,
            "POST",
            f"/api/projects/{pid}/script/manual",
            {"title": f"Ölçüm {n}", "text": _script_text()},
            token,
        )
        wall0 = time.monotonic()
        _call(base, "POST", f"/api/projects/{pid}/render", None, token)
        while True:
            detail = _call(base, "GET", f"/api/projects/{pid}", None, token)
            if detail["status"] in {"RENDERED", "RENDER_FAILED"}:  # type: ignore[index]
                break
            if time.monotonic() - wall0 > GIVE_UP_S:
                detail = {"status": "ZAMAN_AŞIMI", "video_duration": None}
                break
            time.sleep(POLL_S)
        wall = time.monotonic() - wall0
        seconds, _job_status = (
            _job_seconds(db, pid) if detail["status"] != "ZAMAN_AŞIMI" else (wall, "-")
        )  # type: ignore[index]
        ok = detail["status"] == "RENDERED" and seconds <= LIMIT_S  # type: ignore[index]
        rows.append((n, detail["status"], detail.get("video_duration"), seconds, wall, ok))  # type: ignore[union-attr]
        print(
            f"{n:2d}. {detail['status']} video {detail.get('video_duration')} sn, render {seconds:.1f} sn",
            flush=True,
        )  # type: ignore[index,union-attr]
    passed = sum(1 for r in rows if r[5])
    ok_all = passed >= REQUIRED
    durations = sorted(r[3] for r in rows)
    lines = "\n".join(
        f"| {n} | {status} | {vd if vd is not None else '—'} | {sec:.1f} | {w:.1f} | {'≤ 120 sn' if ok else 'aştı'} |"
        for n, status, vd, sec, w, ok in rows
    )
    text = f"""# NFR-02 — Render süresi

- **Tarih:** {datetime.now(ZoneInfo("Europe/Istanbul")).strftime("%d.%m.%Y %H:%M")} · **Görev:** T16.7 · **Sonuç:** {"Geçti" if ok_all else "Kaldı"} ({passed}/{RUNS} ölçüm ≤ {LIMIT_S:.0f} sn; gereken ≥ {REQUIRED})
- **Hedef (SRS NFR-02):** mock adaptörlerle 6 sahneli, ≈ 60 sn'lik videonun render süresi (render işinin başlamasından proje RENDERED olana kadar) ardışık 10 ölçümün en az 9'unda ≤ 120 sn.
- **Yöntem:** Çalışan sunucuya HTTP ile her ölçümde yeni proje (YouTube Shorts, hedef 60 sn) + elle 6 sahneli senaryo (sahne başına 25 kelime → mock TTS 10 sn) + `POST /render`; arka plan iş kuyruğu render'ı gerçek FFmpeg ile yapar. Süre, `render_jobs.started_at` → `finished_at` farkıdır (proje aynı işlemde RENDERED olur). "Duvar saati" sütunu istemcinin isteği gönderip RENDERED'ı gördüğü ana kadar geçen süredir (0,5 sn yoklama aralığı dahil).
- **Ortam (SRS 2.6):** {_machine()}; Python {platform.python_version()}; {_ffmpeg()}; uvicorn tek süreç + arka plan iş kuyruğu + SQLite aynı makinede; mock TTS/görsel, gecikme enjeksiyonu kapalı.

| # | Durum | Video süresi (sn) | Render süresi (sn) | Duvar saati (sn) | Sonuç |
|---|---|---|---|---|---|
{lines}

Özet: en kısa {durations[0]:.1f} sn, medyan {durations[len(durations) // 2]:.1f} sn, en uzun {durations[-1]:.1f} sn.

Yeniden üretmek için: `tools/perf/run_render_benchmark.sh`.
"""
    Path(report).write_text(text, encoding="utf-8")
    print(text)
    return 0 if ok_all else 1


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:6]))
