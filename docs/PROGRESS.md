# AIVO — İlerleme Durumu

> Her oturumun başında okunur, her görev sonunda güncellenir (`CLAUDE.md` §3, §6).

## Durum özeti

| Alan | Değer |
|---|---|
| Aktif faz | Faz 0 — Geliştirme ortamı ve proje iskeleti |
| Şu anki görev | — (kullanıcı GitHub token'ına `workflow` izni ekleyecek; sonra push + MT-01) |
| Son biten görev | T0.7 README kurulum bölümü |
| Sıradaki görev | 🧪 MT-01, ardından T1.1 Yapılandırma |
| Bekleyen manuel test | — |
| Sürüm | Henüz yok (hedef v1.0.0) |

## Açık sorunlar ve notlar

- **[BEKLİYOR] Push engelli:** GitHub token'ında `workflow` izni yok; `.github/workflows/ci.yml` içeren commit'ler reddediliyor. Kullanıcı token'ı düzenleyip `workflow` kutusunu işaretleyecek, sonra `git push`. Yerelde push edilmemiş commit'ler var.

- Ortam (10.12.2026): Mac M1, 8 GB RAM. Homebrew 7.0, Node 26.15, FFmpeg/ffprobe 9.1, uv 0.13 (Homebrew, `/opt/homebrew/bin`), Python 3.12.16 (uv ile). Sistem Python'u 3.15 — **kullanılmaz**, her şey `uv run` ile.
- Claude'un `preview_start` aracı Masaüstü klasörüne erişemiyor (macOS izni, "Operation not permitted"). Uygulamayı denemek için: `scripts/dev.sh`'ı Bash'te arka planda çalıştır, sonra tarayıcı aracıyla `http://localhost:5173`'e git; iş bitince arka plan görevini durdur.
- macOS bash 3.2: betiklerde `wait -n`, ilişkisel dizi gibi bash 4+ özellikleri kullanılmaz.
- Repo public: https://github.com/enesalpaslan/aivo — commit'lerde görünen e-posta kullanıcının tercihiyle olduğu gibi bırakıldı.

## Oturum günlüğü

<!-- En yeni kayıt en üstte. Biçim: ### GG.AA.YYYY — Ad · Görevler: ... · Not: ... -->

### 10.12.2026 — Malik Enes Alpaslan
- Gereksinimler okundu; teknoloji (FastAPI + React), mock stratejisi ve v1.1 değişiklik talebi kararlaştırıldı.
- Repo oluşturuldu, ilk commit yüklendi.
- Proje hafızası kuruldu: `CLAUDE.md`, `docs/TASKS.md`, `ARCHITECTURE.md`, `TESTING.md`, `MANUAL_TESTS.md`, `DECISIONS.md`, `PROGRESS.md`.
