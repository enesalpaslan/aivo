# 04 — Statik Doğrulama

Kod çalıştırılmadan yapılan doğrulamaların kayıtları (NFR-09).

| Dosya | İçerik | Görev |
|---|---|---|
| `Static_Analysis_Report.md` | ruff, mypy, bandit bulguları; radon karmaşıklık (CC ≤ 10) sonuçları ve gerekçeli istisnalar | T16.9 |
| `Code_Review_Log.md` | Kod inceleme kayıtları (inceleyen, kapsam, bulgu, karar) | İhtiyaç oldukça |

Her görevde bu araçlar `tools/check.sh` ile otomatik çalışır; buradaki raporlar sürüm anındaki resmi kayıttır.
