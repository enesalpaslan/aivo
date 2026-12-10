# AIVO — İlerleme Durumu

> Her oturumun başında okunur, her görev sonunda güncellenir (`CLAUDE.md` §3, §6).

## Durum özeti

| Alan | Değer |
|---|---|
| Aktif faz | Faz 1 — Çekirdek altyapı |
| Şu anki görev | — |
| Son biten görev | T1.1 Yapılandırma |
| Sıradaki görev | T1.2 Veritabanı |
| Bekleyen manuel test | — |
| Sürüm | Henüz yok (hedef v1.0.0) |

## Açık sorunlar ve notlar


- Ortam (10.12.2026): Mac M1, 8 GB RAM. Homebrew 7.0, Node 26.15, FFmpeg/ffprobe 9.1, uv 0.13 (Homebrew, `/opt/homebrew/bin`), Python 3.12.16 (uv ile). Sistem Python'u 3.15 — **kullanılmaz**, her şey `uv run` ile.
- Claude'un `preview_start` aracı Masaüstü klasörüne erişemiyor (macOS izni, "Operation not permitted"). Uygulamayı denemek için: `scripts/dev.sh`'ı Bash'te arka planda çalıştır, sonra tarayıcı aracıyla `http://localhost:5173`'e git; iş bitince arka plan görevini durdur.
- macOS bash 3.2: betiklerde `wait -n`, ilişkisel dizi gibi bash 4+ özellikleri kullanılmaz.
- T1.1'den itibaren uygulama `.env` olmadan açılmaz (SECRET_KEY, ENCRYPTION_KEY zorunlu). Bu makinede kök `.env` rastgele anahtarlarla oluşturuldu (gitignore'da). Ekip arkadaşı kendi `.env`'ini README §4'teki gibi üretmeli.
- Testler `tests/conftest.py`'deki `settings` fikstürünü / `make_settings()` kullanır; kabuktaki AIVO ortam değişkenleri otomatik temizlenir.
- Repo public: https://github.com/enesalpaslan/aivo — commit'lerde görünen e-posta kullanıcının tercihiyle olduğu gibi bırakıldı.

## Oturum günlüğü

<!-- En yeni kayıt en üstte. Biçim: ### GG.AA.YYYY — Ad · Görevler: ... · Not: ... -->

### 10.12.2026 (2) — Malik Enes Alpaslan
- Faz 0 bitti: T0.1–T0.7, MT-01 geçti. CI yeşil.
- GitHub token'ına `workflow` izni eklendi (CI dosyası push edilebiliyor).

### 10.12.2026 — Malik Enes Alpaslan
- Gereksinimler okundu; teknoloji (FastAPI + React), mock stratejisi ve v1.1 değişiklik talebi kararlaştırıldı.
- Repo oluşturuldu, ilk commit yüklendi.
- Proje hafızası kuruldu: `CLAUDE.md`, `docs/TASKS.md`, `ARCHITECTURE.md`, `TESTING.md`, `MANUAL_TESTS.md`, `DECISIONS.md`, `PROGRESS.md`.
