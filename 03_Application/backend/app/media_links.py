"""Kısa ömürlü, imzalı medya bağlantıları (FR-22c, K-106, K-109).

Instagram Reels yalnızca herkese açık bir `video_url`'den video çeker. Video bu yüzden
`PUBLIC_BASE_URL` (https tüneli) üzerinden, tek dosyaya özel ve süreli bir bağlantıyla sunulur:
`<yol base64url>.<bitiş unix sn>.<HMAC-SHA256>`. Anahtar `SECRET_KEY`'den türetilir; bağlantı
başka dosyaya veya daha uzun süreye çevrilemez.
"""

import base64
import binascii
import hashlib
import hmac
from datetime import timedelta
from typing import TYPE_CHECKING

from app.clock import Clock

if TYPE_CHECKING:
    from app.config import Settings

DEFAULT_TTL = timedelta(hours=1)
_CONTEXT = b"aivo-media-link-v1"


def _b64(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode()


def _unb64(text: str) -> bytes:
    return base64.urlsafe_b64decode(text + "=" * (-len(text) % 4))


class MediaLinkSigner:
    def __init__(self, key: bytes, clock: Clock, ttl: timedelta = DEFAULT_TTL) -> None:
        self._key = hmac.new(key, _CONTEXT, hashlib.sha256).digest()
        self._clock = clock
        self._ttl = ttl

    @classmethod
    def from_settings(cls, settings: "Settings", clock: Clock) -> "MediaLinkSigner":
        return cls(settings.secret_key.get_secret_value().encode(), clock)

    def _mac(self, payload: str) -> str:
        return _b64(hmac.new(self._key, payload.encode(), hashlib.sha256).digest())

    def sign(self, relative_path: str) -> str:
        expires = int((self._clock.now() + self._ttl).timestamp())
        payload = f"{_b64(relative_path.encode())}.{expires}"
        return f"{payload}.{self._mac(payload)}"

    def verify(self, token: str) -> str | None:
        """Geçerliyse göreli yol; imza bozuk, süre dolmuş veya biçim yanlışsa None."""
        parts = token.split(".")
        if len(parts) != 3 or not parts[1].isdigit():
            return None
        payload = f"{parts[0]}.{parts[1]}"
        if not hmac.compare_digest(self._mac(payload), parts[2]):
            return None
        if self._clock.now().timestamp() > int(parts[1]):
            return None
        try:
            return _unb64(parts[0]).decode()
        except (binascii.Error, UnicodeDecodeError, ValueError):
            return None
