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

Linux'ta aynı araçları kendi paket yöneticinle kurman yeterli.

**Windows (sanal makine veya WSL gerekmez):** PowerShell'de araçları kur, PowerShell'i kapatıp yeniden aç, sonra repoyu indirip başlat:

```powershell
winget install Git.Git OpenJS.NodeJS.LTS Gyan.FFmpeg astral-sh.uv
git clone https://github.com/enesalpaslan/aivo.git; cd aivo
powershell -ExecutionPolicy Bypass -File tools\dev.ps1
```

`tools\dev.ps1` ilk çalıştırmada `.env`'i gizli anahtarlarıyla oluşturur, bağımlılıkları kurar, veritabanını ve demo hesapları hazırlar. Sonra tarayıcıda http://localhost:5173 açılır. Videodaki yazılar için Windows'un Arial fontu kullanılır. `tools/check.sh` gibi diğer betikler bash ister (Git Bash veya WSL).

## Çalıştırma ve test

| Komut | Ne yapar |
|---|---|
| `tools/dev.sh` | Uygulamayı başlatır: http://localhost:5173 (API: http://localhost:8000/api/health). Ctrl+C ile kapanır. |
| `powershell -ExecutionPolicy Bypass -File tools\dev.ps1` | Windows'ta aynısı (PowerShell; `-TestMode` ile test modu). |
| `TEST_MODE=true tools/dev.sh` | Test modunda başlatır (saat ileri alma, seriyi hemen çalıştırma; C-07). |
| `tools/check.sh` | Tüm otomatik kontroller: lint, tip, testler, coverage, karmaşıklık, build, gizli bilgi taraması. |
| `tools/check.sh backend` / `frontend` | Yalnızca bir tarafın kontrolleri. |
| `cd 03_Application/backend && uv run pytest -k <ad>` | Tek bir testi çalıştırır. |

Demo hesaplar (`tools/seed_demo.py` ile oluşturulur, Faz 2'den itibaren) `.env.example` içindeki `DEMO_*` değerleridir. Bunlar yalnızca yerel test içindir.

## Teslim bilgileri (final projesi)

| Alan | Değer |
|---|---|
| Depo | https://github.com/enesalpaslan/aivo |
| Sürümler | `v1.0` (`11aca35`, ilk test edilmiş sürüm) · `v1.1` (teslim; CR-01 sonrası) — `git tag -l` |
| Teslim commit'i | `v1.1` etiketinin gösterdiği commit (`git rev-parse v1.1`) |
| CI | https://github.com/enesalpaslan/aivo/actions (`.github/workflows/ci.yml`) |
| Yönerge eksik analizi | `08_Final_Assessment/Yonerge_Eksik_Analizi.md` |

### Teslim belgeleri

| Yönerge | Belge |
|---|---|
| §2 Aşama 1 | `01_Requirements/` — Project_Vision, SRS, User_Stories, Use_Case_Specs, Requirements_Review (PDF), `Review_Evidence/` |
| §3 STP, test tasarımı | `02_Test_Planning/Software_Test_Plan.pdf`, `Risk_Analysis.xlsx`, `Test_Cases.xlsx`, `Traceability_Matrix.xlsx`, `Test_Data/` |
| §4.3–4.4 İnceleme ve statik analiz | `04_Static_Verification/Code_Review_Report.pdf`, `Static_Analysis_Report.pdf` |
| §5 Dinamik testler, CI | `05_Dynamic_Testing/Unit_Test_Report.pdf`, `Integration_Test_Report.pdf`, `System_Test_Report.pdf`, `CI_Report.pdf`, `Coverage_Report/`, `raw/`, `reports/` |
| §6.1 UAT | `06_Validation/UAT_Report.pdf` (değerlendirici grup doldurur), `UAT_Guide.pdf`, `Usability_Test.pdf` |
| §6.2–6.3 Hata, değişiklik, regresyon | `07_Defect_Management/Bug_Report.xlsx`, `Change_Request.pdf`, `Regression_Test_Report.pdf`, `Defect_Log.md` |
| §7–8 Sonuç | `08_Final_Assessment/Quality_Metrics_Report.pdf`, `VV_Summary_Report.pdf`, `Individual_Contributions.pdf`, `AI_Usage_Declaration.pdf` |

### Testleri ve raporları yeniden üretme

| Komut (depo kökünden) | Çıktı |
|---|---|
| `tools/check.sh` | Tüm statik analiz ve otomatik testler, kapsam |
| `cd 03_Application/frontend && npm run test:coverage` | Arayüz kapsamı |
| `tools/loadtest/run_loadtest.sh` | NFR-01 yük testi (Locust) |
| `tools/perf/run_render_benchmark.sh` · `tools/perf/run_scheduler_timeliness.sh` | NFR-02, NFR-08 ölçümleri |
| `cd 03_Application/backend && uv run python ../../tools/traceability/traceability.py` | `02_Test_Planning/Traceability.md` |
| `uv run --no-project --with openpyxl python tools/reports/build_deliverables.py` | Risk, Test Cases, RTM, Bug Report (XLSX) |
| `uv run --no-project --with markdown python tools/reports/md_to_pdf.py` | Raporların PDF hâlleri (Google Chrome gerekir) |
| `tools/reports/create_issues.sh` | Hata kayıtlarını GitHub Issues'a aktarır (`gh auth login` gerekir) |

### Araçlar ve sürümler

Python 3.12 (uv) · FastAPI 0.166 · SQLAlchemy 2.1 · pytest 9.2 · coverage.py 7.18 · ruff 0.17 · mypy 2.4 · bandit 1.9 · radon 6.0 · Locust 2.48 · Node 24+ · React 19.3 · Vite 8.4 · Vitest 5.1 · TypeScript 7.0 · oxlint 1.97 · FFmpeg. Ayrıntı: `02_Test_Planning/Test_Plan.md` §4.1.

### Test verisi

Kurgusal; demo hesaplar `tools/seed_demo.py`, referans veri `tools/seed_reference.py`. Ayrıntı: `02_Test_Planning/Test_Data/README.md`.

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
