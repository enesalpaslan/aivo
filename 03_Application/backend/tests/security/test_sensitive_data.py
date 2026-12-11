"""NFR-03: hassas veri koruması — uçtan uca tarama (T16.3).

Gerçek uygulama (bellek içi DB, dosyaya JSON log) üzerinde bir kullanıcının tipik akışı
yürütülür: kayıt, yanlış/doğru giriş, marka profili, proje + senaryo, sosyal hesap bağlama
(sandbox OAuth), elle yayın, zamanlayıcının yayını yüklemesi (belirteç çözülür ve adaptöre
gider), çıkış. Ardından üç kabul ölçütü ölçülür:
1. Veritabanında düz metin parola ve düz metin belirteç sayısı = 0.
2. Hiçbir API yanıtında parola, parola özeti veya sosyal hesap belirteci yok.
3. Log dosyalarında parola / oturum belirteci / sosyal hesap belirteci eşleşmesi = 0.
"""

import json
from collections.abc import Iterator
from datetime import timedelta
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select

from app.config import PublishFault
from app.db import Base
from app.enums import PostStatus
from app.main import create_app
from app.models.post import ScheduledPost
from app.models.project import VideoProject
from app.models.social_account import SocialAccount
from app.models.user import User
from app.security import BCRYPT_COST, TokenCipher
from tests.api.test_social_accounts_api import _connect
from tests.conftest import make_settings

pytestmark = pytest.mark.req("NFR-03")

PASSWORD = "GizliKahve2026!"
EMAIL = "elif@kahveci.test"
# `token` yalnızca giriş/kayıt yanıtında, kullanıcının kendi oturum belirteci olarak döner.
SESSION_TOKEN_ENDPOINTS = {"/api/auth/login", "/api/auth/register"}
FORBIDDEN_KEYS = {"password", "password_hash", "token_encrypted", "access_token", "refresh_token"}


class Recorder:
    """Tüm istek/yanıtları kaydeden ince sarmalayıcı."""

    def __init__(self, client: TestClient) -> None:
        self.client = client
        self.responses: list[tuple[str, Any]] = []

    def __call__(self, method: str, url: str, **kw: Any) -> Any:
        resp = self.client.request(method, url, **kw)
        self.responses.append((url.split("?")[0], resp))
        return resp


def _keys(value: Any) -> Iterator[str]:
    if isinstance(value, dict):
        for k, v in value.items():
            yield k
            yield from _keys(v)
    elif isinstance(value, list):
        for v in value:
            yield from _keys(v)


@pytest.fixture
def world(tmp_path: Path) -> Iterator[dict[str, Any]]:
    settings = make_settings(tmp_path)
    app = create_app(settings)
    Base.metadata.create_all(app.state.engine)
    with TestClient(app) as client:
        call = Recorder(client)
        assert (
            call(
                "POST", "/api/auth/register", json={"email": EMAIL, "password": PASSWORD}
            ).status_code
            == 201
        )
        call("POST", "/api/auth/login", json={"email": EMAIL, "password": "YanlisParola1"})
        token = call("POST", "/api/auth/login", json={"email": EMAIL, "password": PASSWORD}).json()[
            "token"
        ]
        h = {"Authorization": f"Bearer {token}"}
        call(
            "PUT",
            "/api/brand-profile",
            headers=h,
            json={
                "business_name": "Moda Kahve",
                "sector": "FOOD_BEVERAGE",
                "audience": "Kahve severler",
                "tone": "FRIENDLY",
                "cta": "Bekleriz",
                "banned_words": [],
            },
        )
        project = call(
            "POST",
            "/api/projects",
            headers=h,
            json={
                "topic": "Filtre kahve nasıl demlenir",
                "target_platforms": ["INSTAGRAM_REELS"],
                "language": "TR",
                "voice": "TR_FEMALE",
                "visual_style": "MINIMAL",
                "target_duration": 30,
            },
        ).json()
        call("POST", f"/api/projects/{project['id']}/script", headers=h)
        status, _ = _connect(client, h)
        assert status == 200
        for url in ("/api/social-accounts", "/api/auth/me", "/api/projects", "/api/me/quota"):
            call("GET", url, headers=h)

        # Elle yayın: proje render edilmiş sayılır; zamanlayıcı yükleme yapar (belirteç çözülür).
        factory = app.state.session_factory
        media = settings.media_dir
        (media / "videos").mkdir(parents=True, exist_ok=True)
        (media / "videos" / "v.mp4").write_bytes(b"mp4")
        now = app.state.clock.now()
        with factory() as s:
            p = s.get_one(VideoProject, project["id"])
            p.status, p.video_path, p.video_duration = "RENDERED", "videos/v.mp4", 30.0
            account = s.scalars(select(SocialAccount)).one()
            s.add(
                ScheduledPost(
                    project_id=p.id,
                    social_account_id=account.id,
                    platform=account.platform,
                    account_handle=account.handle,
                    scheduled_at=now - timedelta(minutes=1),
                    caption_text="Kahve",
                    status=PostStatus.SCHEDULED,
                    created_at=now,
                )
            )
            s.commit()
        # 1. deneme geçici hata (log'a uyarı düşer), 2. deneme başarılı.
        app.state.adapters.faults.queue_publish([PublishFault.SERVER_ERROR])
        app.state.jobs.run_pending()
        with factory() as s:
            post = s.scalars(select(ScheduledPost)).one()
            assert post.status is PostStatus.RETRY_WAIT
            post.next_attempt_at = now - timedelta(seconds=1)
            s.commit()
        app.state.jobs.run_pending()
        posts = call("GET", "/api/posts", headers=h).json()["items"]
        assert posts[0]["status"] == "PUBLISHED"  # belirteç gerçekten kullanıldı
        call("POST", "/api/auth/logout", headers=h)
        call("GET", "/api/auth/me", headers=h)  # çıkış sonrası 401

        with factory() as s:
            account = s.scalars(select(SocialAccount)).one()
            social_token = TokenCipher.from_settings(settings).decrypt(account.token_encrypted)
        yield {
            "app": app,
            "settings": settings,
            "calls": call,
            "session_token": token,
            "social_token": social_token,
        }


def _db_strings(app: Any) -> list[tuple[str, str, str]]:
    out = []
    with app.state.engine.connect() as conn:
        for table in Base.metadata.sorted_tables:
            for row in conn.execute(table.select()).mappings():
                for col, value in row.items():
                    if value is not None:
                        out.append((table.name, col, str(value)))
    return out


def test_database_has_no_plaintext_secrets(world: dict[str, Any]) -> None:
    secrets = [PASSWORD, world["session_token"], world["social_token"]]
    leaks = [(t, c) for t, c, v in _db_strings(world["app"]) for x in secrets if x in v]
    assert leaks == []
    with world["app"].state.session_factory() as s:
        user = s.scalars(select(User)).one()
        account = s.scalars(select(SocialAccount)).one()
    # (a) bcrypt, tuzlu, maliyet ≥ 10
    assert user.password_hash.startswith("$2b$")
    assert int(user.password_hash.split("$")[2]) == BCRYPT_COST >= 10
    # (b) doğrulamalı şifreleme: çözülür; aynı düz metin iki kez farklı şifrelenir (rastgele nonce)
    cipher = TokenCipher.from_settings(world["settings"])
    assert cipher.decrypt(account.token_encrypted) == world["social_token"]
    assert cipher.encrypt(world["social_token"]) != cipher.encrypt(world["social_token"])


def test_no_secret_in_any_api_response(world: dict[str, Any]) -> None:
    calls: Recorder = world["calls"]
    hidden = [PASSWORD, world["social_token"]]
    with world["app"].state.session_factory() as s:
        hidden.append(s.scalars(select(User)).one().password_hash)
        hidden.append(s.scalars(select(SocialAccount)).one().token_encrypted)
    assert len(calls.responses) >= 12
    for path, resp in calls.responses:
        for secret in hidden:
            assert secret not in resp.text, path
        if resp.headers.get("content-type", "").startswith("application/json") and resp.content:
            keys = set(_keys(resp.json()))
            assert not keys & FORBIDDEN_KEYS, (path, keys & FORBIDDEN_KEYS)
            if path not in SESSION_TOKEN_ENDPOINTS:
                assert "token" not in keys, path
                assert world["session_token"] not in resp.text, path


def test_logs_have_no_secret(world: dict[str, Any]) -> None:
    log_dir: Path = world["settings"].log_dir
    files = list(log_dir.glob("*.log*"))
    assert files, "log dosyası oluşmalı"
    text = "\n".join(f.read_text(encoding="utf-8") for f in files)
    assert text.strip(), "log boş olmamalı"
    for line in text.splitlines():
        json.loads(line)  # JSON satırları
    with world["app"].state.session_factory() as s:
        password_hash = s.scalars(select(User)).one().password_hash
    for secret in (PASSWORD, world["session_token"], world["social_token"], password_hash):
        assert secret not in text
