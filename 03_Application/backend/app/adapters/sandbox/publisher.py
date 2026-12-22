"""Sandbox platform yayıncısı (SRS 6.3, FR-04, FR-12; Vision X4; T4.6).

Platform API sözleşmesini taklit eder; ağa çıkmaz.
- `authorize_url`: uygulamanın kendi sahte onay sayfasına (`/api/sandbox/oauth/authorize`)
  yönlendirir. Kullanıcı "İzin ver" deyince `redirect_uri?code=…&state=…` ile döner.
- `exchange_code`: kod → hesap bilgisi + erişim belirteci + son geçerlilik (60 gün).
  Kod, onay sayfasında seçilen sahte hesap adını taşır; aynı ad → aynı platform hesabı
  (FR-04c "aynı hesap başka kullanıcıda" senaryoları için).
- `upload`: hata enjeksiyonu (`faults.check_publish`: geçici 5xx/429/zaman aşımı, kalıcı
  4xx, sıradaki N çağrı kuyruğu), sonra sahte gönderi kimliği + URL.
"""

import base64
import binascii
import json
import re
import secrets
from dataclasses import dataclass
from datetime import timedelta
from pathlib import Path
from urllib.parse import urlencode

from app.adapters.base import AuthorizedAccount, PublishError, TokenGrant, UploadResult
from app.adapters.faults import FaultInjector
from app.clock import Clock
from app.enums import Platform

CONSENT_PATH = "/api/sandbox/oauth/authorize"
CODE_PREFIX = "sbx."
TOKEN_PREFIX = "sbx-tok."  # noqa: S105 — gizli değil, sahte belirteç öneki
TOKEN_LIFETIME = timedelta(days=60)
POST_URL = "https://sandbox.aivo.test/{platform}/{post_id}"
HANDLE_RE = re.compile(r"^[a-z0-9_.]{1,30}$")
DEFAULT_HANDLE = "aivo_demo"


class InvalidAuthorizationCode(PublishError):
    """Kod sandbox tarafından tanınmadı (kalıcı hata)."""

    def __init__(self) -> None:
        super().__init__("PLATFORM_4XX", transient=False)


def make_code(platform: Platform, handle: str) -> str:
    """Onay sayfasının ürettiği yetkilendirme kodu."""
    payload = json.dumps({"p": platform.value, "h": handle}, separators=(",", ":")).encode()
    return CODE_PREFIX + base64.urlsafe_b64encode(payload).decode().rstrip("=")


def parse_code(code: str) -> tuple[Platform, str]:
    if not code.startswith(CODE_PREFIX):
        raise InvalidAuthorizationCode
    body = code.removeprefix(CODE_PREFIX)
    try:
        data = json.loads(base64.urlsafe_b64decode(body + "=" * (-len(body) % 4)))
        platform, handle = Platform(data["p"]), str(data["h"])
    except (binascii.Error, ValueError, KeyError, TypeError):
        raise InvalidAuthorizationCode from None
    if not HANDLE_RE.match(handle):
        raise InvalidAuthorizationCode
    return platform, handle


@dataclass(frozen=True)
class SandboxUpload:
    platform: Platform
    post_id: str
    video_name: str
    caption: str
    title: str | None = None


class SandboxPlatformPublisher:
    def __init__(self, faults: FaultInjector, clock: Clock) -> None:
        self._faults = faults
        self._clock = clock
        self.uploads: list[SandboxUpload] = []  # test ve manuel inceleme için

    def authorize_url(self, *, platform: Platform, state: str, redirect_uri: str) -> str:
        query = urlencode(
            {"platform": platform.value, "state": state, "redirect_uri": redirect_uri}
        )
        return f"{CONSENT_PATH}?{query}"

    def exchange_code(
        self, *, platform: Platform, code: str, redirect_uri: str
    ) -> AuthorizedAccount:
        code_platform, handle = parse_code(code)
        if code_platform is not platform:
            raise InvalidAuthorizationCode
        return AuthorizedAccount(
            platform_account_id=f"{platform.value.lower()}-{handle}",
            handle=f"@{handle}",
            access_token=TOKEN_PREFIX + secrets.token_urlsafe(24),
            expires_at=self._clock.now() + TOKEN_LIFETIME,
        )

    def refresh(self, *, platform: Platform, refresh_token: str) -> TokenGrant:
        """Sandbox yenileme belirteci vermez (FR-22f); çağrılırsa kalıcı hata."""
        raise PublishError("PLATFORM_4XX", transient=False)

    def upload(
        self,
        *,
        platform: Platform,
        access_token: str,
        video_path: Path,
        caption: str,
        title: str | None = None,
    ) -> UploadResult:
        self._faults.check_publish()
        if not access_token.startswith(TOKEN_PREFIX):
            raise PublishError("PLATFORM_4XX", transient=False)  # geçersiz belirteç (BR-09)
        if not video_path.is_file():
            raise PublishError("PLATFORM_4XX", transient=False)
        post_id = f"sbx-{len(self.uploads) + 1:06d}"
        self.uploads.append(SandboxUpload(platform, post_id, video_path.name, caption, title))
        url = POST_URL.format(platform=platform.value.lower(), post_id=post_id)
        return UploadResult(platform_post_id=post_id, url=url)
