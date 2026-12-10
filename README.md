# AIVO — Sosyal Medya Platformları İçin AI Video Otomasyonu

[![CI](https://github.com/enesalpaslan/aivo/actions/workflows/ci.yml/badge.svg)](https://github.com/enesalpaslan/aivo/actions/workflows/ci.yml)

KOBİ'ler için, işletmenin marka profiline göre yapay zekâ ile kısa dikey videolar üreten ve bunları içerik serileri hâlinde, onay akışıyla YouTube Shorts, TikTok ve Instagram Reels'te zamanlanmış olarak yayınlayan web uygulaması.

Yazılım Doğrulama ve Geçerleme dersi (2026–2027 Güz) projesi.

## Depo yapısı

| Klasör / dosya | İçerik |
|---|---|
| `GELISTIRME.md` | Geliştirme planı: tüm görevler, manuel test kapıları, nerede kalındığı |
| `CLAUDE.md` | Claude Code'un proje hafızası ve çalışma protokolü |
| `01_Requirements/` | Project Vision, SRS v1.1 (geliştirmeye esas), User Stories, Use Case Specs, Requirements Review, inceleme kanıtları, yardımcı repo değerlendirmesi |
| `02_Test_Planning/` | Test yaklaşımı ve kuralları (`TESTING.md`), test planı, izlenebilirlik matrisi |
| `03_Application/` | Uygulama kodu (`backend/` FastAPI, `frontend/` React), mimari (`ARCHITECTURE.md`), karar kaydı (`DECISIONS.md`) |
| `04_Static_Verification/` | Statik analiz ve kod inceleme raporları |
| `05_Dynamic_Testing/` | Test koşu, coverage ve performans raporları |
| `06_Validation/` | Manuel testler (`MANUAL_TESTS.md`), UAT, kullanılabilirlik testi |
| `07_Defect_Management/` | Hata kaydı (`Defect_Log.md`), değişiklik talepleri |
| `08_Final_Assessment/` | Final rapor ve sürüm notları |
| `tools/` | `check.sh` (tüm kontroller), `dev.sh` (uygulamayı başlatır), yardımcı betikler |

## Kurulum (sıfırdan, macOS)

Gerekenler: Homebrew, Node.js ≥ 20, FFmpeg, uv. Python 3.12'yi uv kendisi indirir.

1. Homebrew yoksa kur (Mac şifresi ister) ve terminale tanıt:
   ```bash
   /bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
   echo 'eval "$(/opt/homebrew/bin/brew shellenv)"' >> ~/.zprofile && eval "$(/opt/homebrew/bin/brew shellenv)"
   ```
2. Araçları kur:
   ```bash
   brew install node ffmpeg uv
   ```
   Videodaki Türkçe yazılar için macOS'taki Arial fontu otomatik kullanılır. Linux'ta `sudo apt install fonts-dejavu-core` kurun ya da `.env`'de `FONT_PATH` ile bir `.ttf` dosyası verin.
3. Repoyu indir ve bağımlılıkları kur:
   ```bash
   git clone https://github.com/enesalpaslan/aivo.git && cd aivo
   (cd 03_Application/backend && uv sync) && (cd 03_Application/frontend && npm ci)
   ```
4. Ortam dosyasını hazırla. `.env` asla repoya eklenmez:
   ```bash
   cp .env.example .env
   ```
   `SECRET_KEY` ve `ENCRYPTION_KEY` için dosyadaki komutlarla yeni değer üretip yaz. Örnek dosyadaki sahte değerlerle uygulama açılmaz; hangi değişkenin hatalı olduğunu Türkçe bir mesajla söyler.

Windows veya Linux'ta aynı araçları kendi paket yöneticinle kurman yeterli. Betikler bash gerektirir (Windows'ta WSL ya da Git Bash).

## Çalıştırma ve test

| Komut | Ne yapar |
|---|---|
| `tools/dev.sh` | Uygulamayı başlatır: http://localhost:5173 (API: http://localhost:8000/api/health). Ctrl+C ile kapanır. |
| `TEST_MODE=true tools/dev.sh` | Test modunda başlatır (saat ileri alma, seriyi hemen çalıştırma; C-07). |
| `tools/check.sh` | Tüm otomatik kontroller: lint, tip, testler, coverage, karmaşıklık, build, gizli bilgi taraması. |
| `tools/check.sh backend` / `frontend` | Yalnızca bir tarafın kontrolleri. |
| `cd 03_Application/backend && uv run pytest -k <ad>` | Tek bir testi çalıştırır. |

Demo hesaplar (`tools/seed_demo.py` ile oluşturulur, Faz 2'den itibaren) `.env.example` içindeki `DEMO_*` değerleridir. Bunlar yalnızca yerel test içindir.

## Temel teknik kararlar

- **Teknoloji yığını:** Backend Python + FastAPI, frontend React (Vite), testler pytest.
- **Dış servisler adaptör arkasında (SRS C-01).** Senaryo, açıklama, konu önerisi (LLM), seslendirme (TTS), görsel ve platform yayını için birer arayüz bulunur.
- **v1.0 tamamen mock/sandbox adaptörlerle çalışır.** Hiçbir ücretli API gerekmez. Testler ve UAT deterministik mock'larla yürütülür. Video birleştirme gerçek **FFmpeg** ile yapılır, yani çıktı gerçek bir MP4'tür.
- **Gerçek LLM desteği v1.1 değişiklik talebi olarak planlanmıştır.** İşletme kullanıcısı Ayarlar'dan kendi API anahtarını girer. Anahtar varsa metin üretimi gerçek LLM ile, yoksa mock ile yapılır. Anahtar şifreli saklanır. LLM hata verirse sistem sessizce mock'a geçmez.
- **Gizli bilgiler depoya girmez (SRS C-02).** Tüm anahtarlar ortam değişkenleriyle (`.env`) verilir. `.env` dosyası `.gitignore`'dadır.

## Çalışma düzeni

Geliştirme Claude Code ile yürütülür. Claude Code'u bu klasörde açıp **"kaldığımız yerden devam et"** demek yeterlidir; Claude `GELISTIRME.md`'ye bakarak sıradaki görevi bulur.

1. Başlamadan önce `git pull` (Claude bunu kendisi yapar).
2. Görevler `GELISTIRME.md`'de sırayla ilerler; başlanan görev `👤 Ad` ile sahiplenilir, böylece iki ekip üyesi aynı işe girmez.
3. Her görev sonunda otomatik kontroller (`tools/check.sh`) yeşil olmalı; ardından tek commit + push (`main` dalı).
4. 🧪 işaretli noktalarda Claude durur ve tarayıcıda manuel test ister (`06_Validation/MANUAL_TESTS.md`).
5. Commit mesajı biçimi: `<tip>: T<id> <özet>` (ör. `feat: T3.1 marka profili API'si`).
