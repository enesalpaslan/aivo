"""Türkçe metin yardımcıları (ARCHITECTURE §8)."""

_TR_UPPER_SPECIAL = {"İ": "i", "I": "ı"}


def _fold_char(c: str) -> str:
    special = _TR_UPPER_SPECIAL.get(c)
    if special is not None:
        return special
    lowered = c.lower()
    # Uzunluğu değiştiren dönüşümler (ör. bazı bağlı harfler) atlanır: konumlar korunur.
    return lowered if len(lowered) == 1 else c


def tr_casefold(text: str) -> str:
    """Türkçe kurallı küçük harf: `İ→i`, `I→ı`; çıktı girdiyle aynı uzunluktadır."""
    return "".join(_fold_char(c) for c in text)
