"""Yayın durum değişikliklerinin tek olay noktası (SRS 5.6; T12.4).

Bir yayının durumunu değiştiren her servis `set_post_status` çağırır; durum gerçekten
değiştiyse kayıtlı kancalar (ör. seri konusunun yaşam döngüsü) çalışır. Bu modül başka
servis içe aktarmaz (döngüsel içe aktarma olmasın); kancalar kendi modüllerinde kaydolur.
"""

from collections.abc import Callable
from datetime import datetime

from sqlalchemy.orm import Session

from app.enums import PostStatus
from app.models.post import ScheduledPost
from app.rules.post_states import PostEvent, next_status

# (session, yayın — yeni durumda, eski durum, olay zamanı)
PostStatusHook = Callable[[Session, ScheduledPost, PostStatus, datetime], None]
STATUS_HOOKS: list[PostStatusHook] = []


def set_post_status(
    session: Session, post: ScheduledPost, status: PostStatus, now: datetime
) -> None:
    """Yeni durumu yazar; değiştiyse kancaları çağırır. Geçiş geçerliliği çağıranın işidir
    (`apply_post_event` ya da önceden `next_status`)."""
    old = post.status
    post.status = status
    if old is not status:
        for hook in STATUS_HOOKS:
            hook(session, post, old, now)


def apply_post_event(
    session: Session, post: ScheduledPost, event: PostEvent, now: datetime
) -> PostStatus:
    """Şekil 3 geçişini uygular (geçersizse POST_STATE_INVALID)."""
    status = next_status(post.status, event)
    set_post_status(session, post, status, now)
    return status
