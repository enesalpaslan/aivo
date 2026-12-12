# AIVO — Quality Metrics Report (v1.0 ve v1.1)

| Alan | Değer |
|---|---|
| Sürümler | v1.0 = `11aca35` · v1.1 = `3295ee6` (kod) |
| Tarih | 12.12.2026 |
| Ölçüm araçları | pytest 9.2.0 + coverage.py 7.18.0 (statement + branch, `branch = true`); Vitest 5.1.2 + @vitest/coverage-v8 5.1.2; radon 6.0.1 (LOC); `tools/traceability/traceability.py` (gereksinim kapsamı); `tools/reports/build_deliverables.py` (tablolar) |
| Ham veri | `05_Dynamic_Testing/raw/`, `02_Test_Planning/Test_Cases.xlsx`, `02_Test_Planning/Traceability_Matrix.xlsx`, `07_Defect_Management/Bug_Report.xlsx` |

## 1. Ham sayılar

### 1.1. Otomatik testler

| Seviye | v1.0 Pass / Fail / Blocked / Not Run | v1.1 Pass / Fail / Blocked / Not Run |
|---|---|---|
| Unit (backend) | 1.395 / 0 / 0 / 0 | 1.402 / 0 / 0 / 0 |
| Unit (arayüz) | 235 / 0 / 0 / 0 ¹ | 235 / 0 / 0 / 0 |
| Integration (API, süreç, güvenlik) | 596 / 0 / 0 / 0 | 596 / 0 / 0 / 0 |
| **Toplam** | **2.226 / 0 / 0 / 0** | **2.233 / 0 / 0 / 0** |

¹ Arayüz kaynak kodu v1.0 → v1.1 arasında değişmedi (yalnızca kapsam ayarı eklendi); sonuç v1.1 koşusundan.

### 1.2. Sistem ve kabul testleri (yürütme kayıtları)

| Kategori | Yürütme | Pass | Fail | Blocked | Not Run |
|---|---|---|---|---|---|
| Fonksiyonel sistem testleri MT-01…MT-15 (yeniden denemeler ayrı satır) | 18 | 15 | 3 (MT-02, MT-06, MT-07 1. deneme) | 0 | — |
| MT-16, MT-17 | — | — | — | — | 2 |
| Performans PT-01…PT-03 | 3 | 3 | 0 | 0 | 0 |
| Kullanılabilirlik UX-01 | — | — | — | — | 1 |
| UAT-01…UAT-07 (bağımsız grup) | — | — | — | — | 7 |

## 2. Metrikler

| Metrik | Hesaplama | v1.0 | v1.1 | Hedef |
|---|---|---|---|---|
| Test Pass Rate — otomatik (%) | Pass / (Pass + Fail) × 100 | 2.226 / 2.226 = **%100** | 2.233 / 2.233 = **%100** | ≥ %95 |
| Test Pass Rate — sistem testi yürütmeleri (%) | Pass (15 MT + 3 PT = 18) / (18 + 3 Fail) | **%85,7** (ilk denemeler dâhil) | — ² | — |
| Test Pass Rate — sistem testlerinin son sonucu (%) | 18 test, son yürütmede 18 Pass / 0 Fail | **%100** | — ² | ≥ %95 |
| Requirements Coverage (%) | En az bir tamamlanmış testle değerlendirilen / toplam (46: 19 FR + 9 NFR + 18 BR) | 45 / 46 = **%97,8** | 45 / 46 = **%97,8** | %100 |
| Requirements Coverage — FR + NFR (%) | 27 / 28 | **%96,4** | **%96,4** | %100 |
| Defect Density | Benzersiz doğrulanmış hata / KLOC | 6 / 12,19 = **0,49** | 9 / 12,20 = **0,74** | — |
| Defect Closure Rate (%) | Kapatılmış / raporlanan × 100 | 4 / 6 = **%66,7** | 6 / 9 = **%66,7** | — |
| Statement Coverage — backend (%) | Yürütülen deyim / toplam deyim | 4.375 / 4.375 = **%100** | 4.382 / 4.382 = **%100** | ≥ %80 |
| Branch Coverage — backend (%) | Yürütülen dal / toplam dal | 682 / 682 = **%100** | 682 / 682 = **%100** | ≥ %70 |
| Statement Coverage — arayüz (%) | V8 deyim | — ¹ | 1.298 / 1.341 = **%96,8** | ≥ %80 |
| Branch Coverage — arayüz (%) | V8 dal | — ¹ | 1.050 / 1.130 = **%92,9** | ≥ %70 |

² Sistem testleri v1.1'de yeniden koşulmadı; v1.0 sonrası değişiklik seri hattının hata yoluyla sınırlı olduğundan regresyon otomatik testlerle yapıldı (`Regression_Test_Report.md`). MT-16 v1.1 etiketi üzerinde yürütülecektir.

**KLOC:** backend `app/` SLOC (radon) v1.0 6.483 / v1.1 6.491 + arayüz `src/` (test hariç) 5.706 satır → 12,19 / 12,20 KLOC. Testler, göçler ve araç betikleri dâhil değildir.

**Hata sayımı:** v1.0 = v1.0'a kadar ve v1.0 üzerinde bulunanlar (D-001…D-006; D-005 ve D-006 v1.0 üzerinde ölçümde bulundu, v1.1'de kapandı). v1.1 = tümü (D-007…D-009 v1.1 adayında bulundu, ertelendi).

## 3. Yorum

- **Gereksinim kapsamı ile başarı oranı ayrıdır:** otomatik testlerin %100'ü geçer, ama gereksinimlerin %97,8'i test edilmiştir — NFR-07 (kullanılabilirlik) gerçek katılımcı gerektirdiği için Not Run.
- **Kapsam hatasızlık değildir:** backend %100 statement/branch kapsamına rağmen 9 hata bulundu; 4'ü tarayıcı testlerinde, 2'si performans ölçümü günlüğünde, 3'ü başka işletim sisteminde kurulum denemesinde. Kod satırlarının çalışması, doğru davranışın her ortamda ve her saatte (D-009) doğrulandığı anlamına gelmez.
- **Kapanış oranı:** 3 açık hata (D-007, D-008, D-009) bilerek ertelendi: hiçbiri Kritik/Yüksek değil; D-008'in geçici çözümü belgelendi.
- **Kapsam türü:** backend değerleri coverage.py'nin gerçek deyim ve dal ölçümleridir (yalnızca satır değil); arayüz değerleri V8'in deyim/dal ölçümüdür.
