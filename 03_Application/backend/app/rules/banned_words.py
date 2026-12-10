"""BR-13 yasaklı kelime denetleyicisi (saf modül).

Kural: büyük/küçük harf duyarsız (Türkçe), **kelime başı** eşleşmesi — metindeki
bir kelime yasaklı kelimeyle başlıyorsa ihlal. "Kelime" harf/rakam dizisidir;
boşluk, noktalama, `#`, kesme işareti, tire ve alt çizgi kelimeyi ayırır (K-19).
"""

import re
from dataclasses import dataclass

from app.errors import AppError
from app.rules.text import tr_casefold

_WORD_CHAR = r"[^\W_]"


@dataclass(frozen=True)
class Violation:
    banned: str  # profildeki yasaklı kelime (olduğu gibi)
    word: str  # metindeki ihlal eden kelime (özgün yazımıyla)
    start: int
    end: int


def find_violations(text: str, banned_words: list[str]) -> list[Violation]:
    folded = tr_casefold(text)
    found: dict[int, Violation] = {}
    for banned in banned_words:
        needle = tr_casefold(banned.strip())
        if not needle:
            continue
        pattern = re.compile(rf"(?<!{_WORD_CHAR}){re.escape(needle)}{_WORD_CHAR}*")
        for m in pattern.finditer(folded):
            found.setdefault(
                m.start(), Violation(banned, text[m.start() : m.end()], m.start(), m.end())
            )
    return [found[k] for k in sorted(found)]


def ensure_no_banned_words(texts: dict[str, str], banned_words: list[str]) -> None:
    """Kullanıcı girdisi: ihlal varsa BRAND_WORD_VIOLATION; `fields` ihlalli alanları gösterir."""
    fields = {
        name: "BRAND_WORD_VIOLATION"
        for name, value in texts.items()
        if find_violations(value, banned_words)
    }
    if fields:
        raise AppError("BRAND_WORD_VIOLATION", fields=fields)
