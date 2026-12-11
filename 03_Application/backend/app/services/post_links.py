"""Yayınların proje ve hesaplarla geriye dönük bağlantıları (FR-04d, FR-07d; T9.5).

`services/posts` proje/senaryo servislerini içe aktardığı için bu kurallar ayrı modülde
durur (döngüsel içe aktarma olmasın). Modül yüklenince hesap kaldırma kancası kaydolur.
"""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.clock import Clock
from app.enums import NotificationType, PostStatus
from app.models.post import ScheduledPost
from app.models.social_account import SocialAccount
from app.rules.post_states import ACTIVE_STATUSES, PostEvent
from app.services.notifications import notify
from app.services.post_events import apply_post_event
from app.services.social_accounts import REMOVAL_HOOKS


def has_active_posts(session: Session, project_id: int) -> bool:
    """FR-07d: projenin onay bekleyen, planlı, yeniden denenecek veya süren yayını var mı?"""
    stmt = select(ScheduledPost.id).where(
        ScheduledPost.project_id == project_id, ScheduledPost.status.in_(ACTIVE_STATUSES)
    )
    return session.scalars(stmt.limit(1)).first() is not None


def cancel_posts_of_account(session: Session, clock: Clock, account: SocialAccount) -> None:
    """FR-04d: kaldırılan hesabın PUBLISHING dışındaki aktif yayınları CANCELLED + bildirim.

    PUBLISHING yayın süren denemeyi bitirir (Şekil 3'te SYSTEM_CANCEL geçişi yok; K-41).
    """
    posts = session.scalars(
        select(ScheduledPost)
        .where(
            ScheduledPost.social_account_id == account.id,
            ScheduledPost.status.in_(ACTIVE_STATUSES - {PostStatus.PUBLISHING}),
        )
        .order_by(ScheduledPost.id)
    ).all()
    for post in posts:
        apply_post_event(session, post, PostEvent.SYSTEM_CANCEL, clock.now())
        notify(
            session,
            clock,
            user_id=account.user_id,
            type=NotificationType.POST_CANCELLED_BY_SYSTEM,
            related_id=post.id,
        )
    session.flush()


REMOVAL_HOOKS.append(cancel_posts_of_account)  # modül bir kez yüklenir
