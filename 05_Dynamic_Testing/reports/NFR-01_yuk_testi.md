# NFR-01 — API yanıt süresi (yük testi)

- **Tarih:** 11.12.2026 15:23 · **Görev:** T16.6 · **Sonuç:** Geçti
- **Hedef (SRS NFR-01):** 20 eş zamanlı sanal kullanıcı, 30 sn kademeli artış, ardından 5 dk sabit yük; `GET /api/projects` (ilk sayfa) ve `GET /api/projects/{id}` için p95 ≤ 2000 ms ve hata oranı < %1.
- **Araç:** Locust 2.48.0 (başsız). İstatistikler kademeli artış bitince sıfırlanır (`--reset-stats`); tablo yalnızca 5 dk sabit yük dönemini gösterir.
- **Ortam (SRS 2.6):** Darwin 25.5.0, 8 çekirdek, 8 GB RAM; Python 3.12.16; uygulama (uvicorn, tek süreç), SQLite veritabanı ve arka plan iş kuyruğu aynı makinede; tüm harici servisler mock/sandbox, gecikme enjeksiyonu kapalı.
- **Veri (SRS 2.6):** `tools/seed_reference.py` — 50 işletme, 1.000 proje, 100 seri, 2.000 planlı yayın.
- **Yük modeli:** her sanal kullanıcı farklı bir referans işletmesiyle bir kez giriş yapar; iki isteği eşit ağırlıkla, aralarında 0,5–1,5 sn düşünme süresiyle tekrarlar (K-70).

| İstek | İstek sayısı | Hata | Medyan (ms) | p95 (ms) | p99 (ms) | En uzun (ms) | İstek/sn | Sonuç |
|---|---|---|---|---|---|---|---|---|
| `GET /api/projects` | 2938 | 0 (0.00%) | 9 | 14 | 19 | 85 | 9.8 | Geçti |
| `GET /api/projects/{id}` | 2977 | 0 (0.00%) | 8 | 13 | 17 | 88 | 9.9 | Geçti |

Toplam: 5915 istek, 0 hata (0.00%).

Ham çıktı: `NFR-01_locust_stats.csv`, `NFR-01_locust_failures.csv`.
