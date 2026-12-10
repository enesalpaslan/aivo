"""Planlı yayın durum makinesi (SRS 5.4 Şekil 3; FR-10…FR-12, FR-19, FR-04, FR-14, NFR-06).

Tüm geçişler bu tabloda tanımlıdır; tabloda olmayan (durum, olay) çifti
`POST_STATE_INVALID` ile reddedilir. Geçişlerdeki süre koşulları (BR-08 5 dk, BR-17
60 dk) ve BR-09 deneme sayısı servis katmanında denetlenir; buradaki tablo yalnızca
hangi geçişin var olduğunu söyler. Yayın SCHEDULED veya PENDING_APPROVAL olarak doğar.
"""

from dataclasses import dataclass
from datetime import timedelta
from enum import StrEnum

from app.enums import PostStatus as S
from app.errors import AppError


class PostEvent(StrEnum):
    APPROVE = "APPROVE"  # FR-19a [≥ 60 dk önce]
    REJECT = "REJECT"  # FR-19a
    APPROVAL_EXPIRED = "APPROVAL_EXPIRED"  # FR-19c, BR-17
    RESCHEDULE = "RESCHEDULE"  # FR-11 [≥ 5 dk önce]
    USER_CANCEL = "USER_CANCEL"  # FR-11 [≥ 5 dk önce]
    SYSTEM_CANCEL = "SYSTEM_CANCEL"  # FR-04d, FR-14b, FR-16d (seri durduruldu)
    PUBLISH_STARTED = "PUBLISH_STARTED"  # FR-12a: zamanı geldi / bekleme doldu
    UPLOAD_SUCCEEDED = "UPLOAD_SUCCEEDED"  # FR-12c
    TRANSIENT_FAILURE = "TRANSIENT_FAILURE"  # BR-09 [deneme < 4]
    PUBLISH_FAILED = "PUBLISH_FAILED"  # BR-09 kalıcı / 4. deneme, NFR-06 yeniden başlatma


E = PostEvent

TRANSITIONS: dict[tuple[S, PostEvent], S] = {
    (S.PENDING_APPROVAL, E.APPROVE): S.SCHEDULED,
    (S.PENDING_APPROVAL, E.REJECT): S.REJECTED,
    (S.PENDING_APPROVAL, E.APPROVAL_EXPIRED): S.EXPIRED,
    (S.PENDING_APPROVAL, E.SYSTEM_CANCEL): S.CANCELLED,
    (S.SCHEDULED, E.RESCHEDULE): S.SCHEDULED,
    (S.SCHEDULED, E.USER_CANCEL): S.CANCELLED,
    (S.SCHEDULED, E.SYSTEM_CANCEL): S.CANCELLED,
    (S.SCHEDULED, E.PUBLISH_STARTED): S.PUBLISHING,
    (S.RETRY_WAIT, E.PUBLISH_STARTED): S.PUBLISHING,
    (S.RETRY_WAIT, E.SYSTEM_CANCEL): S.CANCELLED,
    (S.PUBLISHING, E.UPLOAD_SUCCEEDED): S.PUBLISHED,
    (S.PUBLISHING, E.TRANSIENT_FAILURE): S.RETRY_WAIT,
    (S.PUBLISHING, E.PUBLISH_FAILED): S.FAILED,
}

INITIAL_STATUSES = frozenset({S.SCHEDULED, S.PENDING_APPROVAL})

# SRS 1.3 "aktif yayın" (FR-04d, FR-07d, FR-14b)
ACTIVE_STATUSES = frozenset({S.PENDING_APPROVAL, S.SCHEDULED, S.RETRY_WAIT, S.PUBLISHING})

# BR-06 karşılaştırmasına girenler (CANCELLED, FAILED, REJECTED, EXPIRED hariç)
SLOT_STATUSES = ACTIVE_STATUSES | {S.PUBLISHED}


def is_active(status: S) -> bool:
    return status in ACTIVE_STATUSES


def next_status(status: S, event: PostEvent) -> S:
    """Geçişin hedef durumu; izin verilmeyen geçişte `POST_STATE_INVALID`."""
    try:
        return TRANSITIONS[(status, event)]
    except KeyError:
        raise AppError("POST_STATE_INVALID") from None


# --- BR-09 -------------------------------------------------------------------

MAX_ATTEMPTS = 4
RETRY_DELAYS = (timedelta(minutes=1), timedelta(minutes=5), timedelta(minutes=15))


@dataclass(frozen=True)
class FailureOutcome:
    status: S
    retry_after: timedelta | None


def failure_outcome(attempt_no: int, *, transient: bool) -> FailureOutcome:
    """`attempt_no`. deneme başarısız oldu: RETRY_WAIT (+ bekleme) mi, FAILED mı?"""
    if not 1 <= attempt_no <= MAX_ATTEMPTS:
        raise ValueError(f"Deneme numarası 1–{MAX_ATTEMPTS} olmalı: {attempt_no}")
    if transient and attempt_no < MAX_ATTEMPTS:
        return FailureOutcome(S.RETRY_WAIT, RETRY_DELAYS[attempt_no - 1])
    return FailureOutcome(S.FAILED, None)
