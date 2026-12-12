# 05 — Dinamik Test

Kod çalıştırılarak yapılan testlerin sonuçları. Test kodları uygulamayla birlikte `03_Application/backend/tests/` ve `03_Application/frontend/src/` altında durur; bu klasörde **sonuçlar ve raporlar** bulunur.

| Dosya | İçerik | Görev |
|---|---|---|
| `Test_Report_v1.0.md` | Test sayıları, geçen/kalan, coverage (NFR-09), bilinen hatalar | T17.3 |
| `reports/` | Yük testi (NFR-01), render süresi (NFR-02), zamanlayıcı zamanlılığı (NFR-08) ölçümleri | T16.6–T16.8 |
| `Test_Report_v1.1.md` | v1.1 regresyon sonuçları | T18.6 |

## Ölçümler

| Rapor | Gereksinim | Sonuç | Nasıl yeniden üretilir |
|---|---|---|---|
| `reports/NFR-01_yuk_testi.md` (+ ham CSV) | NFR-01 API yanıt süresi | Geçti (p95 14 ms, hata 0) | `tools/loadtest/run_loadtest.sh` (≈ 6 dk) |
| `reports/NFR-02_render_suresi.md` | NFR-02 render süresi | Geçti (10/10 ≤ 120 sn, medyan 6,1 sn) | `tools/perf/run_render_benchmark.sh` (≈ 1 dk) |
| `reports/NFR-08_zamanlayici.md` | NFR-08 zamanlayıcı zamanlılığı | Geçti (yayın 20/20, seri 10/10; gecikme ≤ 4,2 sn) | `tools/perf/run_scheduler_timeliness.sh` (≈ 6 dk) |

## Test raporları (yönerge §5)

| Dosya | İçerik |
|---|---|
| `Unit_Test_Report.md` | Birim testleri, teknik tasarım tabloları (BVA, EP, karar tablosu, durum geçişi, error guessing), kapsam |
| `Integration_Test_Report.md` | API/veritabanı/süreç entegrasyonu, hata yayılımı, D-009 |
| `System_Test_Report.md` | Uçtan uca MT-01…MT-17, performans, güvenlik, kullanılabilirlik |
| `Coverage_Report/` | coverage.py (backend) ve V8 (arayüz) HTML/XML kapsam raporları |
| `raw/` | Koşuların özgün JUnit XML çıktıları (commit kısa SHA'sıyla) |
