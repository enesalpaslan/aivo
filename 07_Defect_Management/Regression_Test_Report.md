# AIVO — Regression Test Report (v1.0 → v1.1)

| Alan | Değer |
|---|---|
| Değişiklik | CR-01 (`07_Defect_Management/Change_Request.md`): D-006 seri hattı dayanıklılığı, D-005 referans verisi, kalite araçları |
| Önce | v1.0 — `11aca35` |
| Sonra | v1.1 — `3295ee6` (kod; sonraki commit'ler yalnızca belge) |
| Koşu tarihi | 12.12.2026 (iki sürüm aynı makinede, aynı araçlarla art arda) |
| Araç | pytest 9.2.0 + coverage.py 7.18.0, JUnit XML |
| Ham çıktı | `05_Dynamic_Testing/raw/backend_junit_11aca35.xml` (önce), `backend_junit_3295ee6.xml` (sonra), `retest_new_tests_on_v1.0_11aca35.xml` (retest kanıtı) |

## 1. Retest — düzeltilen hatalar

Düzeltmeyle eklenen veya güçlendirilen testler önce **v1.0 kodu** üzerinde, sonra **v1.1 kodu** üzerinde yürütüldü (önce kırmızı, sonra yeşil).

| Test ID | Bug ID | Test | v1.0 (`11aca35`) | v1.1 (`3295ee6`) |
|---|---|---|---|---|
| RT-01 | D-006 | `tests/unit/test_series_production.py::test_unexpected_error_in_step1_skips_run` | **Fail** (`LookupError` yayıldı, çalıştırma RUNNING'de kaldı) | Pass |
| RT-02 | D-006 | `tests/unit/test_series_production.py::test_unexpected_error_in_step2_skips_run` | **Fail** (`RuntimeError` yayıldı) | Pass |
| RT-03 | D-005 | `tests/unit/test_reference_data.py::test_full_reference_counts` (profiller ORM ile okunur) | **Fail** (`LookupError: 'BEAUTY' is not among the defined enum values`) | Pass |
| RT-04 | D-005, D-006 | PT-03 zamanlayıcı ölçümü (sunucu günlüğü) | 2 hata türü günlükte (`'BEAUTY'`, `'SERVICES'`) | Günlükte hata 0; yayın 20/20, seri 10/10 Pass |

## 2. Regresyon — değişiklikten etkilenebilecek mevcut işlevler

v1.0'da bulunan **1.991 backend testinin tamamı** v1.1'de yeniden yürütüldü (yönerge asgari: 5). Değişikliğin dokunduğu modüllere doğrudan bağlı mevcut testler:

| Test grubu | Neden etkilenebilir | Test sayısı | v1.0 | v1.1 |
|---|---|---|---|---|
| `test_series_production.py` (mevcut) | Değişen dosyanın kendisi | 25 | 25 Pass | 25 Pass |
| `test_series_runs.py` | Seri çalıştırması, `skip_run` | 23 | 23 Pass | 23 Pass |
| `test_topic_lifecycle.py` | Konunun kuyruğa dönmesi | 11 | 11 Pass | 11 Pass |
| `test_run_next_slot.py` | Test modu "sonraki slotu üret" | 8 | 8 Pass | 8 Pass |
| `api/test_series_production_e2e.py` | Zamanlayıcı → üretim → yayın (uçtan uca) | 1 | Pass | Pass |
| `test_render_recovery.py` | Render kancaları (`after_render` çağıran) | 5 | 5 Pass | 5 Pass |
| `test_reference_data.py` (diğer 5) | Değişen veri üreticisi | 5 | 5 Pass | 5 Pass |
| `test_notification_events.py` | SERIES_RUN_SKIPPED bildirimi | 10 | 10 Pass | 10 Pass |

## 3. Önce / sonra karşılaştırması

| Ölçüt | v1.0 | v1.1 |
|---|---|---|
| Backend test (Pass / Fail / Blocked / Not Run) | 1.991 / 0 / 0 / 0 | 1.998 / 0 / 0 / 0 |
| Yeni test | — | +7 (RT-01, RT-02, izlenebilirlik aracı 5 test) |
| Sonucu değişen mevcut test | — | **0** (ortak 1.991 testin hepsi iki sürümde Pass) |
| Silinen test | — | 0 |
| Statement / branch coverage | %100 (4.375) / %100 (682) | %100 (4.382) / %100 (682) |
| Arayüz testleri (Vitest) | 235 Pass (değişmedi) | 235 Pass |
| Statik analiz (ruff, mypy, bandit H/M) | 0 / 0 / 0-0 | 0 / 0 / 0-0 |

## 4. Yeni hatalar ve kalan riskler

- **Değişiklikten kaynaklı yeni hata:** yok.
- **v1.1 adayında bulunan, değişiklikle ilgisiz hatalar:** D-007 (Windows satır sonları), D-008 (kullanılabilirlik protokolü), D-009 (zamana bağlı 5 test) — ekip arkadaşının farklı ortamdaki kurulum denemesinde bulundu; durumları ertelendi (`Bug_Report.xlsx`). D-009 nedeniyle bu karşılaştırma 17:00–18:00 (İstanbul) dışında koşuldu.
- **Kalan risk:** beklenmeyen istisnanın `SKIPPED` ile kapanması gerçek bir programlama hatasını görünmez kılabilir; önlem olarak yığın iziyle günlüğe yazılır (CR-01 §3).
