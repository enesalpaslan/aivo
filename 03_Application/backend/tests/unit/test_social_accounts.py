"""T8.1 — sosyal hesap durumu ve bağlama kuralları (FR-04a–c, NFR-03b)."""

from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.adapters.base import AuthorizedAccount
from app.clock import Clock, FakeClock
from app.enums import AccountStatus, Platform, Role
from app.errors import AppError
from app.models.social_account import OAuthState, SocialAccount
from app.models.user import User
from app.security import TokenCipher
from app.services.social_accounts import (
    STATE_TTL,
    account_status,
    begin_connect,
    complete_connect,
    connect_account,
)

T0 = datetime(2027, 1, 10, 9, 0, tzinfo=UTC)
KEY = bytes(range(32))
pytestmark = pytest.mark.req("FR-04")


def _user(db: Session, email: str) -> User:
    user = User(email=email, password_hash="x", role=Role.BUSINESS, created_at=T0)
    db.add(user)
    db.flush()
    return user


def _auth(
    handle: str = "modakahve",
    token: str = "sbx-tok.A",  # noqa: S107 — sahte sandbox belirteci
    days: int = 60,
) -> AuthorizedAccount:
    return AuthorizedAccount(
        platform_account_id=f"instagram_reels-{handle}",
        handle=f"@{handle}",
        access_token=token,
        expires_at=T0 + timedelta(days=days),
    )


class FakePublisher:
    def __init__(self, auth: AuthorizedAccount | Exception) -> None:
        self.auth = auth
        self.calls: list[dict[str, object]] = []

    def authorize_url(self, *, platform: Platform, state: str, redirect_uri: str) -> str:
        return f"/consent?platform={platform.value}&state={state}&redirect_uri={redirect_uri}"

    def exchange_code(
        self, *, platform: Platform, code: str, redirect_uri: str
    ) -> AuthorizedAccount:
        self.calls.append({"platform": platform, "code": code, "redirect_uri": redirect_uri})
        if isinstance(self.auth, Exception):
            raise self.auth
        return self.auth


# --- Durum türetme (FR-04b) — sınır değer ------------------------------------


@pytest.mark.parametrize(
    ("offset", "expected"),
    [
        (timedelta(seconds=-1), AccountStatus.ACTIVE),
        (timedelta(0), AccountStatus.ACTIVE),
        (timedelta(seconds=1), AccountStatus.EXPIRED),
    ],
)
def test_status_derived_from_expiry(offset: timedelta, expected: AccountStatus) -> None:
    account = SocialAccount(token_expires_at=T0)
    assert account_status(account, T0 + offset) is expected


# --- Bağlama kuralları (FR-04c) — karar tablosu -------------------------------


def test_new_account_stored_encrypted(db: Session) -> None:
    clock, cipher = FakeClock(T0), TokenCipher(KEY)
    user = _user(db, "elif@kahveci.test")
    account = connect_account(db, clock, cipher, user, Platform.INSTAGRAM_REELS, _auth())
    assert account.handle == "@modakahve"
    assert account.platform_account_id == "instagram_reels-modakahve"
    assert "sbx-tok.A" not in account.token_encrypted
    assert cipher.decrypt(account.token_encrypted) == "sbx-tok.A"
    assert account.token_expires_at == T0 + timedelta(days=60)
    assert account.created_at == T0
    assert account_status(account, T0) is AccountStatus.ACTIVE


def test_active_account_cannot_be_connected_again_by_same_user(db: Session) -> None:
    clock, cipher = FakeClock(T0), TokenCipher(KEY)
    user = _user(db, "elif@kahveci.test")
    connect_account(db, clock, cipher, user, Platform.INSTAGRAM_REELS, _auth())
    with pytest.raises(AppError) as err:
        connect_account(db, clock, cipher, user, Platform.INSTAGRAM_REELS, _auth(token="B"))
    assert err.value.code == "ACCOUNT_ALREADY_CONNECTED"


def test_active_account_of_other_user_rejected(db: Session) -> None:
    clock, cipher = FakeClock(T0), TokenCipher(KEY)
    connect_account(db, clock, cipher, _user(db, "a@x.test"), Platform.INSTAGRAM_REELS, _auth())
    other = _user(db, "b@x.test")
    with pytest.raises(AppError) as err:
        connect_account(db, clock, cipher, other, Platform.INSTAGRAM_REELS, _auth())
    assert err.value.code == "ACCOUNT_ALREADY_CONNECTED"


def test_expired_account_of_other_user_rejected(db: Session) -> None:
    """VARSAYIM K-35: başka kullanıcıdaki EXPIRED hesap da 'bağlı' sayılır."""
    clock, cipher = FakeClock(T0), TokenCipher(KEY)
    connect_account(db, clock, cipher, _user(db, "a@x.test"), Platform.INSTAGRAM_REELS, _auth())
    clock.advance(timedelta(days=61))
    with pytest.raises(AppError) as err:
        connect_account(db, clock, cipher, _user(db, "b@x.test"), Platform.INSTAGRAM_REELS, _auth())
    assert err.value.code == "ACCOUNT_ALREADY_CONNECTED"


def test_expired_account_of_same_user_reconnected(db: Session) -> None:
    """AC-03.3: yeni kayıt oluşmaz, belirteç güncellenir, hesap ACTIVE olur."""
    clock, cipher = FakeClock(T0), TokenCipher(KEY)
    user = _user(db, "elif@kahveci.test")
    first = connect_account(db, clock, cipher, user, Platform.INSTAGRAM_REELS, _auth())
    clock.advance(timedelta(days=61))
    assert account_status(first, clock.now()) is AccountStatus.EXPIRED
    renewed = AuthorizedAccount(
        platform_account_id="instagram_reels-modakahve",
        handle="@modakahve_yeni",
        access_token="sbx-tok.NEW",
        expires_at=clock.now() + timedelta(days=60),
    )
    again = connect_account(db, clock, cipher, user, Platform.INSTAGRAM_REELS, renewed)
    assert again.id == first.id
    assert db.scalar(select(SocialAccount).where(SocialAccount.id != first.id)) is None
    assert cipher.decrypt(again.token_encrypted) == "sbx-tok.NEW"
    assert again.handle == "@modakahve_yeni"
    assert account_status(again, clock.now()) is AccountStatus.ACTIVE


def test_same_handle_on_other_platform_is_another_account(db: Session) -> None:
    clock, cipher = FakeClock(T0), TokenCipher(KEY)
    user = _user(db, "elif@kahveci.test")
    connect_account(db, clock, cipher, user, Platform.INSTAGRAM_REELS, _auth())
    tiktok = AuthorizedAccount("tiktok-modakahve", "@modakahve", "t", T0 + timedelta(days=1))
    connect_account(db, clock, cipher, user, Platform.TIKTOK, tiktok)
    assert len(db.scalars(select(SocialAccount)).all()) == 2


# --- state (FR-04a, UC-01 E2) -----------------------------------------------


def test_begin_connect_stores_only_state_hash(db: Session) -> None:
    clock = FakeClock(T0)
    user = _user(db, "elif@kahveci.test")
    pub = FakePublisher(_auth())
    url = begin_connect(db, clock, pub, user, Platform.TIKTOK)
    state = url.split("state=")[1].split("&")[0]
    assert len(state) >= 32
    row = db.scalars(select(OAuthState)).one()
    assert row.state_hash != state
    assert (row.user_id, row.platform) == (user.id, Platform.TIKTOK)
    assert row.expires_at == T0 + STATE_TTL
    assert "redirect_uri=/sosyal-hesaplar/geri-donus" in url


def _begin(db: Session, clock: FakeClock, user: User, pub: FakePublisher) -> str:
    url = begin_connect(db, clock, pub, user, Platform.INSTAGRAM_REELS)
    return url.split("state=")[1].split("&")[0]


def test_complete_connect_happy_path_consumes_state(db: Session) -> None:
    clock, cipher = FakeClock(T0), TokenCipher(KEY)
    user = _user(db, "elif@kahveci.test")
    pub = FakePublisher(_auth())
    state = _begin(db, clock, user, pub)
    account = complete_connect(db, clock, cipher, pub, user, code="kod", state=state)
    assert account.platform is Platform.INSTAGRAM_REELS
    assert pub.calls == [
        {
            "platform": Platform.INSTAGRAM_REELS,
            "code": "kod",
            "redirect_uri": "/sosyal-hesaplar/geri-donus",
        }
    ]
    assert db.scalars(select(OAuthState)).all() == []
    with pytest.raises(AppError) as err:  # aynı state ikinci kez kullanılamaz
        complete_connect(db, clock, cipher, pub, user, code="kod", state=state)
    assert err.value.fields == {"state": "VALIDATION_ERROR"}


@pytest.mark.parametrize("case", ["unknown", "other_user", "expired"])
def test_state_mismatch_creates_nothing(db: Session, case: str) -> None:
    clock, cipher = FakeClock(T0), TokenCipher(KEY)
    owner = _user(db, "elif@kahveci.test")
    caller = _user(db, "baska@x.test") if case == "other_user" else owner
    pub = FakePublisher(_auth())
    state = _begin(db, clock, owner, pub)
    if case == "unknown":
        state = state[:-1] + ("A" if state[-1] != "A" else "B")
    if case == "expired":
        clock.advance(STATE_TTL + timedelta(seconds=1))
    with pytest.raises(AppError) as err:
        complete_connect(db, clock, cipher, pub, caller, code="kod", state=state)
    assert (err.value.code, err.value.fields) == ("VALIDATION_ERROR", {"state": "VALIDATION_ERROR"})
    assert pub.calls == []
    assert db.scalars(select(SocialAccount)).all() == []


def test_state_valid_at_ttl_boundary(db: Session) -> None:
    clock, cipher = FakeClock(T0), TokenCipher(KEY)
    user = _user(db, "elif@kahveci.test")
    pub = FakePublisher(_auth())
    state = _begin(db, clock, user, pub)
    clock.advance(STATE_TTL)
    assert complete_connect(db, clock, cipher, pub, user, code="kod", state=state).id


def test_invalid_code_is_validation_error(db: Session) -> None:
    from app.adapters.base import PublishError

    clock, cipher = FakeClock(T0), TokenCipher(KEY)
    user = _user(db, "elif@kahveci.test")
    pub = FakePublisher(PublishError("PLATFORM_4XX", transient=False))
    state = _begin(db, clock, user, pub)
    with pytest.raises(AppError) as err:
        complete_connect(db, clock, cipher, pub, user, code="bozuk", state=state)
    assert (err.value.code, err.value.fields) == ("VALIDATION_ERROR", {"code": "VALIDATION_ERROR"})
    assert db.scalars(select(SocialAccount)).all() == []


def test_platform_unreachable_is_internal_error(db: Session) -> None:
    from app.adapters.base import AdapterTimeout

    clock, cipher = FakeClock(T0), TokenCipher(KEY)
    user = _user(db, "elif@kahveci.test")
    pub = FakePublisher(AdapterTimeout("yok"))
    state = _begin(db, clock, user, pub)
    with pytest.raises(AppError) as err:
        complete_connect(db, clock, cipher, pub, user, code="kod", state=state)
    assert err.value.code == "INTERNAL_ERROR"
    assert db.scalars(select(SocialAccount)).all() == []


def test_old_states_of_user_are_pruned(db: Session) -> None:
    clock = FakeClock(T0)
    user = _user(db, "elif@kahveci.test")
    pub = FakePublisher(_auth())
    _begin(db, clock, user, pub)
    clock.advance(STATE_TTL + timedelta(seconds=1))
    _begin(db, clock, user, pub)
    assert len(db.scalars(select(OAuthState)).all()) == 1


# --- Kaldırma (FR-04d) -------------------------------------------------------


def test_remove_runs_hooks_before_delete(db: Session) -> None:
    from app.services.social_accounts import REMOVAL_HOOKS, remove_account

    clock, cipher = FakeClock(T0), TokenCipher(KEY)
    user = _user(db, "elif@kahveci.test")
    account = connect_account(db, clock, cipher, user, Platform.INSTAGRAM_REELS, _auth())
    seen: list[tuple[int, datetime]] = []

    def hook(session: Session, clk: Clock, acc: SocialAccount) -> None:
        assert session.get(SocialAccount, acc.id) is not None  # henüz silinmedi
        seen.append((acc.id, clk.now()))

    REMOVAL_HOOKS.append(hook)
    try:
        remove_account(db, clock, account)
    finally:
        REMOVAL_HOOKS.remove(hook)
    assert seen == [(account.id, T0)]
    assert db.scalars(select(SocialAccount)).all() == []


def test_removed_account_can_be_connected_again(db: Session) -> None:
    from app.services.social_accounts import remove_account

    clock, cipher = FakeClock(T0), TokenCipher(KEY)
    user = _user(db, "elif@kahveci.test")
    account = connect_account(db, clock, cipher, user, Platform.INSTAGRAM_REELS, _auth())
    remove_account(db, clock, account)
    other = _user(db, "b@x.test")
    assert connect_account(db, clock, cipher, other, Platform.INSTAGRAM_REELS, _auth()).id
