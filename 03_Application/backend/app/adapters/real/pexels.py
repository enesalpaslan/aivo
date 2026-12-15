"""Pexels görsel adaptörü: sahneye uygun gerçek stok fotoğraf (K-75, CR-02).

Akış: sahnenin görsel tanımı → Gemini ile kısa İngilizce arama ifadesi (+ stil kelimesi)
→ Pexels dikey foto araması → tanımın özetine göre sonuçlardan biri seçilir (sahneler
farklı fotoğraf alsın, aynı tanım hep aynı fotoğrafı) → 1080×1920'ye kırpılıp PNG yazılır.
Sonuç yoksa ifadenin ilk iki kelimesiyle bir kez daha aranır; yine yoksa
`AdapterInvalidOutput` (render `VISUAL_FAILED` olur). Yalnızca `images.pexels.com`
adresinden görsel indirilir.
"""

import hashlib
import io
import logging
from collections.abc import Callable
from pathlib import Path
from typing import Any
from urllib.parse import urlencode, urlsplit

from PIL import Image, ImageOps, UnidentifiedImageError

from app.adapters.base import AdapterInvalidOutput
from app.adapters.real.gemini import QUERY_SCHEMA, GeminiClient, clip
from app.adapters.real.http import HttpClient, raise_for_status
from app.enums import VisualStyle

log = logging.getLogger("aivo.adapters.pexels")

SEARCH_URL = "https://api.pexels.com/v1/search"
IMAGE_HOST = "images.pexels.com"
TIMEOUT_S = 30.0
PER_PAGE = 10
WIDTH, HEIGHT = 1080, 1920
QUERY_MAX = 80

STYLE_WORDS = {
    VisualStyle.REALISTIC: "",
    VisualStyle.ILLUSTRATION: "illustration",
    VisualStyle.MINIMAL: "minimal",
}

QueryBuilder = Callable[[str], str]


def gemini_query_builder(client: GeminiClient) -> QueryBuilder:
    """Türkçe/İngilizce görsel tanımı → 2–5 kelimelik İngilizce stok foto arama ifadesi."""

    def build(description: str) -> str:
        data = client.generate_json(
            "Convert this short-video scene description into a stock photo search query "
            "for Pexels: 2-5 English words, concrete objects/setting, no brand names, "
            f"no punctuation.\nDescription: {description}",
            QUERY_SCHEMA,
        )
        return clip(str(data.get("query", "")), QUERY_MAX)

    return build


def pick(photos: list[Any], description: str) -> dict[str, Any]:
    digest = hashlib.sha256(description.encode("utf-8")).digest()
    photo = photos[int.from_bytes(digest[:4], "big") % len(photos)]
    if not isinstance(photo, dict):
        raise AdapterInvalidOutput("Pexels sonucu beklenen biçimde değil")
    return photo


def image_url(photo: dict[str, Any]) -> str:
    src = photo.get("src")
    original = src.get("original") if isinstance(src, dict) else None
    if not isinstance(original, str):
        raise AdapterInvalidOutput("Pexels sonucunda görsel adresi yok")
    parts = urlsplit(original)
    if parts.scheme != "https" or parts.hostname != IMAGE_HOST:
        raise AdapterInvalidOutput("beklenmeyen görsel adresi")
    params = {"auto": "compress", "cs": "tinysrgb", "fit": "crop", "w": WIDTH, "h": HEIGHT}
    return f"{parts.scheme}://{parts.netloc}{parts.path}?{urlencode(params)}"


def to_frame(data: bytes, output_path: Path) -> Path:
    """Görseli tam kareye (1080×1920, ortadan kırpma) çevirip PNG yazar."""
    try:
        with Image.open(io.BytesIO(data)) as raw:
            frame = ImageOps.fit(ImageOps.exif_transpose(raw).convert("RGB"), (WIDTH, HEIGHT))
    except (UnidentifiedImageError, OSError):
        raise AdapterInvalidOutput("indirilen dosya görsel değil") from None
    output_path.parent.mkdir(parents=True, exist_ok=True)
    frame.save(output_path, "PNG")
    return output_path


class PexelsVisualProvider:
    def __init__(self, http: HttpClient, api_key: str, query_builder: QueryBuilder) -> None:
        self._http = http
        self._key = api_key
        self._query = query_builder

    def _search(self, query: str) -> list[Any]:
        params = urlencode({"query": query, "orientation": "portrait", "per_page": PER_PAGE})
        resp = self._http.request(
            "GET",
            f"{SEARCH_URL}?{params}",
            headers={"Authorization": self._key},
            timeout_s=TIMEOUT_S,
        )
        if not resp.ok:
            log.warning("Pexels hata döndürdü", extra={"status": resp.status})
        raise_for_status(resp, "Pexels")
        data = resp.json()
        photos = data.get("photos") if isinstance(data, dict) else None
        return photos if isinstance(photos, list) else []

    def get_visual(self, *, description: str, style: VisualStyle, output_path: Path) -> Path:
        query = " ".join(filter(None, (self._query(description), STYLE_WORDS[style])))
        photos = self._search(query) if query else []
        if not photos and len(query.split()) > 2:
            photos = self._search(" ".join(query.split()[:2]))
        if not photos:
            raise AdapterInvalidOutput(f"Pexels'te sonuç yok: {query!r}")
        resp = self._http.request(
            "GET", image_url(pick(photos, description)), headers={}, timeout_s=TIMEOUT_S
        )
        raise_for_status(resp, "Pexels görsel")
        return to_frame(resp.body, output_path)
