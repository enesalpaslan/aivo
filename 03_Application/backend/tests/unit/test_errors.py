"""T1.4 — Hata kataloğu SRS 6.5 ile birebir (NFR-05). v2.0'dan beri kaynak SRS_v2.0.md (T22.5)."""

import re
from pathlib import Path

import pytest

from app.errors import ERROR_CATALOG, AppError

SRS = Path(__file__).resolve().parents[4] / "01_Requirements" / "src" / "SRS_v2.0.md"


def _srs_error_table() -> dict[str, int]:
    text = SRS.read_text(encoding="utf-8")
    section = text[text.index("### 6.5.") : text.index("## 7.")]
    table: dict[str, int] = {}
    for line in section.splitlines():
        m = re.match(r"^\|\s*([A-Z_][A-Z_, ]+?)\s*(?:\*\*\(v2\.0\)\*\*\s*)?\|\s*(\d{3})\s*\|", line)
        if m:
            for code in m.group(1).split(","):
                table[code.strip()] = int(m.group(2))
    return table


@pytest.mark.req("NFR-05")
def test_srs_table_is_parsed() -> None:
    table = _srs_error_table()
    assert len(table) == 37  # SRS v2.0 6.5: v1.1'in 34 kodu + 3 yeni (v2.0)
    assert table["COST_LIMIT_EXCEEDED"] == 409
    assert table["SCHEDULE_CONFLICT"] == 409
    assert table["ACCOUNT_LOCKED"] == 423


@pytest.mark.req("NFR-05")
def test_catalog_matches_srs_6_5_exactly() -> None:
    catalog = {code: spec.http_status for code, spec in ERROR_CATALOG.items()}
    assert catalog == _srs_error_table()


@pytest.mark.req("NFR-05")
@pytest.mark.parametrize("code", sorted(ERROR_CATALOG))
def test_every_code_has_a_turkish_message(code: str) -> None:
    message = ERROR_CATALOG[code].message
    assert message.strip()
    assert message[0].isupper()
    assert message.endswith(".")
    assert code not in message  # kullanıcıya teknik kod değil, açıklama gösterilir


@pytest.mark.req("NFR-05")
def test_app_error_takes_status_and_message_from_catalog() -> None:
    err = AppError("SCHEDULE_CONFLICT", fields={"scheduled_at": "SCHEDULE_CONFLICT"})
    assert err.code == "SCHEDULE_CONFLICT"
    assert err.http_status == 409
    assert err.message == ERROR_CATALOG["SCHEDULE_CONFLICT"].message
    assert err.fields == {"scheduled_at": "SCHEDULE_CONFLICT"}
    assert str(err) == "SCHEDULE_CONFLICT"


@pytest.mark.req("NFR-05")
def test_app_error_fields_default_to_empty() -> None:
    assert AppError("NOT_FOUND").fields == {}


@pytest.mark.req("NFR-05")
def test_app_error_rejects_unknown_code() -> None:
    with pytest.raises(ValueError, match="Bilinmeyen hata kodu"):
        AppError("SOMETHING_ELSE")


@pytest.mark.req("NFR-05")
def test_app_error_to_body_has_srs_shape() -> None:
    body = AppError("QUOTA_EXCEEDED").to_body()
    assert body == {
        "error": {
            "code": "QUOTA_EXCEEDED",
            "message": ERROR_CATALOG["QUOTA_EXCEEDED"].message,
            "fields": {},
        }
    }
