"""BR-12 marka profili alan kuralları (saf fonksiyonlar).

Metinler baştaki/sondaki boşluklar kırpıldıktan sonra ölçülür; boş kapanış
çağrısı "yok" sayılır (K-18).
"""

from typing import Any

from app.enums import Sector, Tone

BUSINESS_NAME_LENGTH = (2, 80)
AUDIENCE_LENGTH = (10, 300)
CTA_MAX_LENGTH = 80
BANNED_WORDS_MAX = 50
BANNED_WORD_LENGTH = (2, 30)


def normalize_brand_profile(data: dict[str, Any]) -> dict[str, Any]:
    cta = (data.get("cta") or "").strip()
    return {
        "business_name": str(data.get("business_name", "")).strip(),
        "sector": data.get("sector", ""),
        "audience": str(data.get("audience", "")).strip(),
        "tone": data.get("tone", ""),
        "cta": cta or None,
        "banned_words": [str(w).strip() for w in data.get("banned_words") or []],
    }


def _between(value: str, bounds: tuple[int, int]) -> bool:
    return bounds[0] <= len(value) <= bounds[1]


def _valid_word(word: str) -> bool:
    return _between(word, BANNED_WORD_LENGTH) and not any(c.isspace() for c in word)


def validate_brand_profile(data: dict[str, Any]) -> dict[str, str]:
    """Hatalı alanlar → {"alan": "VALIDATION_ERROR"}; geçerliyse boş sözlük."""
    p = normalize_brand_profile(data)
    checks = {
        "business_name": _between(p["business_name"], BUSINESS_NAME_LENGTH),
        "sector": p["sector"] in set(Sector),
        "audience": _between(p["audience"], AUDIENCE_LENGTH),
        "tone": p["tone"] in set(Tone),
        "cta": p["cta"] is None or len(p["cta"]) <= CTA_MAX_LENGTH,
        "banned_words": len(p["banned_words"]) <= BANNED_WORDS_MAX
        and all(_valid_word(w) for w in p["banned_words"]),
    }
    return {field: "VALIDATION_ERROR" for field, ok in checks.items() if not ok}
