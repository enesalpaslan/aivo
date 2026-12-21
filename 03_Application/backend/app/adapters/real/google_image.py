"""Google sahne görseli adaptörü (FR-20(a), K-80, K-96; T22.2).

Akış: sahnenin görsel tanımı + görüntü tarzı → İngilizce yönergeli istem → Gemini görsel
modeli (`interactions` API, 9:16, 1K = 768×1376) → 1080×1920'ye ölçeklenip PNG yazılır.

Servis görsel içermeyen bir yanıt dönerse (içerik filtresi; reddin biçimi belgelerde
yazmıyor, K-96) sahne bir kez sadeleştirilmiş tanımla yeniden denenir; yine görsel yoksa
`AdapterInvalidOutput` (render `VISUAL_FAILED`). HTTP hatası `AdapterUnavailable` olur ve
yeniden denenmez (FR-20(f)). Mock'a düşülmez. API anahtarı başlıkta gider, adreste değil.
"""

import base64
import binascii
import json
import logging
import re
from pathlib import Path
from typing import Any

from app.adapters.base import AdapterInvalidOutput
from app.adapters.real.http import HttpClient, raise_for_status
from app.adapters.real.pixabay import to_frame
from app.enums import VisualStyle

log = logging.getLogger("aivo.adapters.google_image")

INTERACTIONS_URL = "https://generativelanguage.googleapis.com/v1beta/interactions"
API_REVISION = "2026-05-20"
TIMEOUT_S = 60.0
IMAGE_SIZE = "1K"  # büyük K zorunlu; 9:16'da 768×1376
SIMPLE_WORDS = 8

STYLE_HINTS = {
    VisualStyle.REALISTIC: "photorealistic photograph, natural light, shallow depth of field",
    VisualStyle.ILLUSTRATION: "colorful flat illustration, clean shapes, friendly look",
    VisualStyle.MINIMAL: "clean minimal composition, few objects, soft pastel tones, lots of space",
}


def build_prompt(description: str, style: VisualStyle) -> str:
    """Sahne tanımı → görsel istemi. Altyazı alt üçte bire konduğu için orası sade tutulur."""
    return (
        "Create a vertical 9:16 image for one scene of a short social media video "
        "for a small local business.\n"
        f"Scene: {description}\n"
        f"Style: {STYLE_HINTS[style]}.\n"
        "Follow the camera angle, lighting and colours given in the scene, if any.\n"
        "Rules: no text, letters, logos or watermarks anywhere in the image; "
        "keep the main subject in the upper two thirds and the bottom third calm and simple."
    )


def simplify(description: str) -> str:
    """Reddedilen sahne için sade tanım: konunun ilk cümlesinin ilk 8 kelimesi."""
    subject = description.split(" — ", 1)[0]  # T22.7 biçimi: konu — kamera; ışık; renkler
    first = re.split(r"(?<=[.!?])\s", " ".join(subject.split()), maxsplit=1)[0]
    return " ".join(first.rstrip(".!?").split()[:SIMPLE_WORDS])


def _is_output_step(step: Any) -> bool:
    return isinstance(step, dict) and step.get("type") == "model_output"


def _is_image(item: Any) -> bool:
    return isinstance(item, dict) and item.get("type") == "image" and bool(item.get("data"))


def _images(payload: Any) -> list[dict[str, Any]]:
    """Yalnızca `model_output` adımlarındaki görsel parçaları (düşünce adımları atlanır)."""
    steps = payload.get("steps") if isinstance(payload, dict) else None
    if not isinstance(steps, list):
        return []
    content = [
        item for step in filter(_is_output_step, steps) for item in step.get("content") or []
    ]
    return list(filter(_is_image, content))


def extract_image(payload: Any) -> bytes | None:
    """`steps[type=model_output].content[type=image].data` (base64) → bayt; görsel yoksa None."""
    images = _images(payload)
    if not images:
        return None
    try:
        return base64.b64decode(str(images[0]["data"]), validate=True)
    except (binascii.Error, ValueError):
        raise AdapterInvalidOutput("görsel verisi çözülemedi") from None


class GoogleImageProvider:
    def __init__(self, http: HttpClient, *, api_key: str, model: str) -> None:
        self._http = http
        self._key = api_key
        self._model = model

    def _generate(self, prompt: str) -> bytes | None:
        body = {
            "model": self._model,
            "input": prompt,
            "response_format": {"type": "image", "aspect_ratio": "9:16", "image_size": IMAGE_SIZE},
        }
        resp = self._http.request(
            "POST",
            INTERACTIONS_URL,
            headers={
                "x-goog-api-key": self._key,
                "Content-Type": "application/json",
                "Api-Revision": API_REVISION,
            },
            body=json.dumps(body).encode("utf-8"),
            timeout_s=TIMEOUT_S,
        )
        if not resp.ok:
            log.warning("Google görsel servisi hata döndürdü", extra={"status": resp.status})
        raise_for_status(resp, "Google görsel")
        return extract_image(resp.json())

    def get_visual(self, *, description: str, style: VisualStyle, output_path: Path) -> Path:
        data = self._generate(build_prompt(description, style))
        if data is None:
            log.info("görsel reddedildi; sade tanımla yeniden deneniyor")
            simple = f"{simplify(description)}. Keep it simple, safe and family-friendly."
            data = self._generate(build_prompt(simple, style))
        if data is None:
            raise AdapterInvalidOutput("görsel servisi sahneyi iki kez reddetti")
        return to_frame(data, output_path)
