"""NFR-04 erişim matrisi: gerçek uygulamadaki **tüm** korumalı uç noktalar.

Uç nokta listesi OpenAPI şemasından okunur; yeni bir uç nokta eklendiğinde
ROLES tablosuna yazılmadıkça `test_every_route_is_classified` kırmızı olur.
Her korumalı uç nokta için: belirteçsiz → 401, yanlış rol → 403, doğru rol → 401/403 değil.
"""

import re
from datetime import UTC, datetime, timedelta
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import update

from app.enums import (
    ApprovalMode,
    Language,
    NotificationType,
    Platform,
    PostStatus,
    ProjectStatus,
    Role,
    SeriesStatus,
    TopicStatus,
    TrendStatus,
    VisualStyle,
    Voice,
)
from app.models.auth_session import AuthSession
from app.models.brand_profile import BrandProfile
from app.models.notification import Notification
from app.models.post import ScheduledPost
from app.models.project import VideoProject
from app.models.series import Series, SeriesTopic
from app.models.social_account import SocialAccount
from app.models.trend import TrendIdea, TrendReport
from tests.factories import add_user, auth_header

PUBLIC = {
    ("GET", "/api/health"),
    ("GET", "/api/system/info"),  # FR-25(a): çalışma modu, giriş gerekmez
    ("POST", "/api/auth/register"),
    ("POST", "/api/auth/login"),
    # Sandbox platformunun sahte onay sayfası: platformun sayfasıdır, AIVO oturumu istemez (T4.6)
    ("GET", "/api/sandbox/oauth/authorize"),
    ("GET", "/api/sandbox/oauth/decision"),
    # FR-22a: platform dönüşü, kullanıcıyı state belirler (K-107)
    ("GET", "/api/social/callback/{platform}"),
    # FR-22c: Instagram'ın çektiği imzalı, süreli video bağlantısı (K-109)
    ("GET", "/api/public/media/{token}"),
}
BOTH = frozenset({Role.BUSINESS, Role.ADMIN})
ROLES: dict[tuple[str, str], frozenset[Role]] = {
    ("POST", "/api/auth/logout"): BOTH,
    ("GET", "/api/auth/me"): BOTH,
    ("GET", "/api/brand-profile"): frozenset({Role.BUSINESS}),
    ("PUT", "/api/brand-profile"): frozenset({Role.BUSINESS}),
    ("POST", "/api/projects"): frozenset({Role.BUSINESS}),
    ("GET", "/api/projects"): frozenset({Role.BUSINESS}),
    ("GET", "/api/me/quota"): frozenset({Role.BUSINESS}),
    ("GET", "/api/social-accounts"): frozenset({Role.BUSINESS}),
    ("POST", "/api/trends"): frozenset({Role.BUSINESS}),
    ("GET", "/api/trends"): frozenset({Role.BUSINESS}),
    ("GET", "/api/trends/{report_id}"): frozenset({Role.BUSINESS}),
    ("POST", "/api/trends/ideas/{idea_id}/project"): frozenset({Role.BUSINESS}),
    ("POST", "/api/trends/ideas/{idea_id}/series-topic"): frozenset({Role.BUSINESS}),
    ("POST", "/api/social-accounts/connect"): frozenset({Role.BUSINESS}),
    ("GET", "/api/social-accounts/callback"): frozenset({Role.BUSINESS}),
    ("DELETE", "/api/social-accounts/{account_id}"): frozenset({Role.BUSINESS}),
    ("POST", "/api/posts"): frozenset({Role.BUSINESS}),
    ("POST", "/api/series"): frozenset({Role.BUSINESS}),
    ("GET", "/api/series"): frozenset({Role.BUSINESS}),
    ("GET", "/api/series/{series_id}"): frozenset({Role.BUSINESS}),
    ("PATCH", "/api/series/{series_id}"): frozenset({Role.BUSINESS}),
    ("POST", "/api/series/{series_id}/activate"): frozenset({Role.BUSINESS}),
    ("POST", "/api/series/{series_id}/pause"): frozenset({Role.BUSINESS}),
    ("POST", "/api/series/{series_id}/stop"): frozenset({Role.BUSINESS}),
    ("GET", "/api/series/{series_id}/runs"): frozenset({Role.BUSINESS}),
    ("GET", "/api/notifications"): frozenset({Role.BUSINESS}),
    ("GET", "/api/admin/users"): frozenset({Role.ADMIN}),
    ("PATCH", "/api/admin/users/{user_id}"): frozenset({Role.ADMIN}),
    ("POST", "/api/notifications/{notification_id}/read"): frozenset({Role.BUSINESS}),
    ("GET", "/api/series/{series_id}/topics"): frozenset({Role.BUSINESS}),
    ("POST", "/api/series/{series_id}/topics"): frozenset({Role.BUSINESS}),
    ("PATCH", "/api/series/{series_id}/topics/{topic_id}"): frozenset({Role.BUSINESS}),
    ("DELETE", "/api/series/{series_id}/topics/{topic_id}"): frozenset({Role.BUSINESS}),
    ("POST", "/api/series/{series_id}/topics/suggest"): frozenset({Role.BUSINESS}),
    ("GET", "/api/posts"): frozenset({Role.BUSINESS}),
    ("GET", "/api/posts/{post_id}"): frozenset({Role.BUSINESS}),
    ("PATCH", "/api/posts/{post_id}"): frozenset({Role.BUSINESS}),
    ("POST", "/api/posts/{post_id}/cancel"): frozenset({Role.BUSINESS}),
    ("POST", "/api/posts/{post_id}/approve"): frozenset({Role.BUSINESS}),
    ("POST", "/api/posts/{post_id}/reject"): frozenset({Role.BUSINESS}),
    ("GET", "/api/projects/{project_id}"): frozenset({Role.BUSINESS}),
    ("POST", "/api/projects/{project_id}/script"): frozenset({Role.BUSINESS}),
    ("POST", "/api/projects/{project_id}/script/manual"): frozenset({Role.BUSINESS}),
    ("PUT", "/api/projects/{project_id}/script"): frozenset({Role.BUSINESS}),
    ("POST", "/api/projects/{project_id}/render"): frozenset({Role.BUSINESS}),
    ("GET", "/api/projects/{project_id}/cost-estimate"): frozenset({Role.BUSINESS}),
    ("GET", "/api/projects/{project_id}/video"): frozenset({Role.BUSINESS}),
    ("POST", "/api/projects/{project_id}/captions/generate"): frozenset({Role.BUSINESS}),
    ("PUT", "/api/projects/{project_id}/captions/{platform}"): frozenset({Role.BUSINESS}),
}
EMAILS = {Role.BUSINESS: "elif@kahveci.test", Role.ADMIN: "admin@aivo.test"}


def _url(path: str) -> str:
    return re.sub(r"\{[^}]+\}", "1", path)


@pytest.mark.req("NFR-04", "FR-03")
def test_every_route_is_classified(client: TestClient) -> None:
    paths = client.get("/openapi.json").json()["paths"]
    actual = {(m.upper(), p) for p, ops in paths.items() for m in ops}
    assert actual == PUBLIC | set(ROLES), "Yeni uç noktayı PUBLIC veya ROLES tablosuna ekleyin"


@pytest.mark.req("NFR-04")
@pytest.mark.parametrize(("method", "path"), sorted(ROLES))
def test_without_token_is_401(client: TestClient, method: str, path: str) -> None:
    resp = client.request(method, _url(path))
    assert resp.status_code == 401
    assert resp.json()["error"]["code"] == "UNAUTHENTICATED"


@pytest.mark.req("NFR-04", "FR-03")
@pytest.mark.parametrize(
    ("method", "path", "role"),
    [(m, p, r) for (m, p), allowed in sorted(ROLES.items()) for r in Role],
)
def test_role_matrix(client: TestClient, method: str, path: str, role: Role) -> None:
    add_user(client, EMAILS[role], role=role)
    resp = client.request(method, _url(path), headers=auth_header(client, EMAILS[role]))
    if role in ROLES[(method, path)]:
        assert resp.status_code not in (401, 403), resp.text
    else:
        assert resp.status_code == 403
        assert resp.json()["error"]["code"] == "FORBIDDEN"


# --- NFR-04a: geçersiz / süresi dolmuş / çıkış yapılmış belirteç → 401 (T16.2) ---------

BAD_TOKENS = ("invalid", "expired", "logged_out")


def _bad_header(client: TestClient, kind: str, role: Role) -> dict[str, str]:
    if kind == "invalid":
        return {"Authorization": "Bearer gecersiz-belirtec-123"}
    add_user(client, EMAILS[role], role=role)
    header = auth_header(client, EMAILS[role])
    if kind == "logged_out":
        assert client.post("/api/auth/logout", headers=header).status_code == 204
    else:
        with client.app.state.session_factory() as s:  # type: ignore[attr-defined]
            s.execute(
                update(AuthSession).values(expires_at=datetime.now(UTC) - timedelta(seconds=1))
            )
            s.commit()
    return header


@pytest.mark.req("NFR-04", "FR-02")
@pytest.mark.parametrize("kind", BAD_TOKENS)
@pytest.mark.parametrize(("method", "path"), sorted(ROLES))
def test_bad_token_is_401(client: TestClient, method: str, path: str, kind: str) -> None:
    role = sorted(ROLES[(method, path)])[0]
    resp = client.request(method, _url(path), headers=_bad_header(client, kind, role))
    assert resp.status_code == 401, resp.text
    assert resp.json()["error"]["code"] == "UNAUTHENTICATED"


# --- NFR-04b: başka hesabın kaynağı → 404 (T16.2) --------------------------------------

# Yalnızca yöneticiye ait, sahiplik içermeyen uç nokta (her hesabı yönetir).
NOT_OWNED = {("PATCH", "/api/admin/users/{user_id}")}
OWNED = sorted(k for k in ROLES if "{" in k[1] and k not in NOT_OWNED)
VICTIM, ATTACKER = "kurban@isletme.test", "saldirgan@isletme.test"
# Gövdesi şema doğrulamasından geçmesi gereken uçlar: geçerli biçimde, kaynak kimliği 1.
BODIES: dict[tuple[str, str], Any] = {
    ("PATCH", "/api/posts/{post_id}"): {"scheduled_at": "2027-02-01T10:00:00Z"},
    ("POST", "/api/projects/{project_id}/script/manual"): {
        "title": "Başlık",
        "scenes": [{"narration": "Anlatım", "visual_description": "Görsel"}],
    },
    ("PUT", "/api/projects/{project_id}/script"): {
        "title": "Başlık",
        "scenes": [{"narration": "Anlatım", "visual_description": "Görsel"}],
    },
    ("PUT", "/api/projects/{project_id}/captions/{platform}"): {"text": "x", "hashtags": []},
    ("POST", "/api/series/{series_id}/topics"): {"text": "Yeni bir konu metni"},
    ("POST", "/api/trends/ideas/{idea_id}/series-topic"): {"series_id": 1},
    ("POST", "/api/trends/ideas/{idea_id}/project"): {
        "target_platforms": ["YOUTUBE_SHORTS"],
        "language": "TR",
        "voice": "TR_FEMALE",
        "visual_style": "MINIMAL",
        "target_duration": 30,
    },
    ("PATCH", "/api/series/{series_id}/topics/{topic_id}"): {"position": 1},
    ("PATCH", "/api/series/{series_id}"): {"name": "Yeni ad"},
}


def _profile(user_id: int, now: datetime) -> BrandProfile:
    return BrandProfile(
        user_id=user_id,
        business_name="İşletme",
        sector="FOOD_BEVERAGE",
        audience="Kahve severler",
        tone="FRIENDLY",
        cta=None,
        banned_words=[],
        created_at=now,
        updated_at=now,
    )


def _victim_world(client: TestClient) -> None:
    """Kurbanın her kaynak türünden bir kaydı; hepsinin kimliği 1 (boş veritabanı)."""
    victim = add_user(client, VICTIM)
    attacker = add_user(client, ATTACKER)
    now = datetime.now(UTC)
    with client.app.state.session_factory() as s:  # type: ignore[attr-defined]
        s.add_all([_profile(victim, now), _profile(attacker, now)])
        s.add(TrendReport(user_id=victim, status=TrendStatus.COMPLETED, started_at=now))
        s.flush()
        s.add(
            TrendIdea(
                report_id=1,
                title="Kurbanın fikri",
                hook="Kanca cümlesi",
                outline=["a", "b", "c"],
                source_video_ids=[],
            )
        )
        project = VideoProject(
            user_id=victim,
            topic="Kahve",
            target_platforms=[Platform.INSTAGRAM_REELS],
            language=Language.TR,
            voice=Voice.TR_FEMALE,
            visual_style=VisualStyle.MINIMAL,
            target_duration=30,
            status=ProjectStatus.RENDERED,
            video_path="videos/v.mp4",
            video_duration=30.0,
            created_at=now,
            updated_at=now,
        )
        account = SocialAccount(
            user_id=victim,
            platform=Platform.INSTAGRAM_REELS,
            platform_account_id="ig-1",
            handle="@kurban",
            token_encrypted="v1:x",
            token_expires_at=now + timedelta(days=60),
            created_at=now,
        )
        s.add_all([project, account])
        s.flush()
        series = Series(
            user_id=victim,
            name="Seri",
            pillar="Kahve",
            social_account_id=account.id,
            days=["TUE"],
            time="18:00",
            language=Language.TR,
            voice=Voice.TR_FEMALE,
            visual_style=VisualStyle.MINIMAL,
            target_duration=30,
            approval_mode=ApprovalMode.MANUAL_APPROVAL,
            status=SeriesStatus.PAUSED,
            created_at=now,
            updated_at=now,
        )
        s.add(series)
        s.flush()
        s.add_all(
            [
                ScheduledPost(
                    project_id=project.id,
                    social_account_id=account.id,
                    platform=Platform.INSTAGRAM_REELS,
                    account_handle="@kurban",
                    scheduled_at=now + timedelta(days=3),
                    caption_text="Kahve",
                    status=PostStatus.PENDING_APPROVAL,
                    created_at=now,
                ),
                SeriesTopic(
                    series_id=series.id,
                    text="Kurbanın konusu",
                    position=0,
                    status=TopicStatus.QUEUED,
                    created_at=now,
                ),
                Notification(
                    user_id=victim,
                    type=NotificationType.RENDER_SUCCEEDED,
                    related_id=project.id,
                    created_at=now,
                    read_at=None,
                ),
            ]
        )
        s.commit()


def _owned_url(path: str) -> str:
    return re.sub(r"\{[^}]+\}", "1", path.replace("{platform}", "INSTAGRAM_REELS"))


@pytest.mark.req("NFR-04")
@pytest.mark.parametrize(("method", "path"), OWNED)
def test_other_accounts_resource_is_404(client: TestClient, method: str, path: str) -> None:
    _victim_world(client)
    body = BODIES.get((method, path))
    resp = client.request(
        method, _owned_url(path), json=body, headers=auth_header(client, ATTACKER)
    )
    assert resp.status_code == 404, resp.text
    assert resp.json()["error"]["code"] == "NOT_FOUND"
    # Aynı istek sahibinde 404 değildir: 404 kaynağın başkasına ait olmasındandır.
    resp = client.request(method, _owned_url(path), json=body, headers=auth_header(client, VICTIM))
    assert resp.status_code != 404 or path.endswith("/video"), resp.text


@pytest.mark.req("NFR-04")
@pytest.mark.parametrize(
    ("method", "url", "body"),
    [
        ("GET", "/api/posts?series_id=1", None),
        (
            "POST",
            "/api/posts",
            {"project_id": 1, "social_account_id": 1, "scheduled_at": "2027-02-01T10:00:00Z"},
        ),
    ],
)
def test_other_accounts_ids_in_query_or_body_are_404(
    client: TestClient, method: str, url: str, body: Any
) -> None:
    _victim_world(client)
    resp = client.request(method, url, json=body, headers=auth_header(client, ATTACKER))
    assert (resp.status_code, resp.json()["error"]["code"]) == (404, "NOT_FOUND")


@pytest.mark.req("NFR-04")
def test_ownership_matrix_covers_every_id_route() -> None:
    """Kimlik içeren her korumalı uç nokta ya sahiplik matrisinde ya da NOT_OWNED'da."""
    with_ids = {k for k in ROLES if "{" in k[1]}
    assert with_ids == set(OWNED) | NOT_OWNED
