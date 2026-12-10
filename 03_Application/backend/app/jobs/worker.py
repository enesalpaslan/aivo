"""Worker ve arka plan döngüsü (K-04).

`JobSystem` iş türü → işleyici kaydını, tick görevlerini ve kurtarma kancalarını
bir arada tutar. Testler `run_next` / `drain` / `tick` / `run_pending` ile her şeyi
senkron çalıştırır; uygulama `BackgroundLoop` ile tek bir thread'de çalıştırır.
"""

import logging
import threading
import time
from collections.abc import Callable
from typing import Any

from sqlalchemy.orm import Session, sessionmaker

from app.clock import Clock
from app.db import session_scope
from app.jobs.queue import claim_next, finish
from app.jobs.recovery import RecoveryHook, run_recovery
from app.jobs.scheduler import TICK_INTERVAL_SECONDS, Scheduler, TickTask
from app.logging import mask_text
from app.models.job import Job

JobHandler = Callable[[Session, dict[str, Any]], None]

logger = logging.getLogger("aivo.jobs.worker")


class JobSystem:
    def __init__(
        self, factory: sessionmaker[Session], clock: Clock, worker_id: str = "worker-1"
    ) -> None:
        self._factory = factory
        self._clock = clock
        self._worker_id = worker_id
        self._handlers: dict[str, JobHandler] = {}
        self._recovery_hooks: dict[str, RecoveryHook] = {}
        self._scheduler = Scheduler(factory, clock)

    # --- kayıt ---
    def register(self, kind: str, handler: JobHandler) -> None:
        if kind in self._handlers:
            raise ValueError(f"İş türü zaten kayıtlı: {kind}")
        self._handlers[kind] = handler

    def add_tick_task(self, name: str, task: TickTask) -> None:
        self._scheduler.add_task(name, task)

    def add_recovery_hook(self, name: str, hook: RecoveryHook) -> None:
        self._recovery_hooks[name] = hook

    # --- çalıştırma ---
    def run_next(self) -> bool:
        """Zamanı gelmiş bir işi çalıştırır; iş yoksa False."""
        job_id = claim_next(self._factory, self._clock, self._worker_id)
        if job_id is None:
            return False
        error: str | None = None
        try:
            with session_scope(self._factory) as s:
                job = s.get_one(Job, job_id)
                handler = self._handlers.get(job.kind)
                if handler is None:
                    error = f"UNKNOWN_JOB_KIND: {job.kind}"
                else:
                    handler(s, dict(job.payload))
        except Exception as exc:
            logger.exception("İş başarısız: #%d", job_id)
            error = mask_text(f"{type(exc).__name__}: {exc}")
        finish(self._factory, self._clock, job_id, error)
        return True

    def drain(self, max_jobs: int = 100) -> int:
        count = 0
        while count < max_jobs and self.run_next():
            count += 1
        return count

    def tick(self) -> dict[str, bool]:
        return self._scheduler.tick()

    def run_pending(self, max_jobs: int = 100) -> int:
        self.tick()
        return self.drain(max_jobs)

    def recover(self) -> int:
        return run_recovery(self._factory, self._clock, self._recovery_hooks)


class BackgroundLoop:
    """Tick'i en fazla `tick_seconds`'ta bir, iş kuyruğunu `poll_seconds`'ta bir işler."""

    def __init__(
        self,
        system: JobSystem,
        poll_seconds: float = 1.0,
        tick_seconds: float = TICK_INTERVAL_SECONDS,
    ) -> None:
        self._system = system
        self._poll = poll_seconds
        self._tick_seconds = tick_seconds
        self._stop = threading.Event()
        self._thread = threading.Thread(target=self._run, name="aivo-jobs", daemon=True)

    def start(self) -> None:
        self._thread.start()

    def stop(self, timeout: float = 10.0) -> None:
        self._stop.set()
        self._thread.join(timeout)

    def is_alive(self) -> bool:
        return self._thread.is_alive()

    def _run(self) -> None:
        last_tick: float | None = None
        while not self._stop.is_set():
            try:
                now = time.monotonic()
                if last_tick is None or now - last_tick >= self._tick_seconds:
                    last_tick = now
                    self._system.tick()
                self._system.drain()
            except Exception:
                logger.exception("Arka plan döngüsünde beklenmeyen hata; devam ediliyor.")
            self._stop.wait(self._poll)
