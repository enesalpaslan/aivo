"""NFR-01 yük testi (T16.6): referans verisi (SRS 2.6) üzerinde 20 sanal kullanıcı.

Her sanal kullanıcı bir referans işletmesiyle (isletme01…50@referans.test) bir kez giriş
yapar, ilk sayfa proje listesini ve rastgele proje ayrıntısını ister. Parola ortam
değişkeninden (`LOADTEST_PASSWORD`) okunur. Çalıştırma: `tools/loadtest/run_loadtest.sh`.
"""

import itertools
import os
import random

from locust import HttpUser, between, task

_accounts = itertools.count(1)


class BusinessUser(HttpUser):
    # Kullanıcı düşünme süresi (VARSAYIM K-70): istekler arası 0,5–1,5 sn
    wait_time = between(0.5, 1.5)

    def on_start(self) -> None:
        number = (next(_accounts) - 1) % 50 + 1
        resp = self.client.post(
            "/api/auth/login",
            json={
                "email": f"isletme{number:02d}@referans.test",
                "password": os.environ["LOADTEST_PASSWORD"],
            },
            name="/api/auth/login",
        )
        resp.raise_for_status()
        self.client.headers["Authorization"] = f"Bearer {resp.json()['token']}"
        items = self.client.get("/api/projects", name="/api/projects").json()["items"]
        self.project_ids = [p["id"] for p in items]

    @task
    def list_projects(self) -> None:
        self.client.get("/api/projects", name="/api/projects")

    @task
    def project_detail(self) -> None:
        pid = random.choice(self.project_ids)  # noqa: S311 — yük üretimi, güvenlik değil
        self.client.get(f"/api/projects/{pid}", name="/api/projects/{id}")
