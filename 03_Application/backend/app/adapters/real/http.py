"""Gerçek adaptörlerin ortak HTTPS istemcisi (K-75, CR-02).

Yeni bağımlılık eklememek için stdlib `urllib` kullanılır. Yalnızca `https` adreslerine
istek atılır. Ağ hatası/zaman aşımı adaptör istisnalarına çevrilir; HTTP hata kodları
yanıt olarak döner (yorumlamak çağıranın işidir). İstek başlıkları (API anahtarı)
hiçbir zaman loglanmaz veya hata mesajına yazılmaz.

Testlerde `HttpClient` Protocol'üne uyan sahte bir istemci verilir; testler ağa çıkmaz.
"""

import http.client
import json
import urllib.error
import urllib.request
from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Any, Protocol
from urllib.parse import urlsplit

from app.adapters.base import AdapterInvalidOutput, AdapterTimeout, AdapterUnavailable


@dataclass(frozen=True)
class HttpResponse:
    status: int
    body: bytes
    headers: Mapping[str, str] = field(default_factory=dict)  # anahtarlar küçük harf

    @property
    def ok(self) -> bool:
        return 200 <= self.status < 300

    def json(self) -> Any:
        try:
            return json.loads(self.body)
        except (ValueError, UnicodeDecodeError):
            raise AdapterInvalidOutput("yanıt JSON değil") from None


class HttpClient(Protocol):
    def request(
        self,
        method: str,
        url: str,
        *,
        headers: Mapping[str, str],
        body: bytes | None = None,
        timeout_s: float,
    ) -> HttpResponse: ...


# Bazı servisler (Pixabay/Cloudflare) `Python-urllib` kimliğini 403 ile engeller (K-76).
DEFAULT_USER_AGENT = "Mozilla/5.0 (compatible; demo-client/1.0)"


def ensure_https(url: str) -> None:
    if urlsplit(url).scheme != "https":
        raise ValueError("yalnızca https adreslerine istek atılır")


class UrllibHttpClient:
    """`urllib` ile HTTPS; ağ hatası → `AdapterUnavailable`, zaman aşımı → `AdapterTimeout`."""

    def request(
        self,
        method: str,
        url: str,
        *,
        headers: Mapping[str, str],
        body: bytes | None = None,
        timeout_s: float,
    ) -> HttpResponse:
        ensure_https(url)
        all_headers = {"User-Agent": DEFAULT_USER_AGENT, **headers}
        req = urllib.request.Request(url, data=body, headers=all_headers, method=method)  # noqa: S310 — https denetlendi
        try:
            with urllib.request.urlopen(req, timeout=timeout_s) as resp:  # noqa: S310  # nosec B310 — yalnızca https
                headers = {k.lower(): v for k, v in resp.headers.items()}
                return HttpResponse(status=resp.status, body=resp.read(), headers=headers)
        except urllib.error.HTTPError as exc:
            return HttpResponse(status=exc.code, body=exc.read() or b"")
        except TimeoutError:
            raise AdapterTimeout(f"{timeout_s} sn içinde yanıt yok") from None
        except urllib.error.URLError as exc:
            if isinstance(exc.reason, TimeoutError):
                raise AdapterTimeout(f"{timeout_s} sn içinde yanıt yok") from None
            raise AdapterUnavailable("servise bağlanılamadı") from None
        except (http.client.HTTPException, ConnectionError):
            # Sunucu yanıt vermeden bağlantıyı kapattı vb. (D-013): geçici, yeniden denenebilir
            raise AdapterUnavailable("bağlantı yanıtsız kapandı") from None


def raise_for_status(resp: HttpResponse, service: str) -> None:
    """2xx dışı yanıt → `AdapterUnavailable` (mesajda yalnızca servis adı ve durum kodu)."""
    if not resp.ok:
        raise AdapterUnavailable(f"{service} HTTP {resp.status}")
