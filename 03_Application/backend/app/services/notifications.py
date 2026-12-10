"""Bildirim servisi (FR-13b, FR-13c).

`notify` olayı üreten servisin işlemi (transaction) içinde çağrılır: olay kaydı
commit edilince bildirim de aynı anda oluşur (FR-13b "en geç 1 dakika" koşulu
olay anında karşılanır); olay geri alınırsa bildirim de oluşmaz.
"""

from collections.abc import Sequence

from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from app.clock import Clock
from app.enums import NotificationType
from app.models.notification import Notification


def notify(
    session: Session, clock: Clock, *, user_id: int, type: NotificationType, related_id: int
) -> Notification:
    notification = Notification(
        user_id=user_id,
        type=NotificationType(type),  # bilinmeyen tip ValueError
        related_id=related_id,
        created_at=clock.now(),
        read_at=None,
    )
    session.add(notification)
    session.flush()
    return notification


def unread_count(session: Session, *, user_id: int) -> int:
    return int(
        session.scalar(
            select(func.count())
            .select_from(Notification)
            .where(Notification.user_id == user_id, Notification.read_at.is_(None))
        )
        or 0
    )


def list_for_user(
    session: Session, *, user_id: int, limit: int = 20, offset: int = 0
) -> Sequence[Notification]:
    """En yeniden eskiye (FR-13a'daki sıralama ve sayfa boyutuyla uyumlu)."""
    return session.scalars(
        select(Notification)
        .where(Notification.user_id == user_id)
        .order_by(Notification.created_at.desc(), Notification.id.desc())
        .limit(limit)
        .offset(offset)
    ).all()


def mark_read(
    session: Session, clock: Clock, *, user_id: int, ids: Sequence[int] | None = None
) -> int:
    """Kullanıcının okunmamış bildirimlerini okundu yapar; `ids` None ise hepsini.

    Başka kullanıcının bildirimi sessizce atlanır (NFR-04); okunmuşun zamanı değişmez.
    """
    if ids is not None and not ids:
        return 0
    stmt = update(Notification).where(
        Notification.user_id == user_id, Notification.read_at.is_(None)
    )
    if ids is not None:
        stmt = stmt.where(Notification.id.in_(ids))
    result = session.execute(
        stmt.values(read_at=clock.now()).execution_options(synchronize_session=False)
    )
    return int(result.rowcount)  # type: ignore[attr-defined]
