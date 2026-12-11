"""Locust CSV çıktısından NFR-01 raporu üretir (T16.6)."""

# ruff: noqa: E501 — rapor şablonu satırları tek satırda okunur kalsın

import csv
import os
import platform
import subprocess
import sys
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

TARGET_P95_MS = 2000
TARGET_ERROR = 0.01
ENDPOINTS = ("/api/projects", "/api/projects/{id}")


def _rows(stats_csv: Path) -> dict[str, dict[str, str]]:
    with stats_csv.open(encoding="utf-8") as f:
        return {r["Name"]: r for r in csv.DictReader(f)}


def _machine() -> str:
    mem = ""
    if sys.platform == "darwin":
        out = subprocess.run(["sysctl", "-n", "hw.memsize"], capture_output=True, text=True)  # noqa: S607
        mem = f", {int(out.stdout.strip()) // 2**30} GB RAM" if out.stdout.strip() else ""
    return f"{platform.system()} {platform.release()}, {os.cpu_count()} çekirdek{mem}"


def main(stats_csv: str, report: str, locust_version: str) -> int:
    rows = _rows(Path(stats_csv))
    lines = []
    ok = True
    total_req = total_fail = 0
    for name in ENDPOINTS:
        r = rows[name]
        req, fail = int(r["Request Count"]), int(r["Failure Count"])
        total_req, total_fail = total_req + req, total_fail + fail
        p95 = float(r["95%"])
        rate = fail / req if req else 1.0
        passed = p95 <= TARGET_P95_MS and rate < TARGET_ERROR
        ok &= passed
        lines.append(
            f"| `GET {name}` | {req} | {fail} ({rate:.2%}) | {float(r['Median Response Time']):.0f} | "
            f"{p95:.0f} | {float(r['99%']):.0f} | {float(r['Max Response Time']):.0f} | "
            f"{float(r['Requests/s']):.1f} | {'Geçti' if passed else 'Kaldı'} |"
        )
    agg_rate = total_fail / total_req if total_req else 1.0
    text = f"""# NFR-01 — API yanıt süresi (yük testi)

- **Tarih:** {datetime.now(ZoneInfo("Europe/Istanbul")).strftime("%d.%m.%Y %H:%M")} · **Görev:** T16.6 · **Sonuç:** {"Geçti" if ok else "Kaldı"}
- **Hedef (SRS NFR-01):** 20 eş zamanlı sanal kullanıcı, 30 sn kademeli artış, ardından 5 dk sabit yük; `GET /api/projects` (ilk sayfa) ve `GET /api/projects/{{id}}` için p95 ≤ {TARGET_P95_MS} ms ve hata oranı < %1.
- **Araç:** Locust {locust_version} (başsız). İstatistikler kademeli artış bitince sıfırlanır (`--reset-stats`); tablo yalnızca 5 dk sabit yük dönemini gösterir.
- **Ortam (SRS 2.6):** {_machine()}; Python {platform.python_version()}; uygulama (uvicorn, tek süreç), SQLite veritabanı ve arka plan iş kuyruğu aynı makinede; tüm harici servisler mock/sandbox, gecikme enjeksiyonu kapalı.
- **Veri (SRS 2.6):** `tools/seed_reference.py` — 50 işletme, 1.000 proje, 100 seri, 2.000 planlı yayın.
- **Yük modeli:** her sanal kullanıcı farklı bir referans işletmesiyle bir kez giriş yapar; iki isteği eşit ağırlıkla, aralarında 0,5–1,5 sn düşünme süresiyle tekrarlar (K-70).

| İstek | İstek sayısı | Hata | Medyan (ms) | p95 (ms) | p99 (ms) | En uzun (ms) | İstek/sn | Sonuç |
|---|---|---|---|---|---|---|---|---|
{chr(10).join(lines)}

Toplam: {total_req} istek, {total_fail} hata ({agg_rate:.2%}).

Ham çıktı: `NFR-01_locust_stats.csv`, `NFR-01_locust_failures.csv`.
"""
    Path(report).write_text(text, encoding="utf-8")
    print(text)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:4]))
