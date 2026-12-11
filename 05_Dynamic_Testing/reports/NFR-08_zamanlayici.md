# NFR-08 — Zamanlayıcı zamanlılığı

- **Tarih:** 11.12.2026 20:46 · **Görev:** T16.8 · **Sonuç:** Geçti (yayın 20/20, seri 10/10 ≤ 2 dk)
- **Hedef (SRS NFR-08):** (a) ≥ 20 planlı yayının her birinin ilk yükleme denemesi planlanan zamandan en geç 2 dk sonra başlamalı; (b) ≥ 10 slotun her birinde seri çalıştırması BR-16 üretim zamanından (slot − 24 sa) en geç 2 dk sonra başlamalı; %100.
- **Yöntem:** Referans verisi (50 işletme, 1.000 proje, 100 seri, 2.000 planlı yayın) kurulur; 20 hesabın birer yayını ve 10 ACTIVE serinin slotu, sunucu başladıktan sonraki iki ardışık tam dakikaya alınır (her yayın ayrı hesapta → BR-06). Sunucu gerçek saatle çalışır (test modu kapalı; zamanlayıcı tick aralığı 30 sn). Ölçüm: `publish_attempts.started_at` (deneme 1) − `scheduled_at`; `series_runs.created_at` − üretim zamanı. Yayınlar sandbox platforma yüklenir (gecikme enjeksiyonu kapalı); son yayın durumları: PUBLISHED.
- **Ortam (SRS 2.6):** Darwin 25.5.0, 8 çekirdek; Python 3.12.16; uvicorn tek süreç + arka plan iş kuyruğu + SQLite aynı makinede.

## (a) Planlı yayınlar

| Kayıt | Hedef zaman | Başlangıç | Gecikme (sn) | Sonuç |
|---|---|---|---|---|
| Yayın 1 | 20:43:00 | 20:43:03 | 3.3 | Geçti |
| Yayın 41 | 20:44:00 | 20:44:04 | 4.2 | Geçti |
| Yayın 81 | 20:43:00 | 20:43:03 | 3.3 | Geçti |
| Yayın 121 | 20:44:00 | 20:44:04 | 4.2 | Geçti |
| Yayın 161 | 20:43:00 | 20:43:03 | 3.3 | Geçti |
| Yayın 201 | 20:44:00 | 20:44:04 | 4.2 | Geçti |
| Yayın 241 | 20:43:00 | 20:43:03 | 3.3 | Geçti |
| Yayın 281 | 20:44:00 | 20:44:04 | 4.2 | Geçti |
| Yayın 321 | 20:43:00 | 20:43:03 | 3.3 | Geçti |
| Yayın 361 | 20:44:00 | 20:44:04 | 4.2 | Geçti |
| Yayın 401 | 20:43:00 | 20:43:03 | 3.3 | Geçti |
| Yayın 441 | 20:44:00 | 20:44:04 | 4.2 | Geçti |
| Yayın 481 | 20:43:00 | 20:43:03 | 3.3 | Geçti |
| Yayın 521 | 20:44:00 | 20:44:04 | 4.2 | Geçti |
| Yayın 561 | 20:43:00 | 20:43:03 | 3.3 | Geçti |
| Yayın 601 | 20:44:00 | 20:44:04 | 4.2 | Geçti |
| Yayın 641 | 20:43:00 | 20:43:03 | 3.3 | Geçti |
| Yayın 681 | 20:44:00 | 20:44:04 | 4.2 | Geçti |
| Yayın 721 | 20:43:00 | 20:43:03 | 3.3 | Geçti |
| Yayın 761 | 20:44:00 | 20:44:04 | 4.2 | Geçti |

## (b) Seri slotları

| Kayıt | Hedef zaman | Başlangıç | Gecikme (sn) | Sonuç |
|---|---|---|---|---|
| Seri 1 | 20:43:00 | 20:43:03 | 3.4 | Geçti |
| Seri 3 | 20:44:00 | 20:44:04 | 4.2 | Geçti |
| Seri 5 | 20:43:00 | 20:43:03 | 3.4 | Geçti |
| Seri 7 | 20:44:00 | 20:44:04 | 4.2 | Geçti |
| Seri 9 | 20:43:00 | 20:43:03 | 3.4 | Geçti |
| Seri 11 | 20:44:00 | 20:44:04 | 4.2 | Geçti |
| Seri 13 | 20:43:00 | 20:43:03 | 3.4 | Geçti |
| Seri 15 | 20:44:00 | 20:44:04 | 4.2 | Geçti |
| Seri 17 | 20:43:00 | 20:43:03 | 3.4 | Geçti |
| Seri 19 | 20:44:00 | 20:44:04 | 4.2 | Geçti |

Yeniden üretmek için: `tools/perf/run_scheduler_timeliness.sh` (≈ 6 dk).
