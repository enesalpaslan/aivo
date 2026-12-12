# AIVO — Bireysel Katkılar (Individual Contributions)

> **TASLAK — her öğrenci kendi bölümünü kontrol edip düzeltmeli ve imzalamalıdır.** Aşağıdaki depo verileri (commit, PR) GitHub geçmişinden otomatik alınmıştır; aşama 1 (işveren) çalışmaları ve depo dışı katkılar öğrencilerce doldurulmalıdır. Yönerge: commit sayısı tek başına katkı ölçütü değildir.

## Depo verisi (12.12.2026)

| Hesap | Commit | PR | Issue | İlk / son commit |
|---|---|---|---|---|
| Malik Enes Alpaslan (`enesalpaslan`) | 223 | — (doğrudan `main`) | — | 10.12.2026 18:05 / 12.12.2026 |
| tigergetir | 1 | [#1](https://github.com/enesalpaslan/aivo/pull/1) | — | 12.12.2026 18:42 |

Not: Geliştirme süreci, iki kişilik ekipte görevlerin `GELISTIRME.md`'de sahiplenilerek yürütülmesi ve Claude Code ile yapılmasıyla, commit'lerin büyük çoğunluğu tek hesaptan gönderilmiştir. Yönergenin "her ekip üyesi kendi hesabıyla çalışmalıdır" maddesi açısından bu durum açıkça belirtilir; ekip arkadaşının katkıları aşağıda ayrıca listelenmelidir.

## 1. Malik Enes Alpaslan

| Alan | Katkı | Kanıt |
|---|---|---|
| Aşama 1 — İşveren | (öğrenci doldurur: Vision, SRS, User Stories, Use Case, Requirements Review'daki payı) | `01_Requirements/`, `Requirements_Review.pdf` (sorumlu sütunu) |
| Test planlama | STP, test kuralları, izlenebilirlik | `02_Test_Planning/` |
| Uygulama | Backend (FastAPI), arayüz (React), iş kuyruğu, mock/sandbox adaptörler — Claude Code ile | `03_Application/`, commit geçmişi |
| Testler | Birim/entegrasyon/güvenlik testleri, MT-01…MT-15 yürütme ve kanıt, performans ölçümleri | `05_Dynamic_Testing/`, `06_Validation/` |
| Kod inceleme | PR #1'i inceleyip birleştirdi | `04_Static_Verification/Code_Review_Report.md` CR-REV-01 |
| Hata yönetimi | D-001…D-006 düzeltmeleri, CR-01 | `07_Defect_Management/` |
| Raporlar | Test raporları, metrikler, V&V özeti | `05_…`, `08_…` |

## 2. tigergetir (ekip arkadaşı)

| Alan | Katkı | Kanıt |
|---|---|---|
| Aşama 1 — İşveren | (öğrenci doldurur) | `01_Requirements/Requirements_Review.pdf` (sorumlu sütunu) |
| Kurulum ve doğrulama | Projeyi Windows/WSL, bulut ve VMware Ubuntu'da kurup otomatik kontrolleri koşturdu; G1–G3 deneme turu | PR #1, `06_Validation/evidence/Kurulum_ve_Otomatik_Testler_2026-12-12.md` |
| Hata bulma | D-007, D-008, D-009'u buldu ve kaydetti | `07_Defect_Management/Defect_Log.md` |
| Kod inceleme | (yapılacak: Malik'in bir PR'ını inceleme — CR-REV-02) | `Code_Review_Report.md` §3 |
| Kullanılabilirlik testi | (yapılacak: ≥ 3 katılımcıyla moderatörlük) | `06_Validation/Usability_Test.md` |
| Diğer | (öğrenci doldurur) | |

## İmzalar

| Öğrenci | İmza | Tarih |
|---|---|---|
| Malik Enes Alpaslan | | |
| (ekip arkadaşı) | | |
