"""Türkçe harf duyarsız karşılaştırma (ARCHITECTURE §8)."""

import pytest

from app.rules.text import tr_casefold


@pytest.mark.req("BR-13", "BR-15")
@pytest.mark.parametrize(
    ("text", "folded"),
    [
        ("İSTANBUL", "istanbul"),
        ("Işık", "ışık"),
        ("ILIK", "ılık"),
        ("ılık", "ılık"),
        ("ÇĞÖŞÜ", "çğöşü"),
        ("Kahve", "kahve"),
        ("", ""),
    ],
)
def test_tr_casefold(text: str, folded: str) -> None:
    assert tr_casefold(text) == folded


@pytest.mark.req("BR-13")
def test_tr_casefold_keeps_length() -> None:
    sample = "İSTANBUL Işık ẞ ǅ ﬁ"
    assert len(tr_casefold(sample)) == len(sample)
