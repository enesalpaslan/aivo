"""Yayın metni kuralları (BR-07; SRS 1.4 "Yayın metni", 5.2 platform profilleri). Saf modül.

- Açıklama: kırpıldıktan sonra en az 1 karakter.
- Hashtag: `#` + 1–49 harf/rakam/alt çizgi (Türkçe harfler dâhil), 0–30 adet ve en fazla
  platform profilindeki sayı; aynı hashtag büyük/küçük harf duyarsız (Türkçe kurallı)
  tekrarlanamaz.
- Yayın metni = açıklama + (varsa) bir boşluk + boşlukla ayrılmış hashtag'ler; uzunluğu
  platform profilindeki azami uzunluğu aşamaz.

Hata alanları (K-33): `text` (boş, metin değil veya yayın metni çok uzun), `hashtags`
(liste değil veya sayı fazla), `hashtags.<i>` (desene uymuyor veya tekrar). Hepsi
`CAPTION_INVALID`.
"""

import re

from app.config import PlatformProfile
from app.rules.text import tr_casefold

HASHTAG_COUNT = (0, 30)
HASHTAG_BODY_LENGTH = (1, 49)
INVALID = "CAPTION_INVALID"

# `[^\W]` = Unicode harf, rakam veya alt çizgi (Python `\w`); `#` dahil 2–50 karakter.
_HASHTAG = re.compile(rf"#[^\W]{{{HASHTAG_BODY_LENGTH[0]},{HASHTAG_BODY_LENGTH[1]}}}")


def is_valid_hashtag(tag: object) -> bool:
    return isinstance(tag, str) and _HASHTAG.fullmatch(tag) is not None


def publish_text(text: str, hashtags: list[str]) -> str:
    """Platforma gönderilen metin (SRS 1.4)."""
    return " ".join((text, *hashtags))


def normalize_caption(text: str, hashtags: list[str]) -> tuple[str, list[str]]:
    """Baştaki/sondaki boşluklar kırpılır (açıklama ve her hashtag)."""
    return text.strip(), [tag.strip() for tag in hashtags]


def _hashtag_errors(hashtags: list[object], profile: PlatformProfile) -> dict[str, str]:
    errors: dict[str, str] = {}
    if len(hashtags) > min(HASHTAG_COUNT[1], profile.max_hashtags):
        errors["hashtags"] = INVALID
    seen: set[str] = set()
    for i, tag in enumerate(hashtags):
        if not is_valid_hashtag(tag):
            errors[f"hashtags.{i}"] = INVALID
            continue
        key = tr_casefold(str(tag))
        if key in seen:
            errors[f"hashtags.{i}"] = INVALID
        seen.add(key)
    return errors


def caption_errors(text: object, hashtags: object, profile: PlatformProfile) -> dict[str, str]:
    """BR-07 ihlalleri; girdiler kırpılmış kabul edilir (`normalize_caption`)."""
    errors: dict[str, str] = {}
    tags: list[object] | None = list(hashtags) if isinstance(hashtags, list) else None
    if tags is None:
        errors["hashtags"] = INVALID
    else:
        errors.update(_hashtag_errors(tags, profile))
    if not isinstance(text, str) or not text.strip():
        errors["text"] = INVALID
    elif tags is not None:
        joined = publish_text(text, [str(t) for t in tags])
        if len(joined) > profile.caption_max_length:
            errors["text"] = INVALID
    return errors
