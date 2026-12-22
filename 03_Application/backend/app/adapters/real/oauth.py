"""Gerçek platform OAuth istemcileri ve yönlendirici yayıncı (FR-22a/b/e, BR-09, K-106, K-107).

Her platform için yetkilendirme adresi, kod → belirteç değişimi (+ hesap kimliği ve adı) ve
belirteç yenileme. Belirteç uç noktalarının hataları BR-09'a göre sınıflandırılır: 429 ve 5xx
geçici, diğer 4xx kalıcı (`PublishError`). Ağ hatası/zaman aşımı `HttpClient`'tan adaptör
istisnası olarak gelir; `guard.call_platform` onları geçici hataya çevirir.

Belirteç ve gizli değerler hiçbir zaman loglanmaz.
"""

from collections.abc import Mapping
from dataclasses import dataclass
from datetime import timedelta
from pathlib import Path
from typing import Any, Protocol
from urllib.parse import urlencode

from app.adapters.base import AuthorizedAccount, PublishError, TokenGrant, UploadResult
from app.adapters.real.http import HttpClient, HttpResponse
from app.clock import Clock
from app.enums import Platform

TIMEOUT_S = 20.0
FORM = {"Content-Type": "application/x-www-form-urlencoded"}


@dataclass(frozen=True)
class OAuthCredentials:
    client_id: str
    client_secret: str


class PlatformNotConfigured(Exception):
    """Bu platformun uygulama kimliği .env'de yok (GERÇEK modda bağlanamaz)."""


def platform_error(resp: HttpResponse) -> PublishError:
    """BR-09: 429 → PLATFORM_429, 5xx → PLATFORM_5XX (geçici); diğer 4xx kalıcı."""
    if resp.status == 429:
        return PublishError("PLATFORM_429", transient=True)
    if resp.status >= 500:
        return PublishError("PLATFORM_5XX", transient=True)
    return PublishError("PLATFORM_4XX", transient=False)


def json_body(resp: HttpResponse) -> dict[str, Any]:
    if not resp.ok:
        raise platform_error(resp)
    data = resp.json()
    if not isinstance(data, dict):
        raise PublishError("PLATFORM_4XX", transient=False)
    return data


def _field(data: Mapping[str, Any], key: str) -> str:
    value = data.get(key)
    if value is None or str(value).strip() == "":
        raise PublishError("PLATFORM_4XX", transient=False)  # beklenen alan yok: kalıcı
    return str(value)


def _seconds(data: Mapping[str, Any], key: str = "expires_in") -> timedelta:
    try:
        return timedelta(seconds=int(data[key]))
    except (KeyError, TypeError, ValueError):
        raise PublishError("PLATFORM_4XX", transient=False) from None


class OAuthProvider(Protocol):
    def authorize_url(self, state: str, redirect_uri: str) -> str: ...

    def exchange(self, code: str, redirect_uri: str) -> AuthorizedAccount: ...

    def refresh(self, refresh_token: str) -> TokenGrant: ...


class _Base:
    def __init__(self, http: HttpClient, creds: OAuthCredentials, clock: Clock) -> None:
        self._http = http
        self._creds = creds
        self._clock = clock

    def _post_form(self, url: str, fields: Mapping[str, str]) -> dict[str, Any]:
        body = urlencode(fields).encode()
        return json_body(
            self._http.request("POST", url, headers=FORM, body=body, timeout_s=TIMEOUT_S)
        )

    def _get(self, url: str, token: str | None = None) -> dict[str, Any]:
        headers = {"Authorization": f"Bearer {token}"} if token else {}
        return json_body(self._http.request("GET", url, headers=headers, timeout_s=TIMEOUT_S))


# --- YouTube (Google OAuth 2.0) -----------------------------------------------------


class YouTubeOAuth(_Base):
    AUTH_URL = "https://accounts.google.com/o/oauth2/v2/auth"
    TOKEN_URL = "https://oauth2.googleapis.com/token"  # noqa: S105 — adres, gizli değil
    CHANNELS_URL = "https://www.googleapis.com/youtube/v3/channels?part=snippet&mine=true"
    SCOPES = (
        "https://www.googleapis.com/auth/youtube.upload",
        "https://www.googleapis.com/auth/youtube.readonly",
    )

    def authorize_url(self, state: str, redirect_uri: str) -> str:
        query = {
            "client_id": self._creds.client_id,
            "redirect_uri": redirect_uri,
            "response_type": "code",
            "scope": " ".join(self.SCOPES),
            "access_type": "offline",  # yenileme belirteci için
            "prompt": "consent",  # yeniden bağlamada da yenileme belirteci gelsin
            "include_granted_scopes": "true",
            "state": state,
        }
        return f"{self.AUTH_URL}?{urlencode(query)}"

    def exchange(self, code: str, redirect_uri: str) -> AuthorizedAccount:
        token = self._post_form(
            self.TOKEN_URL,
            {
                "grant_type": "authorization_code",
                "code": code,
                "client_id": self._creds.client_id,
                "client_secret": self._creds.client_secret,
                "redirect_uri": redirect_uri,
            },
        )
        access = _field(token, "access_token")
        expires_at = self._clock.now() + _seconds(token)
        items = self._get(self.CHANNELS_URL, access).get("items")
        if not isinstance(items, list) or not items or not isinstance(items[0], dict):
            raise PublishError("PLATFORM_4XX", transient=False)  # hesapta YouTube kanalı yok
        channel = items[0]
        raw = channel.get("snippet")
        snippet: dict[str, Any] = raw if isinstance(raw, dict) else {}
        name = str(snippet.get("customUrl") or snippet.get("title") or "").strip()
        return AuthorizedAccount(
            platform_account_id=_field(channel, "id"),
            handle=name if name.startswith("@") else f"@{name}" if name else "@youtube",
            access_token=access,
            expires_at=expires_at,
            refresh_token=token.get("refresh_token"),
            scopes=token.get("scope"),
        )

    def refresh(self, refresh_token: str) -> TokenGrant:
        token = self._post_form(
            self.TOKEN_URL,
            {
                "grant_type": "refresh_token",
                "refresh_token": refresh_token,
                "client_id": self._creds.client_id,
                "client_secret": self._creds.client_secret,
            },
        )
        return TokenGrant(
            access_token=_field(token, "access_token"),
            expires_at=self._clock.now() + _seconds(token),
            refresh_token=token.get("refresh_token") or refresh_token,
        )


# --- Instagram (Instagram girişi) ---------------------------------------------------


class InstagramOAuth(_Base):
    """Kısa ömürlü belirteç (1 sa) hemen 60 günlük belirtece çevrilir. Instagram'da ayrı bir
    yenileme belirteci yoktur; geçerli uzun ömürlü belirteç kendini yeniler (K-107)."""

    AUTH_URL = "https://www.instagram.com/oauth/authorize"
    TOKEN_URL = "https://api.instagram.com/oauth/access_token"  # noqa: S105
    GRAPH = "https://graph.instagram.com"
    SCOPES = ("instagram_business_basic", "instagram_business_content_publish")

    def authorize_url(self, state: str, redirect_uri: str) -> str:
        query = {
            "client_id": self._creds.client_id,
            "redirect_uri": redirect_uri,
            "response_type": "code",
            "scope": ",".join(self.SCOPES),
            "state": state,
        }
        return f"{self.AUTH_URL}?{urlencode(query)}"

    def exchange(self, code: str, redirect_uri: str) -> AuthorizedAccount:
        short = self._post_form(
            self.TOKEN_URL,
            {
                "client_id": self._creds.client_id,
                "client_secret": self._creds.client_secret,
                "grant_type": "authorization_code",
                "redirect_uri": redirect_uri,
                "code": code.removesuffix("#_"),  # Instagram dönüşte koda "#_" ekler
            },
        )
        long_query = urlencode(
            {
                "grant_type": "ig_exchange_token",
                "client_secret": self._creds.client_secret,
                "access_token": _field(short, "access_token"),
            }
        )
        long = self._get(f"{self.GRAPH}/access_token?{long_query}")
        access = _field(long, "access_token")
        me = self._get(
            f"{self.GRAPH}/me?{urlencode({'fields': 'user_id,username', 'access_token': access})}"
        )
        permissions = short.get("permissions")
        return AuthorizedAccount(
            platform_account_id=_field(me, "user_id"),
            handle=f"@{_field(me, 'username')}",
            access_token=access,
            expires_at=self._clock.now() + _seconds(long),
            refresh_token=access,
            scopes=",".join(map(str, permissions)) if isinstance(permissions, list) else None,
        )

    def refresh(self, refresh_token: str) -> TokenGrant:
        query = urlencode({"grant_type": "ig_refresh_token", "access_token": refresh_token})
        data = self._get(f"{self.GRAPH}/refresh_access_token?{query}")
        access = _field(data, "access_token")
        return TokenGrant(
            access_token=access,
            expires_at=self._clock.now() + _seconds(data),
            refresh_token=access,
        )


# --- TikTok (Login Kit v2) ----------------------------------------------------------


class TikTokOAuth(_Base):
    AUTH_URL = "https://www.tiktok.com/v2/auth/authorize/"
    TOKEN_URL = "https://open.tiktokapis.com/v2/oauth/token/"  # noqa: S105
    USER_URL = "https://open.tiktokapis.com/v2/user/info/?fields=open_id,display_name"
    SCOPES = ("user.info.basic", "video.publish")
    PRIVATE_ONLY = "SELF_ONLY"

    def __init__(
        self, http: HttpClient, creds: OAuthCredentials, clock: Clock, *, audited: bool = False
    ) -> None:
        super().__init__(http, creds, clock)
        self._audited = audited

    def authorize_url(self, state: str, redirect_uri: str) -> str:
        query = {
            "client_key": self._creds.client_id,
            "scope": ",".join(self.SCOPES),
            "response_type": "code",
            "redirect_uri": redirect_uri,
            "state": state,
        }
        return f"{self.AUTH_URL}?{urlencode(query)}"

    def _token(self, fields: Mapping[str, str]) -> dict[str, Any]:
        return self._post_form(
            self.TOKEN_URL,
            {
                "client_key": self._creds.client_id,
                "client_secret": self._creds.client_secret,
                **fields,
            },
        )

    def exchange(self, code: str, redirect_uri: str) -> AuthorizedAccount:
        token = self._token(
            {"code": code, "grant_type": "authorization_code", "redirect_uri": redirect_uri}
        )
        access = _field(token, "access_token")
        data = self._get(self.USER_URL, access).get("data")
        user = data.get("user") if isinstance(data, dict) else None
        name = str(user.get("display_name") or "").strip() if isinstance(user, dict) else ""
        return AuthorizedAccount(
            platform_account_id=_field(token, "open_id"),
            handle=f"@{name}" if name else "@tiktok",
            access_token=access,
            expires_at=self._clock.now() + _seconds(token),
            refresh_token=_field(token, "refresh_token"),
            scopes=token.get("scope"),
            visibility_limit=None if self._audited else self.PRIVATE_ONLY,
        )

    def refresh(self, refresh_token: str) -> TokenGrant:
        token = self._token({"grant_type": "refresh_token", "refresh_token": refresh_token})
        return TokenGrant(
            access_token=_field(token, "access_token"),
            expires_at=self._clock.now() + _seconds(token),
            refresh_token=token.get("refresh_token") or refresh_token,
        )


# --- Yönlendirici yayıncı -----------------------------------------------------------


class Uploader(Protocol):
    def upload(
        self, *, access_token: str, video_path: Path, caption: str, title: str | None
    ) -> UploadResult: ...


class RealPlatformPublisher:
    """`PlatformPublisher`: her platformu kendi OAuth istemcisine ve yükleyicisine yönlendirir."""

    def __init__(
        self,
        providers: Mapping[Platform, OAuthProvider],
        uploaders: Mapping[Platform, Uploader] | None = None,
    ) -> None:
        self._providers = dict(providers)
        self._uploaders = dict(uploaders or {})

    @property
    def configured(self) -> set[Platform]:
        return set(self._providers)

    def _provider(self, platform: Platform) -> OAuthProvider:
        provider = self._providers.get(platform)
        if provider is None:
            raise PlatformNotConfigured(platform.value)
        return provider

    def authorize_url(self, *, platform: Platform, state: str, redirect_uri: str) -> str:
        return self._provider(platform).authorize_url(state, redirect_uri)

    def exchange_code(
        self, *, platform: Platform, code: str, redirect_uri: str
    ) -> AuthorizedAccount:
        return self._provider(platform).exchange(code, redirect_uri)

    def refresh(self, *, platform: Platform, refresh_token: str) -> TokenGrant:
        return self._provider(platform).refresh(refresh_token)

    def upload(
        self,
        *,
        platform: Platform,
        access_token: str,
        video_path: Path,
        caption: str,
        title: str | None = None,
    ) -> UploadResult:
        uploader = self._uploaders.get(platform)
        if uploader is None:
            raise PublishError("PLATFORM_4XX", transient=False)  # yükleyici yok: kalıcı
        return uploader.upload(
            access_token=access_token, video_path=video_path, caption=caption, title=title
        )
