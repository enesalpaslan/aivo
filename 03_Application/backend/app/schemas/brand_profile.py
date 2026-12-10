"""Marka profili istek/yanıt şemaları. Sektör/ton ve uzunluklar serviste (BR-12)
denetlenir ki tüm hatalı alanlar tek yanıtta dönsün."""

from pydantic import BaseModel


class BrandProfileIn(BaseModel):
    business_name: str
    sector: str
    audience: str
    tone: str
    cta: str | None = None
    banned_words: list[str] = []


class BrandProfileOut(BaseModel):
    business_name: str
    sector: str
    audience: str
    tone: str
    cta: str | None
    banned_words: list[str]
