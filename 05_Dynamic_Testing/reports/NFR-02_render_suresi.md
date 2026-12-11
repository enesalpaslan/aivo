# NFR-02 — Render süresi

- **Tarih:** 11.12.2026 20:27 · **Görev:** T16.7 · **Sonuç:** Geçti (10/10 ölçüm ≤ 120 sn; gereken ≥ 9)
- **Hedef (SRS NFR-02):** mock adaptörlerle 6 sahneli, ≈ 60 sn'lik videonun render süresi (render işinin başlamasından proje RENDERED olana kadar) ardışık 10 ölçümün en az 9'unda ≤ 120 sn.
- **Yöntem:** Çalışan sunucuya HTTP ile her ölçümde yeni proje (YouTube Shorts, hedef 60 sn) + elle 6 sahneli senaryo (sahne başına 25 kelime → mock TTS 10 sn) + `POST /render`; arka plan iş kuyruğu render'ı gerçek FFmpeg ile yapar. Süre, `render_jobs.started_at` → `finished_at` farkıdır (proje aynı işlemde RENDERED olur). "Duvar saati" sütunu istemcinin isteği gönderip RENDERED'ı gördüğü ana kadar geçen süredir (0,5 sn yoklama aralığı dahil).
- **Ortam (SRS 2.6):** Darwin 25.5.0, 8 çekirdek, 8 GB RAM; Python 3.12.16; ffmpeg version 9.1 Copyright (c) 2000-2026 the FFmpeg developers; uvicorn tek süreç + arka plan iş kuyruğu + SQLite aynı makinede; mock TTS/görsel, gecikme enjeksiyonu kapalı.

| # | Durum | Video süresi (sn) | Render süresi (sn) | Duvar saati (sn) | Sonuç |
|---|---|---|---|---|---|
| 1 | RENDERED | 60.0 | 5.8 | 6.1 | ≤ 120 sn |
| 2 | RENDERED | 60.0 | 5.9 | 6.1 | ≤ 120 sn |
| 3 | RENDERED | 60.0 | 6.1 | 6.2 | ≤ 120 sn |
| 4 | RENDERED | 60.0 | 6.1 | 6.6 | ≤ 120 sn |
| 5 | RENDERED | 60.0 | 5.8 | 6.1 | ≤ 120 sn |
| 6 | RENDERED | 60.0 | 6.3 | 6.7 | ≤ 120 sn |
| 7 | RENDERED | 60.0 | 6.0 | 6.1 | ≤ 120 sn |
| 8 | RENDERED | 60.0 | 6.5 | 6.7 | ≤ 120 sn |
| 9 | RENDERED | 60.0 | 6.6 | 7.1 | ≤ 120 sn |
| 10 | RENDERED | 60.0 | 6.3 | 6.7 | ≤ 120 sn |

Özet: en kısa 5.8 sn, medyan 6.1 sn, en uzun 6.6 sn.

Yeniden üretmek için: `tools/perf/run_render_benchmark.sh`.
