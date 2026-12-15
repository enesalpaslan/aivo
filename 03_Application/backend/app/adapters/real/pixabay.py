"""Pixabay görsel adaptörü: sahneye uygun gerçek stok görsel (K-75, K-76, CR-02).

Akış: sahnenin görsel tanımı → Gemini ile kısa İngilizce arama ifadesi (+ stil kelimesi)
→ Pixabay dikey görsel araması (stile göre foto veya illüstrasyon) → tanımın özetine göre
sonuçlardan biri seçilir (sahneler farklı görsel alsın, aynı tanım hep aynısını) →
1080×1920'ye kırpılıp PNG yazılır. Sonuç yoksa ifadenin ilk iki kelimesiyle bir kez daha
aranır; yine yoksa `AdapterInvalidOutput` (render `VISUAL_FAILED` olur).

Pixabay anahtarı adresin sorgu dizesinde gider (API böyle ister): adres hiçbir zaman
loglanmaz veya hata mesajına yazılmaz. Görsel yalnızca `pixabay.com` alan adlarından indirilir.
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

log = logging.getLogger("aivo.adapters.pixabay")

SEARCH_URL = "https://pixabay.com/api/"
IMAGE_DOMAIN = "pixabay.com"
TIMEOUT_S = 30.0
PER_PAGE = 10
WIDTH, HEIGHT = 1080, 1920
QUERY_MAX = 90  # Pixabay sınırı 100 karakter

# Stil → (Pixabay görsel türü, aramaya eklenecek kelime)
STYLES = {
    VisualStyle.REALISTIC: ("photo", ""),
    VisualStyle.ILLUSTRATION: ("illustration", ""),
    VisualStyle.MINIMAL: ("photo", "minimal"),
}

QueryBuilder = Callable[[str], str]


def gemini_query_builder(client: GeminiClient) -> QueryBuilder:
    """Türkçe/İngilizce görsel tanımı → 2–5 kelimelik İngilizce stok görsel arama ifadesi."""

    def build(description: str) -> str:
        data = client.generate_json(
            "Convert this short-video scene description into a stock photo search query: "
            "2-5 English words, concrete objects/setting, no brand names, no punctuation.\n"
            f"Description: {description}",
            QUERY_SCHEMA,
        )
        return clip(str(data.get("query", "")), QUERY_MAX)

    return build


def pick(hits: list[Any], description: str) -> dict[str, Any]:
    digest = hashlib.sha256(description.encode("utf-8")).digest()
    hit = hits[int.from_bytes(digest[:4], "big") % len(hits)]
    if not isinstance(hit, dict):
        raise AdapterInvalidOutput("Pixabay sonucu beklenen biçimde değil")
    return hit


def image_url(hit: dict[str, Any]) -> str:
    url = hit.get("largeImageURL") or hit.get("webformatURL")
    if not isinstance(url, str):
        raise AdapterInvalidOutput("Pixabay sonucunda görsel adresi yok")
    parts = urlsplit(url)
    host = parts.hostname or ""
    if parts.scheme != "https" or not (host == IMAGE_DOMAIN or host.endswith("." + IMAGE_DOMAIN)):
        raise AdapterInvalidOutput("beklenmeyen görsel adresi")
    return url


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


class PixabayVisualProvider:
    def __init__(self, http: HttpClient, api_key: str, query_builder: QueryBuilder) -> None:
        self._http = http
        self._key = api_key
        self._query = query_builder

    def _search(self, query: str, image_type: str) -> list[Any]:
        params = urlencode(
            {
                "key": self._key,
                "q": query,
                "image_type": image_type,
                "orientation": "vertical",
                "safesearch": "true",
                "per_page": PER_PAGE,
            }
        )
        resp = self._http.request("GET", f"{SEARCH_URL}?{params}", headers={}, timeout_s=TIMEOUT_S)
        if not resp.ok:
            log.warning("Pixabay hata döndürdü", extra={"status": resp.status})
        raise_for_status(resp, "Pixabay")
        data = resp.json()
        hits = data.get("hits") if isinstance(data, dict) else None
        return hits if isinstance(hits, list) else []

    def get_visual(self, *, description: str, style: VisualStyle, output_path: Path) -> Path:
        image_type, word = STYLES[style]
        query = " ".join(filter(None, (self._query(description), word)))
        hits = self._search(query, image_type) if query else []
        if not hits and len(query.split()) > 2:
            hits = self._search(" ".join(query.split()[:2]), image_type)
        if not hits:
            raise AdapterInvalidOutput(f"Pixabay'da sonuç yok: {query!r}")
        resp = self._http.request(
            "GET", image_url(pick(hits, description)), headers={}, timeout_s=TIMEOUT_S
        )
        raise_for_status(resp, "Pixabay görsel")
        return to_frame(resp.body, output_path)
