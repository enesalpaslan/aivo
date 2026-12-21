"""İzlenebilirlik aracı (T17.2): SRS ayrıştırma, matris kurma, rapor."""

# ruff: noqa: E501 — örnek SRS tablosu satırları tek satırdır

import importlib.util
import sys
from pathlib import Path

import pytest

pytestmark = pytest.mark.req("NFR-09")

_PATH = Path(__file__).resolve().parents[4] / "tools" / "traceability" / "traceability.py"
_spec = importlib.util.spec_from_file_location("traceability", _PATH)
assert _spec is not None and _spec.loader is not None
tr = importlib.util.module_from_spec(_spec)
sys.modules["traceability"] = tr
_spec.loader.exec_module(tr)

SRS = """
| ID | Kural | İhlal sonucu |
|---|---|---|
| BR-01 | Konu metni kırpıldıktan sonra en az 10, en çok 500 karakter olmalıdır ve bu cümle yetmiş karakterden uzundur. | `VALIDATION_ERROR` |
| ID | Ad | Öncelik | Doğrulama | İş hedefi | User Story | Use Case |
|---|---|---|---|---|---|---|
| FR-01 | Kullanıcı kaydı | Must | T | BO-05 | US-01 | — |
| NFR-07 | Kullanılabilirlik | Should | T | BO-01 | N/A | — |
| FR-02 | Giriş | Must | T | BO-05 | US-02 | — |
"""


def test_parse_requirements_orders_and_reads_columns() -> None:
    reqs = tr.parse_requirements(SRS)
    assert list(reqs) == ["FR-01", "FR-02", "NFR-07", "BR-01"]
    assert (reqs["FR-01"].name, reqs["FR-01"].priority, reqs["FR-01"].method) == (
        "Kullanıcı kaydı",
        "Must",
        "T",
    )
    assert reqs["BR-01"].name.endswith("…") and len(reqs["BR-01"].name) == 71


def test_parse_real_srs_has_all_46() -> None:
    reqs = tr.parse_requirements(tr.SRS.read_text(encoding="utf-8"))
    kinds = [r.split("-")[0] for r in reqs]
    assert (kinds.count("FR"), kinds.count("NFR"), kinds.count("BR")) == (19, 9, 18)


def test_frontend_ids_from_titles() -> None:
    report = {
        "testResults": [
            {
                "assertionResults": [
                    {
                        "ancestorTitles": ["Seri formu (FR-16a, BR-14)"],
                        "title": "x",
                        "status": "passed",
                    },
                    {"ancestorTitles": [], "title": "kimliksiz", "status": "failed"},
                    {"ancestorTitles": ["NFR-04"], "title": "y", "status": "pending"},
                ]
            }
        ]
    }
    assert tr.frontend_tests(report) == [
        (["BR-14"], "Seri formu (FR-16a, BR-14) › x", "passed"),
        ([], "kimliksiz", "failed"),
        (["NFR-04"], "NFR-04 › y", "skipped"),
    ]


def test_build_rows_status_and_render() -> None:
    reqs = tr.parse_requirements(SRS)
    backend = {
        "t::a": {"reqs": ["FR-01", "C-07"], "outcome": "passed"},
        "t::b": {"reqs": ["FR-02"], "outcome": "failed"},
    }
    frontend = [(["FR-01"], "Kayıt › ok", "passed")]
    rows, other = tr.build_rows(reqs, backend, frontend)
    by_id = {r.req.rid: r for r in rows}
    assert by_id["FR-01"].status() == "Karşılandı"
    assert by_id["FR-02"].status() == "Kaldı"
    assert by_id["NFR-07"].status() == "Bekliyor"  # kullanılabilirlik testi henüz yapılmadı
    assert by_id["BR-01"].manual == ["MT-04"]
    assert other == {"C-07": 1}
    text = tr.render(rows, other, backend_total=2, frontend_total=1)
    assert "| FR-01 | Kullanıcı kaydı | Must | T | 1/1 | 1/1 |" in text
    assert "Kalan test(ler) olan gereksinim: FR-02" in text
    assert "| C-07 | 1 |" in text
    assert "_Otomatik test yok._ Kanıt: MT-04" in text
    assert "Bekleyen: NFR-07" in text
    assert "**bekleyen:** 1" in text


def test_requirement_without_any_evidence_is_reported() -> None:
    reqs = {"FR-99": tr.Requirement("FR-99", "Yok")}
    rows, _ = tr.build_rows(reqs, {}, [])
    assert rows[0].status() == "Test yok"
    assert "Testi olmayan gereksinim: FR-99" in tr.render(rows, {}, 0, 0)


def test_parse_v2_marked_business_rule() -> None:
    text = "| BR-19 **(v2.0)** | Video başı maliyet sınırı. | `COST_LIMIT_EXCEEDED` |"
    reqs = tr.parse_requirements(text)
    assert list(reqs) == ["BR-19"] and reqs["BR-19"].name == "Video başı maliyet sınırı."


def test_parse_real_srs_v2_counts() -> None:
    reqs = tr.parse_requirements(tr.SRS_V2.read_text(encoding="utf-8"))
    kinds = [r.split("-")[0] for r in reqs]
    assert (kinds.count("FR"), kinds.count("NFR"), kinds.count("BR")) == (25, 11, 23)
    assert reqs["FR-23"].priority == "Must" and reqs["NFR-11"].priority == "Should"


MANUAL = """
## MT-01 — A
| Tarih | Test eden | Sonuç | Not |
|---|---|---|---|
| 10.12.2026 | Claude | Geçti | ok |

## MT-02 — B
| Tarih | Test eden | Sonuç | Not |
|---|---|---|---|
| 10.12.2026 | Claude | Kaldı | x |

## MT-03 — C (henüz yürütülmedi; notta "Geçti" geçse de sayılmaz)
| Tarih | Test eden | Sonuç | Not |
|---|---|---|---|

## MT-04 — D
| Tarih | Test eden | Sonuç | Not |
|---|---|---|---|
| 10.12.2026 | Claude | Kaldı | x |
| 11.12.2026 | Claude | Geçti | y |
"""


def test_passed_mts_only_counts_result_rows() -> None:
    assert tr.passed_mts(MANUAL) == {"MT-01", "MT-04"}


def test_unrun_mt_is_not_evidence() -> None:
    reqs = tr.parse_requirements(SRS)
    rows, _ = tr.build_rows(reqs, {}, [], passed={"MT-14"}, pending={})
    by_id = {r.req.rid: r for r in rows}
    # MT-02 (FR-01, FR-02) yürütülmedi → kanıt değil; testi de yok → "Test yok"
    assert by_id["FR-01"].manual == [] and by_id["FR-01"].status() == "Test yok"
    assert by_id["NFR-07"].pending == ""
