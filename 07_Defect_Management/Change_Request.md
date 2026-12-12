# AIVO — Değişiklik Talebi (Change Request) CR-01

| Alan | Değer |
|---|---|
| CR ID | CR-01 |
| Başlık | Seri üretim hattının beklenmeyen hatalara dayanıklı hâle getirilmesi ve referans verisinin düzeltilmesi (D-006, D-005) + kalite araçları |
| Talep eden | Geliştirici/QA ekibi (NFR-08 ölçümünde bulunan hatalar sonucunda) |
| Tarih | Talep ve uygulama 11.12.2026; bu belge 12.12.2026'da kayda geçirildi (değişiklik o tarihte kod ve testlerle uygulanmış, `Defect_Log.md`'ye ve `DECISIONS.md` K-72'ye işlenmişti) |
| Temel sürüm | **v1.0** — `11aca35` (sistem testlerinden geçmiş ilk sürüm) |
| Hedef sürüm | **v1.1** |
| Öncelik | Yüksek (Must gereksinimi FR-18 ve NFR-05'i etkiler; sessiz kayıp riski — SC-09) |
| Durum | Uygulandı · Retest ve regresyon geçti · Kapatıldı |

## 1. Gerekçe

v1.0, SRS 2.6 referans verisiyle NFR-08 zamanlayıcı ölçümünden geçti (yayın 20/20, seri 10/10 ≤ 2 dk), ancak ölçüm sırasında sunucu günlüğünde iki gerçek hata görüldü:

- **D-006 (Orta):** Seri üretim hattında `AppError` dışındaki beklenmeyen bir istisna çalıştırmayı `RUNNING` durumunda bırakıyordu; konu `IN_PROGRESS`'te kalıyor, kullanıcıya bildirim gitmiyordu. Yalnızca uygulama yeniden başlatılınca kurtarma kancası kapatıyordu. Bu, Project Vision SC-09'un ("seride sessiz kayıp olmaması") ve NFR-05'in ("beklenmeyen hatada sistem tanımlı davranır") ihlalidir.
- **D-005 (Orta):** Referans test verisi (`tools/seed_reference.py`) marka profillerine FR-15a listesinde olmayan sektör değerleri yazıyordu; D-006'yı tetikleyen bu bozuk veriydi ve performans ölçümlerinin güvenilirliğini etkiliyordu.

## 2. Değişiklik

| # | Değişiklik | Dosya | Commit |
|---|---|---|---|
| 1 | Seri üretiminin iki adımında (`produce`, `after_render`) beklenmeyen istisnalar yakalanır: hata günlüğe yazılır, çalıştırma `SKIPPED` (neden `INTERNAL_ERROR`), konu kuyruğun başına döner, `SERIES_RUN_SKIPPED` bildirimi oluşur | `03_Application/backend/app/services/series_production.py` (+7 satır) | `a283c3d` |
| 2 | Referans verisi sektörleri doğrudan `Sector` enum'undan alınır | `03_Application/backend/app/reference_data.py` | `a283c3d` |
| 3 | Regresyon testleri: 2 yeni (D-006), 1 güçlendirilmiş (D-005: tüm profiller ORM ile okunur) | `tests/unit/test_series_production.py`, `tests/unit/test_reference_data.py` | `a283c3d` |
| 4 | Kalite araçları (davranış değişikliği yok): izlenebilirlik matrisi üreticisi ve testleri, arayüz kapsam ölçümü | `tools/traceability/`, `tests/unit/test_traceability_tool.py`, `frontend/vite.config.ts`, `package.json` | `c0d452c`, `d61a6e6` |

## 3. Etki analizi

| Alan | Etkilenen |
|---|---|
| Gereksinimler | FR-18 (seri çalıştırması), FR-13 (SERIES_RUN_SKIPPED bildirimi), NFR-05 (hata yönetimi), NFR-06 (dayanıklılık), SRS 2.6 (referans veri), SC-09 |
| SRS değişikliği | Gerekmedi: değişiklik SRS'teki davranışı (SRS 5.5 SKIPPED + neden + bildirim) sağlamak içindir; yeni gereksinim yok. Hata kodu `INTERNAL_ERROR` SRS 6.5'te tanımlı. |
| Modüller | Seri üretim servisi (`series_production`), referans veri modülü; çağıran: iş kuyruğu (`jobs/worker`), render kancaları |
| Testler | `test_series_production.py` (25 test), `test_series_runs.py` (23), `test_topic_lifecycle.py` (11), `test_run_next_slot.py` (8), `test_series_production_e2e.py` (1), `test_render_recovery.py` (5), `test_reference_data.py` (6); performans PT-03 |
| RTM | `02_Test_Planning/Traceability_Matrix.xlsx` — FR-18/NFR-05 satırlarına D-006, retest; sürüm sütunu v1.0 / v1.1 |
| Risk | Düşük: yakalama yalnızca beklenmeyen istisnalar içindir; tanımlı hatalar (`AppError`) önceki yoldan devam eder. Risk: gerçek bir programlama hatasının "SKIPPED" ile örtülmesi → önlem: hata `log.exception` ile yığın iziyle günlüğe yazılır. |

## 4. Doğrulama

- **Retest (düzeltilen hatalar):** yeni/güçlendirilmiş 3 test v1.0 kodunda **Fail**, v1.1 kodunda **Pass** (`05_Dynamic_Testing/raw/retest_new_tests_on_v1.0_11aca35.xml`); PT-03 tekrarında günlükte hata yok.
- **Regresyon:** v1.0'daki 1.991 testin tamamı v1.1'de yeniden yürütüldü; durum değişikliği yok. Ayrıntı: `07_Defect_Management/Regression_Test_Report.md`.

## 5. Onay

| Rol | Ad | Karar | Tarih |
|---|---|---|---|
| Geliştirici/QA | Malik Enes Alpaslan | Onaylandı, uygulandı | 11.12.2026 |
| Geliştirici/QA | tigergetir | | |
