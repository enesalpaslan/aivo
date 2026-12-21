# NFR-02 — Render süresi

- **Tarih:** 21.12.2026 23:55 · **Görev:** T16.7 · **Sonuç:** Geçti (10/10 ölçüm ≤ 120 sn; gereken ≥ 9)
- **Hedef (SRS NFR-02):** mock adaptörlerle 6 sahneli, ≈ 60 sn'lik videonun render süresi (render işinin başlamasından proje RENDERED olana kadar) ardışık 10 ölçümün en az 9'unda ≤ 120 sn.
- **Yöntem:** Çalışan sunucuya HTTP ile her ölçümde yeni proje (YouTube Shorts, hedef 60 sn) + elle 6 sahneli senaryo (sahne başına 25 kelime → mock TTS 10 sn) + `POST /render`; arka plan iş kuyruğu render'ı gerçek FFmpeg ile yapar. Süre, `render_jobs.started_at` → `finished_at` farkıdır (proje aynı işlemde RENDERED olur). "Duvar saati" sütunu istemcinin isteği gönderip RENDERED'ı gördüğü ana kadar geçen süredir (0,5 sn yoklama aralığı dahil).
- **Ortam (SRS 2.6):** Windows 11, 12 çekirdek; Python 3.12.16; ffmpeg version 9.1-full_build-www.gyan.dev Copyright (c) 2000-2026 the FFmpeg developers; uvicorn tek süreç + arka plan iş kuyruğu + SQLite aynı makinede; mock TTS/görsel, gecikme enjeksiyonu kapalı.

| # | Durum | Video süresi (sn) | Render süresi (sn) | Duvar saati (sn) | Sonuç |
|---|---|---|---|---|---|
| 1 | RENDERED | 60.0 | 64.8 | 65.0 | ≤ 120 sn |
| 2 | RENDERED | 60.0 | 63.9 | 64.4 | ≤ 120 sn |
| 3 | RENDERED | 60.0 | 61.7 | 61.8 | ≤ 120 sn |
| 4 | RENDERED | 60.0 | 61.5 | 61.5 | ≤ 120 sn |
| 5 | RENDERED | 60.0 | 63.9 | 64.3 | ≤ 120 sn |
| 6 | RENDERED | 60.0 | 61.1 | 61.4 | ≤ 120 sn |
| 7 | RENDERED | 60.0 | 64.2 | 64.2 | ≤ 120 sn |
| 8 | RENDERED | 60.0 | 61.9 | 62.0 | ≤ 120 sn |
| 9 | RENDERED | 60.0 | 61.0 | 61.2 | ≤ 120 sn |
| 10 | RENDERED | 60.0 | 62.0 | 62.2 | ≤ 120 sn |

Özet: en kısa 61.0 sn, medyan 62.0 sn, en uzun 64.8 sn.

Yeniden üretmek için: `tools/perf/run_render_benchmark.sh`.
