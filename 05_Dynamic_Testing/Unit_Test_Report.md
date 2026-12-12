# AIVO — Unit Test Report (Birim Test Raporu)

| Alan | Değer |
|---|---|
| Ürün / sürüm | AIVO v1.0 sürüm adayı · commit `3295ee6` (main) |
| Koşu tarihi | 12.12.2026 |
| Ortam | macOS (Darwin 25.5), Python 3.12.16 (uv), Node 24; SQLite (bellek içi) |
| Araçlar | pytest 9.2 + pytest-cov (coverage.py 7.18); Vitest 5.1.2 + @vitest/coverage-v8 |
| Ham çıktılar | `05_Dynamic_Testing/raw/backend_junit_3295ee6.xml`, `05_Dynamic_Testing/raw/frontend_junit_3295ee6.xml` |
| Kapsam raporu | `05_Dynamic_Testing/Coverage_Report/backend_html/index.html`, `05_Dynamic_Testing/Coverage_Report/frontend_html/index.html` |
| Yeniden üretme | `tools/check.sh` (tümü) · `cd 03_Application/backend && uv run pytest tests/unit` · `cd 03_Application/frontend && npm run test:coverage` |

## 1. Özet

| Gösterge | Hedef (yönerge §5) | Gerçekleşen |
|---|---|---|
| Otomatik birim testi | ≥ 15 | **1.637** (backend 1.402 + arayüz 235) |
| Pass / Fail / Blocked / Not Run | — | **1.637 / 0 / 0 / 0** |
| Statement coverage (backend, coverage.py) | ≥ %80 | **%100,0** (4.382 / 4.382 deyim) |
| Branch coverage (backend, coverage.py) | ≥ %70 | **%100,0** (682 / 682 dal) |
| Statement coverage (arayüz, V8) | ≥ %80 | **%96,8** (1.298 / 1.341) |
| Branch coverage (arayüz, V8) | ≥ %70 | **%92,9** (1.050 / 1.130) |

Kapsam değerleri **tüm otomatik testlerin** (birim + entegrasyon) birlikte koşusundan ölçülmüştür; coverage.py `branch = true` ile gerçek deyim ve dal kapsamı verir (yalnızca satır kapsamı değildir). Dışlanan dosyalar ve gerekçeleri: `04_Static_Verification/Static_Analysis_Report.md` §(a).

## 2. Kapsam: neyi test eder?

| Katman | Klasör | Dosya | Test | İçerik |
|---|---|---|---|---|
| İş kuralları (saf fonksiyonlar) | `backend/tests/unit/test_rules_*.py` | 13 | — | BR-01…BR-18 sınırları, karar tabloları, slot hesabı, konu tekrarı |
| Durum makineleri | `test_project_states.py`, `test_post_states.py` (+ `test_rules_series_states.py`, üstte sayıldı) | 2 | — | SRS Şekil 2–4 (proje, yayın, seri) |
| Servisler ve altyapı (bellek içi SQLite) | diğer `backend/tests/unit/test_*.py` | 47 | — | Planlama, render, yayınlama, seri üretimi, onay, kota, bildirim, yönetici |
| **Backend toplam** | `backend/tests/unit/` | **62** | **1.402** | süre 24,1 sn |
| Arayüz bileşenleri | `frontend/src/**/*.test.tsx` | 20 | **235** | Form doğrulama, hata mesajları, ekran akışları (API taklit edilir) | 

## 3. Test tasarım teknikleri — örnek tasarımlar ve türetilen testler

Her teknik için bir iş kuralı üzerinde tasarım ve türetilen testler (tümü otomatik, hepsi Pass).

### 3.1. Boundary Value Analysis — BR-11 parola uzunluğu (8–64)

| Test ID | Değer | Tür | Beklenen | Gerçek | Test |
|---|---|---|---|---|---|
| UT-BVA-01 | 7 karakter `Abcdef1` | Negatif (alt − 1) | Geçersiz | Geçersiz | `test_rules_account.py::test_password_rule_br_11` |
| UT-BVA-02 | 8 karakter `Abcdefg1` | Pozitif (alt sınır) | Geçerli | Geçerli | 〃 |
| UT-BVA-03 | 64 karakter | Pozitif (üst sınır) | Geçerli | Geçerli | 〃 |
| UT-BVA-04 | 65 karakter | Negatif (üst + 1) | Geçersiz | Geçersiz | 〃 |

Aynı teknik: BR-05 yayın penceresi (14 dk ✗ / 15 dk ✓ / 30 gün ✓ / 30 gün + 1 dk ✗ — `test_post_scheduling.py::test_r5_window`), BR-06 aynı hesapta 60 dk (59 ✗ / 60 ✓, iki yönde — `test_r6_conflict_boundaries`), BR-15 30 gün tekrar penceresi (29 g, 30 g − 1 sn, 30 g ✓ tekrar; 30 g + 1 sn ✗ — `test_rules_topics.py::test_published_within_30_days`), FR-01 e-posta 254/255 karakter.

### 3.2. Equivalence Partitioning — FR-01 e-posta biçimi, BR-11 parola sınıfları

| Test ID | Sınıf | Temsilci | Tür | Beklenen |
|---|---|---|---|---|
| UT-EP-01 | Geçerli e-posta | `elif@kahveci.test`, `a.b+c@alt.alan.com` | Pozitif | Geçerli |
| UT-EP-02 | `@` yok | `elifkahveci.test` | Negatif | Geçersiz |
| UT-EP-03 | Alan adı yok / noktasız | `elif@kahveci`, `elif@.test` | Negatif | Geçersiz |
| UT-EP-04 | Yerel kısım yok / boşluk / çift `@` | `@kahveci.test`, `elif @…`, `elif@@…` | Negatif | Geçersiz |
| UT-EP-05 | Parola: büyük harf yok / küçük harf yok / rakam yok | `abcdefg1`, `ABCDEFG1`, `Abcdefgh` | Negatif | Geçersiz |
| UT-EP-06 | Parola: Türkçe harfler | `Şifreğüş1` | Pozitif | Geçerli |

Testler: `test_rules_account.py::test_email_format_fr_01a`, `test_password_rule_br_11` (hepsi Pass).

### 3.3. Decision Table Testing — SRS 5.3 elle yayın planlama (R1–R8)

| Kural | Koşul (ilk bozuk olan döner) | Beklenen kod | Test |
|---|---|---|---|
| R1 | Proje RENDERED değil | `VIDEO_NOT_RENDERED` | `test_r1_video_not_rendered` (her durum için) |
| R2 | Hesap süresi dolmuş | `ACCOUNT_NOT_AVAILABLE` | `test_r2_account_expiry_boundary` |
| R3 | Platform projede hedeflenmemiş | `PLATFORM_NOT_TARGETED` | `test_r3_platform_not_targeted` |
| R4 | Video süresi platform profiline uygun değil | `DURATION_OUT_OF_RANGE` | `test_r4_duration` |
| R5 | Zaman 15 dk – 30 gün dışında | `SCHEDULE_OUT_OF_WINDOW` | `test_r5_window` |
| R6 | Aynı hesapta ±60 dk çakışma | `SCHEDULE_CONFLICT` | `test_r6_conflict_boundaries`, `test_r6_statuses_in_comparison` |
| R7 | Açıklama geçersiz / yasaklı kelime | `CAPTION_INVALID` | `test_r7_caption_invalid`, `test_r7_banned_word_is_caption_invalid` |
| R8 | Hepsi geçerli | Yayın SCHEDULED | `test_r8_accepted_as_scheduled` |
| Sıra | Birden çok koşul bozuk | İlk koşulun kodu | `test_r5_before_r6_and_r4_before_r5`, `test_r6_before_r7` |

Dosya: `backend/tests/unit/test_post_scheduling.py`. SRS 5.5 seri karar tablosu (S1–S5): `test_rules_series_runs.py`, `test_series_runs.py`.

### 3.4. State Transition Testing — SRS Şekil 3 yayın durumları

- **Geçerli geçişler:** tablo, diyagramdaki her (durum, olay) çifti için hedef durumu doğrular (`test_post_states.py::test_allowed_transitions`); tablonun diyagramla birebir aynı olduğu ayrıca denetlenir (`test_table_matches_diagram_exactly`).
- **Geçersiz geçişler:** diyagramda olmayan **her** (durum, olay) çifti reddedilir (`test_every_other_pair_is_rejected`).
- **Son durumlar:** PUBLISHED, FAILED, CANCELLED, REJECTED, EXPIRED'dan çıkış yok (`test_terminal_states_have_no_exit`); PUBLISHING iptal edilemez.

Aynı teknik: proje (Şekil 2, `test_project_states.py`), seri (Şekil 4, `test_rules_series_states.py`), konu yaşam döngüsü (SRS 5.6, `test_topic_lifecycle.py`).

### 3.5. Error Guessing (gerekçeli)

| Senaryo | Gerekçe | Test |
|---|---|---|
| Türkçe büyük/küçük harf (`İ`/`ı`) ile konu tekrarı | Türkçe `lower()` tuzağı | `test_rules_topics.py::test_key_is_trimmed_and_case_insensitive` |
| Yasaklı kelimenin kelime başında, ek almış hâli (`ucuza`) | Kelime sınırı hataları | `test_rules_banned_words.py` |
| Bozuk base64 dolgulu şifreli belirteç | Şifre çözme istisnası | `test_security.py` |
| Ay dönümünde kota (İstanbul ↔ UTC farkı) | Saat dilimi hatası | `test_quota.py` |
| Seri üretiminde beklenmeyen istisna | Takılı kalan iş (D-006) | `test_series_production.py::test_unexpected_error_in_step{1,2}_skips_run` |

## 4. Bulunan hatalar ve açık konular

- Birim testleri yazılırken bulunan hatalar aynı görevde düzeltildi (önce testi kırmızı yapan durum, sonra düzeltme — TDD).
- Birim testlerinin yakaladığı ve kayda geçen hatalar: D-006 (regresyon testleriyle).
- **D-009 (açık, Düşük):** 5 API testi İstanbul saatiyle 17:00–18:00 arasında koşulursa başarısız oluyor (testin zamana bağımlılığı; uygulama hatası değil). Ayrıntı: `Integration_Test_Report.md` §4.

## 5. Sınırlılıklar

- Yüksek kapsam hatasızlık garantisi değildir: D-001…D-008'in tümü %100 kapsama rağmen tarayıcı testlerinde, kurulumda veya ölçüm günlüklerinde bulundu.
- Arayüz birim testleri API'yi taklit eder; gerçek sunucu davranışı entegrasyon ve sistem testlerinde doğrulanır.
