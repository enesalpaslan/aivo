"""Hesap kuralları: e-posta biçimi (FR-01a), parola gücü (BR-11)."""

import pytest

from app.rules.account import is_valid_email, is_valid_password, normalize_email


@pytest.mark.req("BR-11")
@pytest.mark.parametrize(
    ("password", "ok"),
    [
        ("Abcdef1", False),  # 7 karakter (alt sınır − 1)
        ("Abcdefg1", True),  # 8 (alt sınır)
        ("A1" + "b" * 62, True),  # 64 (üst sınır)
        ("A1" + "b" * 63, False),  # 65 (üst sınır + 1)
        ("abcdefg1", False),  # büyük harf yok
        ("ABCDEFG1", False),  # küçük harf yok
        ("Abcdefgh", False),  # rakam yok
        ("Şifreğüş1", True),  # Türkçe büyük/küçük harf sayılır
        ("ŞİFREĞÜ1", False),  # yalnızca büyük + rakam
        ("", False),
    ],
)
def test_password_rule_br_11(password: str, ok: bool) -> None:
    assert is_valid_password(password) is ok


@pytest.mark.req("FR-01")
@pytest.mark.parametrize(
    ("email", "ok"),
    [
        ("elif@kahveci.test", True),
        ("a.b+c@alt.alan.com", True),
        ("elifkahveci.test", False),
        ("elif@kahveci", False),
        ("@kahveci.test", False),
        ("elif@.test", False),
        ("elif @kahveci.test", False),
        ("elif@@kahveci.test", False),
        ("", False),
        ("a" * 64 + "@" + "b" * 184 + ".test", True),  # 254 karakter
        ("a" * 64 + "@" + "b" * 185 + ".test", False),  # 255 karakter
    ],
)
def test_email_format_fr_01a(email: str, ok: bool) -> None:
    assert is_valid_email(email) is ok


@pytest.mark.req("FR-01")
def test_email_boundaries_have_expected_length() -> None:
    assert len("a" * 64 + "@" + "b" * 184 + ".test") == 254


@pytest.mark.req("FR-01")
@pytest.mark.parametrize(
    ("raw", "normalized"),
    [("Elif@Kahveci.TEST", "elif@kahveci.test"), ("  elif@kahveci.test ", "elif@kahveci.test")],
)
def test_normalize_email_is_case_insensitive(raw: str, normalized: str) -> None:
    assert normalize_email(raw) == normalized
