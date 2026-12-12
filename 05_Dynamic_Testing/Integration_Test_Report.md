# AIVO — Integration Test Report (Entegrasyon Test Raporu)

| Alan | Değer |
|---|---|
| Ürün / sürüm | AIVO v1.0 sürüm adayı · commit `3295ee6` (main) |
| Koşu tarihi | 12.12.2026 |
| Ortam | macOS (Darwin 25.5), Python 3.12.16; SQLite (geçici dosya / bellek içi); gerçek FFmpeg; gerçek `uvicorn` süreci (yeniden başlatma testi) |
| Araçlar | pytest 9.2 + FastAPI TestClient; Alembic; coverage.py 7.18 |
| Ham çıktı | `05_Dynamic_Testing/raw/backend_junit_3295ee6.xml` (sınıf adları `tests.api.*`, `tests.integration.*`, `tests.security.*`) |
| Kapsam raporu | `05_Dynamic_Testing/Coverage_Report/backend_html/index.html` |
| Yeniden üretme | `cd 03_Application/backend && uv run pytest tests/api tests/integration tests/security` |

## 1. Özet

| Gösterge | Hedef (yönerge §5) | Gerçekleşen |
|---|---|---|
| Entegrasyon testi | ≥ 6 | **596** |
| Pass / Fail / Blocked / Not Run | — | **596 / 0 / 0 / 0** |
| Süre | — | 142 sn |

| Grup | Klasör | Dosya | Test | Neyi birleştirir |
|---|---|---|---|---|
| API / bileşen | `backend/tests/api/` | 33 | 562 | HTTP katmanı + servis + veritabanı + iş kuyruğu + mock/sandbox adaptörler |
| Süreç ve şema | `backend/tests/integration/` | 2 | 3 | Alembic göçleri ↔ ORM modelleri; gerçek `uvicorn` süreci + SQLite dosyası (SIGKILL ve yeniden başlatma) |
| Güvenlik (uçtan uca) | `backend/tests/security/` | 2 | 31 | Tam uygulama akışı + günlük dosyası + veritabanı taraması; adaptör hata enjeksiyonu |

## 2. Kapsam: modüller arası veri akışı, API/veritabanı ve hata yayılımı

### 2.1. Temsilî test senaryoları

| Test ID | Gereksinim | Amaç | Tür | Test verisi / adımlar | Beklenen | Gerçek | Test |
|---|---|---|---|---|---|---|---|
| IT-01 | FR-08, NFR-02 | Proje → senaryo → render iş kuyruğu → FFmpeg → dosya | Pozitif | Moda Kahve profili, 60 sn hedefli proje; `POST /script`, `POST /render`, iş kuyruğu boşaltılır | Proje RENDERED, 1080×1920 MP4 (ffprobe), kota 1, "Video hazır" bildirimi | Beklenen gibi | `api/test_projects_render.py::test_render_end_to_end` |
| IT-02 | FR-08, NFR-05 | Adaptör hatasının servise ve API'ye yayılımı | Negatif | TTS adaptörüne geçersiz çıktı enjekte edilir | Proje RENDER_FAILED, neden `TTS_FAILED`, kota düşmez | Beklenen gibi | `api/test_projects_render.py::test_render_tts_fault_fails_project` |
| IT-03 | FR-18, BR-16 | Zamanlayıcı → seri çalıştırması → proje → render → yayın | Pozitif | ACTIVE seri, test saati üretim zamanına ilerletilir | Çalıştırma COMPLETED, yayın PENDING_APPROVAL, APPROVAL_REQUIRED bildirimi | Beklenen gibi | `api/test_series_production_e2e.py::test_active_series_produces_video_and_pending_post` |
| IT-04 | FR-19, BR-17 | Onay → yayın durumu → konu kuyruğu | Pozitif/Negatif | Onay bekleyen yayın; onay sonra ret | 200 SCHEDULED; ikinci istek 409 `POST_STATE_INVALID` | Beklenen gibi | `api/test_approval_api.py::test_approve_then_second_call_state_invalid` |
| IT-05 | NFR-05 | Hata işleyicileri: doğrulama ve beklenmeyen istisna | Negatif | Eksik alan, yanlış tip, bozuk JSON, kasıtlı istisna | 400 `VALIDATION_ERROR` + alanlar; 500 `INTERNAL_ERROR`, gövdede yığın izi/SQL yok; servis yanıt vermeye devam eder | Beklenen gibi | `api/test_error_handlers.py` (10 test) |
| IT-06 | NFR-04 | Rota listesinden üretilen erişim matrisi | Negatif | 43 korumalı uç nokta × {belirteçsiz, geçersiz, süresi dolmuş, çıkış yapılmış}, × rol, kimlikli 26 uç nokta × başka hesabın kaydı | 401 / 403 / 404 | Beklenen gibi | `api/test_access_matrix.py` (288 test) |
| IT-07 | NFR-06 | Veritabanı şeması ↔ modeller | Pozitif | Boş veritabanına `alembic upgrade head`, sonra `downgrade base` + tekrar `upgrade` | Şema modellerle aynı; geri alma/yineleme hatasız | Beklenen gibi | `integration/test_migrations.py` (2 test) |
| IT-08 | NFR-06 | Süreç zorla sonlandırılınca veri korunması | Pozitif | Gerçek `uvicorn` çalışırken yarım kalmış render/yayın/seri işi yazılır; SIGKILL; yeniden başlatma | Commit edilmiş satırların %100'ü korunur; yarım işler RENDER_FAILED / FAILED / SKIPPED (`INTERRUPTED`) + 3 bildirim | Beklenen gibi | `integration/test_restart.py` |
| IT-09 | NFR-03 | Tam akış sonrası hassas veri taraması | Pozitif | Kayıt, giriş, profil, proje, sandbox OAuth, yayın, çıkış | DB'de, API yanıtlarında ve günlükte düz metin parola/belirteç 0 | Beklenen gibi | `security/test_sensitive_data.py` (3 test) |
| IT-10 | NFR-05 | SQL enjeksiyonu ve adaptör hata enjeksiyonu | Negatif | 12 SQL yükü × metin alanları, sorgu ve yol parametreleri; her metin/ses/görsel adaptörüne zaman aşımı/5xx/geçersiz çıktı | 500 yok, sızıntı yok, tanımlı hata kodu; sonraki istek normal | Beklenen gibi | `security/test_input_robustness.py` (28 test) |

### 2.2. Gereksinim bazında dağılım

Her gereksinimin hangi entegrasyon testleriyle doğrulandığı ve sonuçları: `02_Test_Planning/Traceability.md` (`tools/traceability/traceability.py` gerçek koşu sonuçlarıyla üretir).

## 3. Kapsam (coverage)

Birim + entegrasyon testlerinin birlikte koşusu: **statement %100,0 (4.382/4.382), branch %100,0 (682/682)** — coverage.py, `branch = true`. Dışlananlar: `app/cli.py` (etkileşimli komut satırı) ve 1 satır savunma dalı; gerekçeler `04_Static_Verification/Static_Analysis_Report.md`.

## 4. Bulunan hatalar

| Bug ID | Bulgu | Durum |
|---|---|---|
| D-009 | `api/test_approval_api.py`'deki 5 test test modu saatini **gerçek saatle** başlatıp sabit 18:00 slotu kullanıyor; onay penceresi slot − 60 dk'da kapandığı için İstanbul saatiyle 17:00–18:00 arasında koşulursa başarısız oluyor. Ekip arkadaşının 12.12.2026 koşusunda (17:3x) bulundu; saat 17:30'a sabitlenerek yeniden üretildi (5 Fail), 09:00 ve 16:30'da 5 Pass. Tüm takım 17:30 ve 23:58'de koşuldu: başka zamana bağlı test yok. Uygulama hatası değil, testin zamana bağımlılığı. | Açık (Düşük) — düzeltme: başlangıç saatini sabitlemek |

Bu raporun koşusu 21:3x'te yapıldığından 596 testin tamamı geçti; D-009 bu sonucu değiştirmez ama raporlanmıştır.

## 5. Sınırlılıklar

- Dış servisler (LLM, TTS, görsel, sosyal platformlar) v1.0'da mock/sandbox'tır; gerçek servis entegrasyonu v1.1 değişiklik talebi kapsamındadır.
- Testler bellek içi veya geçici SQLite kullanır; üretim veritabanı da SQLite olduğundan fark yoktur.
