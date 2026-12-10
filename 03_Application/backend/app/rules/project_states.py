"""Video projesi durum makinesi (SRS 5.4 Şekil 2; FR-05…FR-08, NFR-06).

Tüm geçişler bu tabloda tanımlıdır; tabloda olmayan (durum, olay) çifti
`PROJECT_STATE_INVALID` ile reddedilir. Başarısız senaryo üretimi (DRAFT → DRAFT)
bir geçiş değildir: durum değişmez, olay uygulanmaz.
"""

from enum import StrEnum

from app.enums import ProjectStatus as S
from app.errors import AppError


class ProjectEvent(StrEnum):
    SCRIPT_GENERATED = "SCRIPT_GENERATED"  # AI ile üretim veya kendi senaryosu (FR-06)
    SCRIPT_EDITED = "SCRIPT_EDITED"  # senaryo düzenleme (FR-07)
    RENDER_STARTED = "RENDER_STARTED"  # FR-08a [kota uygun]
    RENDER_SUCCEEDED = "RENDER_SUCCEEDED"  # FR-08e
    RENDER_FAILED = "RENDER_FAILED"  # hata / zaman aşımı / yeniden başlatma (FR-08f, NFR-06c)


E = ProjectEvent

TRANSITIONS: dict[tuple[S, ProjectEvent], S] = {
    (S.DRAFT, E.SCRIPT_GENERATED): S.SCRIPT_READY,
    (S.SCRIPT_READY, E.SCRIPT_GENERATED): S.SCRIPT_READY,
    (S.SCRIPT_READY, E.SCRIPT_EDITED): S.SCRIPT_READY,
    (S.RENDERED, E.SCRIPT_EDITED): S.SCRIPT_READY,  # [aktif yayın yok] — servis denetler
    (S.RENDER_FAILED, E.SCRIPT_EDITED): S.SCRIPT_READY,
    (S.SCRIPT_READY, E.RENDER_STARTED): S.RENDERING,
    (S.RENDER_FAILED, E.RENDER_STARTED): S.RENDERING,
    (S.RENDERING, E.RENDER_SUCCEEDED): S.RENDERED,
    (S.RENDERING, E.RENDER_FAILED): S.RENDER_FAILED,
}


def allowed(status: S, event: ProjectEvent) -> bool:
    return (status, event) in TRANSITIONS


def next_status(status: S, event: ProjectEvent) -> S:
    """Geçişin hedef durumu; izin verilmeyen geçişte `PROJECT_STATE_INVALID`."""
    try:
        return TRANSITIONS[(status, event)]
    except KeyError:
        raise AppError("PROJECT_STATE_INVALID") from None
