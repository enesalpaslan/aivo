# AIVO — İlerleme Durumu

> Her oturumun başında okunur, her görev sonunda güncellenir (`CLAUDE.md` §3, §6).

## Durum özeti

| Alan | Değer |
|---|---|
| Aktif faz | Faz 0 — Geliştirme ortamı ve proje iskeleti |
| Şu anki görev | T0.4 Frontend araç zinciri |
| Son biten görev | T0.3 Backend araç zinciri |
| Sıradaki görev | T0.5 Çalıştırma ve kontrol betikleri |
| Bekleyen manuel test | — |
| Sürüm | Henüz yok (hedef v1.0.0) |

## Açık sorunlar ve notlar

- Ortam (10.12.2026): Mac M1, 8 GB RAM. Homebrew 7.0, Node 26.15, FFmpeg/ffprobe 9.1, uv 0.13 (Homebrew, `/opt/homebrew/bin`), Python 3.12.16 (uv ile). Sistem Python'u 3.15 — **kullanılmaz**, her şey `uv run` ile.
- Repo public: https://github.com/enesalpaslan/aivo — commit'lerde görünen e-posta kullanıcının tercihiyle olduğu gibi bırakıldı.

## Oturum günlüğü

<!-- En yeni kayıt en üstte. Biçim: ### GG.AA.YYYY — Ad · Görevler: ... · Not: ... -->

### 10.12.2026 — Malik Enes Alpaslan
- Gereksinimler okundu; teknoloji (FastAPI + React), mock stratejisi ve v1.1 değişiklik talebi kararlaştırıldı.
- Repo oluşturuldu, ilk commit yüklendi.
- Proje hafızası kuruldu: `CLAUDE.md`, `docs/TASKS.md`, `ARCHITECTURE.md`, `TESTING.md`, `MANUAL_TESTS.md`, `DECISIONS.md`, `PROGRESS.md`.
