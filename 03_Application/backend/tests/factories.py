"""API testleri için kullanıcı/oturum yardımcıları (bcrypt maliyeti düşük → hızlı)."""

from datetime import UTC, datetime

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session, sessionmaker

from app.enums import Role, UserStatus
from app.models.user import User
from app.security import hash_password

PASSWORD = "GucluParola1"
T0 = datetime(2026, 6, 1, 9, 0, tzinfo=UTC)


def add_user(
    client: TestClient,
    email: str,
    role: Role = Role.BUSINESS,
    status: UserStatus = UserStatus.ACTIVE,
) -> int:
    factory: sessionmaker[Session] = client.app.state.session_factory  # type: ignore[attr-defined]
    with factory() as s:
        user = User(
            email=email,
            password_hash=hash_password(PASSWORD, rounds=4),
            role=role,
            status=status,
            created_at=T0,
        )
        s.add(user)
        s.commit()
        return user.id


def auth_header(client: TestClient, email: str) -> dict[str, str]:
    resp = client.post("/api/auth/login", json={"email": email, "password": PASSWORD})
    assert resp.status_code == 200, resp.text
    return {"Authorization": f"Bearer {resp.json()['token']}"}


def set_status(client: TestClient, user_id: int, status: UserStatus) -> None:
    factory: sessionmaker[Session] = client.app.state.session_factory  # type: ignore[attr-defined]
    with factory() as s:
        user = s.get(User, user_id)
        assert user is not None
        user.status = status
        s.commit()
