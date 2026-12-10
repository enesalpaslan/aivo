"""Başlangıç kurtarması (NFR-06c).

Uygulama açılırken, worker başlamadan önce çalışır. Yarım kalmış işler FAILED
(INTERRUPTED) yapılır; alan kurtarmaları (RENDERING → RENDER_FAILED, PUBLISHING →
FAILED, seri çalıştırması → SKIPPED) ilgili fazlarda kanca olarak eklenir.
"""

import logging
from collections.abc import Callable
from datetime import datetime

from sqlalchemy.orm import Session, sessionmaker

from app.clock import Clock
from app.db import session_scope
from app.jobs.queue import fail_interrupted

RecoveryHook = Callable[[Session, datetime], None]

logger = logging.getLogger("aivo.jobs.recovery")


def run_recovery(
    factory: sessionmaker[Session], clock: Clock, hooks: dict[str, RecoveryHook]
) -> int:
    now = clock.now()
    with session_scope(factory) as s:
        interrupted = fail_interrupted(s, now)
    for name, hook in hooks.items():
        with session_scope(factory) as s:
            hook(s, now)
        logger.info("Kurtarma kancası çalıştı: %s", name)
    if interrupted:
        logger.warning("Yarım kalan %d iş FAILED (INTERRUPTED) yapıldı.", interrupted)
    return interrupted
