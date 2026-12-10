"""Periyodik zamanlayıcı tick'i (FR-12a: en fazla 60 sn'de bir).

Tick görevleri (ör. zamanı gelen yayınları kuyruğa alma, seri slotları) ilgili
fazlarda `JobSystem.add_tick_task` ile eklenir. Her görev kendi işleminde çalışır;
biri hata verirse diğerleri etkilenmez.
"""

import logging
from collections.abc import Callable
from datetime import datetime

from sqlalchemy.orm import Session, sessionmaker

from app.clock import Clock
from app.db import session_scope

TICK_INTERVAL_SECONDS = 30  # FR-12a ≤ 60 sn; NFR-08 için 2 dk payın içinde rahat kalır

TickTask = Callable[[Session, datetime], None]

logger = logging.getLogger("aivo.jobs.scheduler")


class Scheduler:
    def __init__(self, factory: sessionmaker[Session], clock: Clock) -> None:
        self._factory = factory
        self._clock = clock
        self._tasks: dict[str, TickTask] = {}

    def add_task(self, name: str, task: TickTask) -> None:
        if name in self._tasks:
            raise ValueError(f"Tick görevi zaten kayıtlı: {name}")
        self._tasks[name] = task

    def tick(self) -> dict[str, bool]:
        """Tüm görevleri aynı `now` ile çalıştırır; görev → başarılı mı."""
        now = self._clock.now()
        results: dict[str, bool] = {}
        for name, task in self._tasks.items():
            try:
                with session_scope(self._factory) as s:
                    task(s, now)
                results[name] = True
            except Exception:
                logger.exception("Tick görevi başarısız: %s", name)
                results[name] = False
        return results
