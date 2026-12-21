# AIVO — Sürüm Notları

Her sürüm bir git etiketiyle işaretlidir. `v1.2.0` ve sonrası için GitHub Releases sayfası, etiket gönderildiğinde `.github/workflows/release.yml` tarafından bu dosyadaki ilgili bölümden otomatik oluşturulur.

## v1.2.0

**Tarih:** 21.12.2026 · **Temel:** `v1.1` · **Amaç:** v2.0 (CR-03) çalışmalarına başlamadan önceki son kararlı sürüm.

### Yenilikler
- **İsteğe bağlı gerçek demo modu (CR-02, K-75):** `ADAPTER_MODE=real` ile senaryo, açıklama, konu önerisi ve seslendirme Gemini'den; sahne görselleri Pixabay'den (K-76). Varsayılan mod `mock` kalır; otomatik testler ve UAT her zaman mock. Kabul testi MT-18 geçti.
- **Gemini geçici hatalarına dayanıklılık (K-78):** 429/5xx yanıtlarında aynı model bir kez daha, ardından yedek model denenir.
- **Windows'ta sanal makinesiz kurulum (D-007):** `tools/dev.ps1` tek komutla `.env`, bağımlılık, veritabanı ve demo hesapları hazırlar. Gerçek bir Windows makinesinde henüz denenmedi.

### Düzeltilen hatalar
- **D-009:** Onay API testleri günün belirli bir saatinde koşunca başarısız oluyordu (test saati sabitlendi).
- **D-010:** `TEST_MODE=true tools/dev.sh` test modunu açmıyordu (`.env` komut satırı değerini eziyordu). Temiz kurulum testi MT-16'da bulundu; regresyon testi eklendi.

### Kalite
- `tools/check.sh` yeşil: 2.087 backend testi, statement kapsamı %100, branch kapsamı %99,6; lint, tip, güvenlik, karmaşıklık, arayüz testleri ve build başarılı.
- Tüm Must gereksinimler karşılandı (`02_Test_Planning/Traceability.md`). NFR-07 (kullanılabilirlik, Should) testi yeni arayüzle v2.0'da yapılacak (T26.3).

### Bilinen sınırlamalar
- Sosyal medya yayını sandbox'tır (gerçek platformlara gönderilmez); gerçek yayın v2.0'da (Faz 23).
- **D-008 (açık):** Sandbox izin sayfasındaki sahte hesap adı varsayılan olarak herkes için `aivo_demo`; aynı veritabanında birden çok kullanıcı test ederken elle değiştirilmeli.
- Gerçek demo modu sunucu `.env`'indeki anahtarlarla çalışır; Gemini önizleme TTS modelinde Türkçe telaffuz zaman zaman kararsız olabilir.

## v1.1

**Etiket:** `v1.1` (`cd55b62`) · **Tarih:** 12.12.2026 · Ders final teslim sürümü.

- **CR-01:** Seri üretim hattı beklenmeyen hatalara dayanıklı hâle getirildi (D-006: çalıştırma RUNNING'de kalmıyor, FAILED + bildirim) ve referans verisindeki geçersiz sektör değerleri düzeltildi (D-005).
- Kalite araçları ve teslim belgeleri: test planı, izlenebilirlik matrisi, test/statik analiz/kalite metrik raporları, V&V özeti (`08_Final_Assessment/VV_Summary_Report.md`).
- Regresyon: `07_Defect_Management/Regression_Test_Report.md`.

## v1.0

**Etiket:** `v1.0` (`11aca35`) · **Tarih:** 11.12.2026 · Sistem testlerinden geçen ilk sürüm.

- SRS v1.1'deki tüm Must gereksinimler: hesap ve rol yönetimi, marka profili, video projesi ve senaryo, FFmpeg ile 1080×1920 video üretimi ve kota, açıklama/hashtag, sosyal hesap bağlama (sandbox), elle ve otomatik yayın planlama (BR-09 yeniden deneme), içerik serisi ve konu kuyruğu, otomatik seri üretimi, onay akışı, bildirimler, sistem yöneticisi, test modu.
- Tarayıcı kabul testleri MT-01…MT-14, performans ölçümleri NFR-01…NFR-06 geçti.
- Tüm dış servisler mock/sandbox (K-02).
