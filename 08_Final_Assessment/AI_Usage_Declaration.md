# AIVO — Yapay Zekâ Kullanım Beyanı (AI Usage Declaration)

> **TASLAK — öğrenciler kontrol edip kendi kullanımlarını ekleyerek imzalamalıdır.** Aşağıdakiler depo geçmişinden ve proje dosyalarından (`CLAUDE.md`, commit'lerdeki `Co-Authored-By` satırları, `GELISTIRME.md` oturum günlüğü) doğrulanabilir.

## 1. Kullanılan araçlar

| Araç | Sürüm / model | Kim kullandı |
|---|---|---|
| Claude Code (Anthropic) — masaüstü uygulaması, Code sekmesi | Claude Opus 5.5 | Malik Enes Alpaslan; ekip arkadaşı (PR #1'deki koşu raporu: "Testleri yapan: Claude") |
| Claude'un yerleşik tarayıcısı ve Claude in Chrome | — | Tarayıcı kabul testleri (MT) |
| (öğrenciler başka araç kullandıysa ekler) | | |

## 2. Kullanım amacı

| Alan | Yapay zekânın rolü | Kanıt |
|---|---|---|
| Gereksinimler (Aşama 1) | (öğrenciler belirtir: kullanıldı mı, hangi ölçüde) | `01_Requirements/` |
| Uygulama kodu | Görev listesine (`GELISTIRME.md`) göre kodun büyük bölümü Claude Code tarafından yazıldı; öğrenci görevleri başlattı, kararları onayladı, belirsizlikleri yönetti | Commit'lerdeki `Co-Authored-By: Claude …` satırları; `03_Application/DECISIONS.md` (74 karar, VARSAYIM etiketlileri öğrenci gözden geçirmesine açık) |
| Testler | Birim/entegrasyon/güvenlik testleri Claude tarafından, SRS'e göre ve çoğunlukla koddan önce yazıldı | `tests/`, `@pytest.mark.req` etiketleri |
| Tarayıcı kabul testleri | MT-01…MT-15 Claude tarafından gerçek tarayıcıda yürütüldü; adımlar ve sonuçlar kaydedildi | `06_Validation/MANUAL_TESTS.md`, `evidence/` |
| Ölçümler ve raporlar | Performans ölçüm betikleri, test raporları, metrikler, V&V özeti Claude tarafından hazırlandı | `05_…`, `08_…`, `tools/` |

## 3. Üretilen çıktının doğrulanması

Yapay zekâ çıktısına doğrudan güvenilmedi; şu bağımsız kontrollerden geçti:

1. **SRS'e bağlılık:** her test bir gereksinim kimliğiyle etiketli; izlenebilirlik matrisi gerçek test koşularından otomatik üretilir.
2. **Otomatik kapılar:** her commit öncesi `tools/check.sh` (lint, tip, güvenlik, testler, kapsam ≥ %80/%70, karmaşıklık, gizli bilgi taraması) ve CI.
3. **Gerçek ortam testleri:** uygulama gerçek tarayıcıda kullanıcı gibi denendi; performans gerçek süreçlerle ölçüldü.
4. **İnsan kontrolü:** ekip arkadaşı projeyi başka ortamlarda bağımsız kurup test etti (PR #1) ve 3 hata buldu; öğrenci kararları (`DECISIONS.md`) gözden geçirdi.
5. **Yeniden üretme:** iddia edilen her hata ve sonuç (ör. D-009) ayrıca yeniden üretilerek doğrulandı; ham çıktılar depoda.

## 4. Yapay zekâ çıktısında bulunan hatalar ve düzeltmeler

| Bulgu | Nasıl bulundu | Düzeltme |
|---|---|---|
| D-001…D-004: arayüz ve günlük hataları (ör. D-003: günlükte OAuth kodu açık yazılıyordu) | Tarayıcı kabul testleri | Regresyon testleriyle düzeltildi |
| D-005: Claude'un yazdığı referans verisi geçersiz sektör değerleri içeriyordu | Performans ölçümü günlüğü | Düzeltildi (CR-01) |
| D-006: seri hattında beklenmeyen hata yolu eksikti | Aynı ölçüm | Düzeltildi (CR-01) |
| D-007…D-009: Windows satır sonları, kullanılabilirlik protokolü, zamana bağlı test | Ekip arkadaşının bağımsız denemesi | Kaydedildi, ertelendi |
| Süreç hataları: kontrol sonucu belli olmadan commit atılması (T13.2), kayıt adımlarının zincirde atlanması (T14.1, T16.3) | Claude'un kendi kontrolü | Ayrı commit'le tamamlandı; çalışma kuralı güncellendi (`GELISTIRME.md` §2) |
| Kendi ölçüm betiğindeki hata (yanlış senaryo biçimi, T16.7) | İlk ölçüm denemesi | Betik düzeltildi, ölçüm baştan alındı |

## 5. Akademik dürüstlük beyanı

- Uydurma test çıktısı veya hata kaydı yoktur; tüm sonuçlar depodaki ham çıktılarla (`05_Dynamic_Testing/raw/`, `reports/`, `evidence/`) desteklenir. Yapılmamış faaliyetler (bağımsız UAT, kullanılabilirlik testi, karşı yön kod incelemesi) raporlarda açıkça "Not Run / yapılacak" olarak belirtilmiştir.
- Gerçek kişisel veri, parola, belirteç veya API anahtarı depoya yüklenmemiştir (gizli bilgi taraması her commit'te).
- Öğrenciler teslim edilen kodu ve testleri açıklayabilmekle yükümlüdür; sunuma hazırlık için `03_Application/ARCHITECTURE.md`, `DECISIONS.md` ve test raporları kullanılmalıdır.

## İmzalar

| Öğrenci | İmza | Tarih |
|---|---|---|
| Malik Enes Alpaslan | | |
| (ekip arkadaşı) | | |
