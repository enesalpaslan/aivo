"""İzlenebilirlik matrisi üretir: SRS gereksinimi → testler → sonuç (T17.2).

    cd 03_Application/backend && uv run python ../../tools/traceability/traceability.py         # SRS v1.1
    cd 03_Application/backend && uv run python ../../tools/traceability/traceability.py --v2    # SRS v2.0 (CR-03)

Kaynaklar: backend testlerinin `@pytest.mark.req(...)` etiketleri (pytest eklentisi
`pytest_reqs.py` ile, sonuçlarıyla birlikte), arayüz testlerinin `describe/it` adlarındaki
gereksinim kimlikleri (Vitest JSON raporu), tarayıcı kabul testleri (MT) ve ölçüm raporları
(aşağıdaki el tablosu). Çıktı: `02_Test_Planning/Traceability.md` (v1.1) veya
`02_Test_Planning/Traceability_v2.0.md` (`--v2`). Bir MT yalnızca `MANUAL_TESTS.md`'deki sonuç
tablosunda "Geçti" satırı varsa kanıt sayılır.
"""

# ruff: noqa: E501 — rapor şablonu satırları tek satırda okunur kalsın

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[2]
SRS = ROOT / "01_Requirements" / "src" / "SRS.md"
OUT = ROOT / "02_Test_Planning" / "Traceability.md"
SRS_V2 = ROOT / "01_Requirements" / "src" / "SRS_v2.0.md"
OUT_V2 = ROOT / "02_Test_Planning" / "Traceability_v2.0.md"
MANUAL = ROOT / "06_Validation" / "MANUAL_TESTS.md"
MT_HEAD_RE = re.compile(r"^## (MT-\d{2})\b", re.MULTILINE)
ID_RE = re.compile(r"\b((?:FR|NFR|BR)-\d{2})\b")

# Tarayıcı kabul testleri (06_Validation/MANUAL_TESTS.md) → doğruladıkları gereksinimler
MT_REQS: dict[str, list[str]] = {
    "MT-02": ["FR-01", "FR-02", "BR-10", "BR-11"],
    "MT-03": ["FR-15", "BR-12"],
    "MT-04": ["FR-05", "FR-06", "FR-07", "BR-01", "BR-02", "BR-13", "BR-18"],
    "MT-05": ["FR-08", "BR-03"],
    "MT-06": ["FR-09", "BR-07", "BR-13"],
    "MT-07": ["FR-04", "NFR-03"],
    "MT-08": ["FR-10", "FR-11", "BR-04", "BR-05", "BR-06", "BR-08"],
    "MT-09": ["FR-12", "BR-09"],
    "MT-10": ["FR-16", "FR-17", "BR-14", "BR-15"],
    "MT-11": ["FR-18", "BR-16"],
    "MT-12": ["FR-19", "BR-17"],
    "MT-13": ["FR-13"],
    "MT-14": ["FR-14", "FR-03"],
    "MT-15": ["FR-16", "FR-18", "FR-19", "NFR-06"],
    "MT-18": ["FR-06", "FR-08"],
    # v2.0 (CR-03); adımlar ilgili fazda MANUAL_TESTS.md'ye yazılır
    "MT-19": ["FR-25", "NFR-11"],
    "MT-20": ["FR-20", "FR-21", "BR-19"],
    "MT-21": ["FR-04", "FR-22", "BR-23"],
    "MT-22": ["FR-23", "FR-24", "BR-20", "BR-21", "BR-22"],
    "MT-23": ["FR-20", "FR-21", "NFR-10"],
    "MT-24": ["FR-23", "FR-24"],
    "MT-25": ["FR-12", "FR-22"],
}
# Ölçüm ve inceleme kanıtları
EVIDENCE: dict[str, list[str]] = {
    "NFR-01": ["Yük testi: `05_Dynamic_Testing/reports/NFR-01_yuk_testi.md`"],
    "NFR-02": ["Render ölçümü: `05_Dynamic_Testing/reports/NFR-02_render_suresi.md`"],
    "NFR-08": ["Zamanlayıcı ölçümü: `05_Dynamic_Testing/reports/NFR-08_zamanlayici.md`"],
    "NFR-09": ["Statik analiz raporu: `04_Static_Verification/Static_Analysis_Report.md`"],
}
# Henüz yapılmamış kanıtlar: gereksinim "Bekliyor" görünür (karşılandı sayılmaz)
PENDING: dict[str, str] = {
    "NFR-07": "Kullanılabilirlik testi gerçek kullanıcılarla yapılacak (T17.4–T17.5, `06_Validation/Usability_Test.md`)",
}
PENDING_V2: dict[str, str] = {
    "NFR-07": "Yeni arayüzle kullanılabilirlik testi (T26.3, `06_Validation/Usability_Test.md`)",
    "NFR-10": "Gerçek modda maliyet ve süre ölçümü (T26.2, Faz 25 anahtarlarından sonra)",
}


@dataclass
class Requirement:
    rid: str
    name: str
    priority: str = "—"
    method: str = "T"


@dataclass
class Row:
    req: Requirement
    backend: list[tuple[str, str]] = field(default_factory=list)  # (test, sonuç)
    frontend: list[tuple[str, str]] = field(default_factory=list)
    manual: list[str] = field(default_factory=list)
    evidence: list[str] = field(default_factory=list)
    pending: str = ""

    def tests(self) -> list[tuple[str, str]]:
        return self.backend + self.frontend

    def status(self) -> str:
        results = [r for _, r in self.tests()]
        if any(r == "failed" for r in results):
            return "Kaldı"
        if self.pending:
            return "Bekliyor"
        if results or self.manual or self.evidence:
            return "Karşılandı"
        return "Test yok"


def parse_requirements(srs: str) -> dict[str, Requirement]:
    """SRS 7 özet tablosu (FR, NFR: ad, öncelik, doğrulama) + 5.1 iş kuralları (BR)."""
    reqs: dict[str, Requirement] = {}
    for line in srs.splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if (
            len(cells) >= 4
            and re.fullmatch(r"(FR|NFR)-\d{2}", cells[0])
            and cells[2] in {"Must", "Should", "Could"}
        ):
            reqs[cells[0]] = Requirement(cells[0], cells[1], cells[2], cells[3])
        elif (
            len(cells) >= 2
            and re.fullmatch(r"BR-\d{2}", (rid := cells[0].split(" ")[0]))
            and rid not in reqs
        ):
            # "BR-19 **(v2.0)**" gibi işaretli kimlikler de okunur
            text = cells[1]
            reqs[rid] = Requirement(rid, text[:70] + ("…" if len(text) > 70 else ""), "—", "T")
    return dict(
        sorted(reqs.items(), key=lambda kv: (["FR", "NFR", "BR"].index(kv[0].split("-")[0]), kv[0]))
    )


def passed_mts(manual: str) -> set[str]:
    """MANUAL_TESTS.md → sonuç tablosunda en az bir "Geçti" satırı olan MT kimlikleri."""
    heads = list(MT_HEAD_RE.finditer(manual))
    passed = set()
    for i, m in enumerate(heads):
        end = heads[i + 1].start() if i + 1 < len(heads) else len(manual)
        if re.search(r"^\|[^|\n]*\|[^|\n]*\|\s*Geçti\s*\|", manual[m.end() : end], re.MULTILINE):
            passed.add(m.group(1))
    return passed


def frontend_tests(report: dict) -> list[tuple[list[str], str, str]]:
    """Vitest JSON → (gereksinim kimlikleri, test adı, sonuç)."""
    out = []
    for file in report.get("testResults", []):
        for t in file.get("assertionResults", []):
            full = " › ".join([*t.get("ancestorTitles", []), t.get("title", "")])
            ids = sorted(set(ID_RE.findall(full)))
            status = {"passed": "passed", "failed": "failed"}.get(t.get("status", ""), "skipped")
            out.append((ids, full, status))
    return out


def build_rows(
    reqs: dict[str, Requirement],
    backend: dict[str, dict],
    frontend: list[tuple[list[str], str, str]],
    passed: set[str] | None = None,
    pending: dict[str, str] | None = None,
) -> tuple[list[Row], dict[str, int]]:
    rows = {rid: Row(r) for rid, r in reqs.items()}
    other: dict[str, int] = defaultdict(int)
    for nodeid, info in backend.items():
        for rid in info["reqs"]:
            if rid in rows:
                rows[rid].backend.append((nodeid, info["outcome"]))
            else:
                other[rid] += 1
    for ids, name, status in frontend:
        for rid in ids:
            if rid in rows:
                rows[rid].frontend.append((name, status))
    for mt, ids in MT_REQS.items():
        if passed is not None and mt not in passed:
            continue
        for rid in ids:
            if rid in rows:
                rows[rid].manual.append(mt)
    for rid, items in EVIDENCE.items():
        if rid in rows:
            rows[rid].evidence.extend(items)
    for rid, note in (PENDING if pending is None else pending).items():
        if rid in rows:
            rows[rid].pending = note
    return list(rows.values()), dict(sorted(other.items()))


def render(
    rows: list[Row],
    other: dict[str, int],
    backend_total: int,
    frontend_total: int,
    srs_label: str = "SRS v1.1",
) -> str:
    now = datetime.now(ZoneInfo("Europe/Istanbul")).strftime("%d.%m.%Y %H:%M")
    covered = sum(1 for r in rows if r.status() == "Karşılandı")
    with_tests = sum(1 for r in rows if r.tests())
    failed = [r.req.rid for r in rows if r.status() == "Kaldı"]
    missing = [r.req.rid for r in rows if r.status() == "Test yok"]
    pending = [r for r in rows if r.status() == "Bekliyor"]
    lines = [
        f"# İzlenebilirlik Matrisi ({srs_label} → testler)",
        "",
        f"- **Üretildi:** {now} · `tools/traceability/traceability.py` (elle düzenlemeyin; yeniden üretin)",
        f"- **Gereksinim:** {len(rows)} ({sum(r.req.rid.startswith('FR') for r in rows)} FR, {sum(r.req.rid.startswith('NFR') for r in rows)} NFR, {sum(r.req.rid.startswith('BR') for r in rows)} BR) · **karşılanan:** {covered} · **otomatik testi olan:** {with_tests} · **bekleyen:** {len(pending)} · **kalan test:** {len(failed)} · **testi olmayan:** {len(missing)}",
        f"- **Testler:** backend {backend_total} (pytest, `@pytest.mark.req`), arayüz {frontend_total} (Vitest, `describe` adlarındaki kimlikler); tarayıcı kabul testleri `06_Validation/MANUAL_TESTS.md`; ölçümler `05_Dynamic_Testing/reports/`, `04_Static_Verification/`.",
        "",
        'Doğrulama yöntemi (SRS 7): T = test, I = inceleme, A = analiz. "Sonuç" sütunu: otomatik testlerin hepsi geçtiyse ve/veya MT/ölçüm kanıtı varsa **Karşılandı**.',
        "",
        "## Özet",
        "",
        "| ID | Ad | Öncelik | Yöntem | Backend testi | Arayüz testi | Tarayıcı kabul (MT) | Ek kanıt | Sonuç |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    for r in rows:
        b_ok = sum(1 for _, s in r.backend if s == "passed")
        f_ok = sum(1 for _, s in r.frontend if s == "passed")
        lines.append(
            f"| {r.req.rid} | {r.req.name} | {r.req.priority} | {r.req.method} | {b_ok}/{len(r.backend)} | {f_ok}/{len(r.frontend)} | {', '.join(r.manual) or '—'} | {'; '.join([*r.evidence, r.pending] if r.pending else r.evidence) or '—'} | {r.status()} |"
        )
    if failed or missing or pending:
        lines += ["", "## Dikkat", ""]
        lines += [f"- Bekleyen: {r.req.rid} — {r.pending}" for r in pending]
        lines += [f"- Kalan test(ler) olan gereksinim: {', '.join(failed)}"] if failed else []
        lines += [f"- Testi olmayan gereksinim: {', '.join(missing)}"] if missing else []
    if other:
        lines += [
            "",
            "## SRS gereksinim kimliği dışındaki etiketler",
            "",
            "Testlerde kısıtlar (C-xx) gibi başka maddeler de etiketlenir; bilgi amaçlı sayım:",
            "",
            "| Etiket | Test sayısı |",
            "|---|---|",
            *[f"| {k} | {v} |" for k, v in other.items()],
        ]
    lines += ["", "## Gereksinim başına testler", ""]
    for r in rows:
        lines.append(f"### {r.req.rid} — {r.req.name}")
        lines.append("")
        if not r.tests():
            lines.append(
                "_Otomatik test yok._ "
                + ("Kanıt: " + "; ".join(r.manual + r.evidence) if r.manual or r.evidence else "")
            )
        for name, status in r.backend:
            lines.append(f"- `{name}` — {'✓' if status == 'passed' else status}")
        for name, status in r.frontend:
            lines.append(f"- arayüz: {name} — {'✓' if status == 'passed' else status}")
        lines.append("")
    return "\n".join(lines)


def _run_backend(tmp: Path) -> dict:
    out = tmp / "backend.json"
    env = {**os.environ, "TRACE_OUT": str(out), "PYTHONPATH": str(Path(__file__).parent)}
    subprocess.run(
        [sys.executable, "-m", "pytest", "-q", "-p", "pytest_reqs", "--no-cov", "-o", "addopts="],
        cwd=ROOT / "03_Application" / "backend",
        env=env,
        check=False,
    )
    return json.loads(out.read_text(encoding="utf-8"))


def _run_frontend(tmp: Path) -> dict:
    out = tmp / "frontend.json"
    subprocess.run(  # noqa: S603 — sabit komut
        [shutil.which("npx") or "npx", "vitest", "run", "--reporter=json", f"--outputFile={out}"],
        cwd=ROOT / "03_Application" / "frontend",
        check=False,
        capture_output=True,
    )
    return json.loads(out.read_text(encoding="utf-8"))


def main(argv: list[str] | None = None) -> int:
    v2 = "--v2" in (sys.argv[1:] if argv is None else argv)
    srs, out = (SRS_V2, OUT_V2) if v2 else (SRS, OUT)
    with tempfile.TemporaryDirectory() as tmp:
        backend = _run_backend(Path(tmp))
        frontend = frontend_tests(_run_frontend(Path(tmp)))
    reqs = parse_requirements(srs.read_text(encoding="utf-8"))
    rows, other = build_rows(
        reqs,
        backend,
        frontend,
        passed=passed_mts(MANUAL.read_text(encoding="utf-8")),
        pending=PENDING_V2 if v2 else PENDING,
    )
    label = "SRS v2.0" if v2 else "SRS v1.1"
    out.write_text(render(rows, other, len(backend), len(frontend), label), encoding="utf-8")
    bad = [r.req.rid for r in rows if r.status() in {"Kaldı", "Test yok"}]
    waiting = [r.req.rid for r in rows if r.status() == "Bekliyor"]
    print(
        f"{out.relative_to(ROOT)} yazıldı; karşılanmayan: {bad or 'yok'}; bekleyen: {waiting or 'yok'}"
    )
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
