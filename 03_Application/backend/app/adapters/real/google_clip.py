"""Açılış klibi adaptörü: Gemini Omni ile 9:16 kısa video (FR-20(b), K-96; T22.3).

Akış: ilk sahnenin görsel tanımı + görüntü tarzı → istem → `interactions` API
(`response_format`: video, 9:16, 720p, `duration` "6s", `delivery: "uri"`, `store: true`) →
yanıttaki dosya kimliği → `GET files/{id}` ile durum `ACTIVE` olana kadar sorgulanır
(5 sn arayla en fazla 60 kez ≈ 5 dk) → `files/{id}:download?alt=media` ile indirilir.
Servis videoyu doğrudan base64 döndürürse sorgulamadan yazılır.

Omni varsayılan olarak ses de üretir ve kapatma parametresi yoktur (K-96): istemde müzik ve
konuşma istenmez; ses kurguda tamamen kapatılır (T22.4). Hata eşleme: HTTP hatası
`AdapterUnavailable`, video yok/bozuk/`FAILED` `AdapterInvalidOutput`, süre dolması
`AdapterTimeout`. API anahtarı yalnızca başlıkta gider (adres loglanabilir).
"""

import base64
import binascii
import json
import logging
import re
import time
from collections.abc import Callable
from pathlib import Path
from typing import Any

from app.adapters.base import AdapterInvalidOutput, AdapterTimeout
from app.adapters.real.http import HttpClient, raise_for_status
from app.enums import VisualStyle

log = logging.getLogger("aivo.adapters.google_clip")

API_ROOT = "https://generativelanguage.googleapis.com/v1beta"
INTERACTIONS_URL = f"{API_ROOT}/interactions"
FILES_URL = f"{API_ROOT}/files"
API_REVISION = "2026-05-20"
CREATE_TIMEOUT_S = 300.0
REQUEST_TIMEOUT_S = 60.0
POLL_INTERVAL_S = 5.0
MAX_POLLS = 60
DURATION_RANGE = (4, 8)  # FR-20(b); Omni 3–15 sn destekler
_FILE_ID = re.compile(r"^(?:https://generativelanguage\.googleapis\.com/v1beta/)?files/([\w-]+)")

STYLE_HINTS = {
    VisualStyle.REALISTIC: "cinematic realistic footage, natural light, smooth slow camera move",
    VisualStyle.ILLUSTRATION: "colorful 2D animated illustration, gentle motion",
    VisualStyle.MINIMAL: "clean minimal scene, few objects, soft pastel tones, slow calm motion",
}


def build_clip_prompt(description: str, style: VisualStyle) -> str:
    return (
        "A short vertical opening shot for a small local business's social media video.\n"
        f"Scene: {description}\n"
        f"Look: {STYLE_HINTS[style]}. Single continuous shot.\n"
        "Follow the camera angle, lighting and colours given in the scene, if any.\n"
        "Rules: no text, letters, logos or watermarks; audio: soft ambient sound only, "
        "no music, no speech, no voice-over."
    )


def _video_item(payload: Any) -> dict[str, Any]:
    steps = payload.get("steps") if isinstance(payload, dict) else None
    for step in steps if isinstance(steps, list) else []:
        if not isinstance(step, dict) or step.get("type") != "model_output":
            continue
        for item in step.get("content") or []:
            if isinstance(item, dict) and item.get("type") == "video":
                return item
    raise AdapterInvalidOutput("yanıtta video yok")


def _decode(data: object) -> bytes:
    try:
        return base64.b64decode(str(data), validate=True)
    except (binascii.Error, ValueError):
        raise AdapterInvalidOutput("video verisi çözülemedi") from None


def _write_mp4(data: bytes, output_path: Path) -> Path:
    if b"ftyp" not in data[:64]:
        raise AdapterInvalidOutput("indirilen dosya MP4 değil")
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_bytes(data)
    return output_path


def file_id(uri: object) -> str:
    match = _FILE_ID.match(str(uri))
    if not match:
        raise AdapterInvalidOutput("beklenmeyen video adresi")
    return match.group(1)


class GoogleClipProvider:
    def __init__(
        self,
        http: HttpClient,
        *,
        api_key: str,
        model: str,
        sleep: Callable[[float], None] = time.sleep,
    ) -> None:
        self._http = http
        self._key = api_key
        self._model = model
        self._sleep = sleep

    def _headers(self) -> dict[str, str]:
        return {
            "x-goog-api-key": self._key,
            "Content-Type": "application/json",
            "Api-Revision": API_REVISION,
        }

    def _create(self, prompt: str, duration_s: int) -> dict[str, Any]:
        body = {
            "model": self._model,
            "input": prompt,
            "store": True,  # URI teslimi için zorunlu (dosya 48 saat saklanır)
            "response_format": {
                "type": "video",
                "aspect_ratio": "9:16",
                "resolution": "720p",
                "duration": f"{duration_s}s",
                "delivery": "uri",
            },
        }
        resp = self._http.request(
            "POST",
            INTERACTIONS_URL,
            headers=self._headers(),
            body=json.dumps(body).encode("utf-8"),
            timeout_s=CREATE_TIMEOUT_S,
        )
        raise_for_status(resp, "Google video")
        return _video_item(resp.json())

    def _wait_active(self, fid: str) -> None:
        for attempt in range(MAX_POLLS):
            if attempt:
                self._sleep(POLL_INTERVAL_S)
            resp = self._http.request(
                "GET", f"{FILES_URL}/{fid}", headers=self._headers(), timeout_s=REQUEST_TIMEOUT_S
            )
            raise_for_status(resp, "Google dosya")
            data = resp.json()
            state = data.get("state") if isinstance(data, dict) else None
            if state == "ACTIVE":
                return
            if state == "FAILED":
                raise AdapterInvalidOutput("video dosyası hazırlanamadı")
        raise AdapterTimeout("video dosyası zamanında hazır olmadı")

    def _download(self, fid: str) -> bytes:
        resp = self._http.request(
            "GET",
            f"{FILES_URL}/{fid}:download?alt=media",
            headers=self._headers(),
            timeout_s=REQUEST_TIMEOUT_S,
        )
        raise_for_status(resp, "Google dosya indirme")
        return resp.body

    def generate_clip(
        self, *, description: str, style: VisualStyle, duration_s: int, output_path: Path
    ) -> Path:
        low, high = DURATION_RANGE
        if not low <= duration_s <= high:
            raise ValueError(f"klip süresi {low}–{high} sn olmalı")
        item = self._create(build_clip_prompt(description, style), duration_s)
        if item.get("data"):
            return _write_mp4(_decode(item["data"]), output_path)
        fid = file_id(item.get("uri"))
        self._wait_active(fid)
        return _write_mp4(self._download(fid), output_path)
