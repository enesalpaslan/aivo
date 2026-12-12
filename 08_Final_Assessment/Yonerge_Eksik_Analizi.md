# Final Projesi Yönergesi — Eksik Analizi ve Tamamlanma Durumu

İlk analiz 12.12.2026 (`3295ee6`); **güncelleme 12.12.2026, belge tamamlama turu sonrası (etiket `v1.1`)**. Final teslim: 12.12.2026 · Sunum: 17.12.2026.

Durum: ✅ tamamlandı · ☑️ belge hazır, içeriği ekip/başka grup dolduracak · ⏳ yalnızca insan/başka grup yapabilir (yapılmadı)

## 1. Özet

| Durum | Sayı | Maddeler |
|---|---|---|
| ✅ Tamamlandı | tümü belge düzeyinde | Aşağıdaki tablolar |
| ☑️ Şablon/taslak hazır | 4 | UAT_Report (değerlendirici grup), Individual_Contributions ve AI_Usage_Declaration (öğrenci onayı/imzası), Code_Review CR-REV-02 bölümü |
| ⏳ İnsan eylemi gerekir | 5 | Bağımsız UAT, kullanılabilirlik testi, karşı yön kod incelemesi (PR), GitHub Issues'ın açılması (`tools/reports/create_issues.sh`), imzalar |

**Belge eksiği kalmadı:** yönergede adı geçen her teslim dosyası depoda mevcut. Kalan işler, yalnızca insanların veya başka bir grubun yapabileceği faaliyetler ve bunların sonuçlarının ilgili belgelere yazılmasıdır.

## 2. Madde madde

### Aşama 1 — `01_Requirements/`

| Teslim | Durum | Dosya |
|---|---|---|
| Project_Vision.pdf | ✅ | `01_Requirements/Project_Vision.pdf` |
| SRS.pdf | ✅ | `01_Requirements/SRS.pdf` (19 FR / 9 NFR / 18 BR) |
| User_Stories.pdf | ✅ | `01_Requirements/User_Stories.pdf` (16 hikâye) |
| Use_Case_Specs.pdf | ✅ | `01_Requirements/Use_Case_Specs.pdf` |
| Requirements_Review.pdf + ilk/düzeltilmiş sürüm | ✅ | `01_Requirements/Requirements_Review.pdf`, `Review_Evidence/` |

### Test planlama — `02_Test_Planning/`

| Teslim | Durum | Dosya / not |
|---|---|---|
| Software_Test_Plan.pdf | ✅ | `Software_Test_Plan.pdf` (STP 1.1): belge geçmişi (test yaklaşımı ve MT tasarımları ilk koddan önce, `6b9a6c2`), araçlar ve sürümler, veri yönetimi, sürümler, %95 çıkış ölçütü, puanlı risk tablosu |
| Risk_Analysis.xlsx | ✅ | Olasılık × etki = skor, seviye, önlem, öncelikli testler, sorumlu, gerçekleşme |
| Test_Cases.xlsx | ✅ | Test Case Specification (temsilî UT/IT/MT/PT/UX/UAT), yürütme kaydı (v1.0 ve v1.1 ayrı satırlar, MT yeniden denemeleri ayrı satır), 2.233 otomatik testin tam listesi, Pass/Fail/Blocked/Not Run özeti |
| Traceability_Matrix.xlsx | ✅ | Çift yönlü (gereksinim → test, test → gereksinim); öncelik, Story/AC, seviye, v1.0/v1.1 sonucu, Bug ID, Retest, kanıt |
| Test_Data/ | ✅ | `Test_Data/README.md` |
| Test tasarım teknikleri (tablo + türetilen testler) | ✅ | `05_Dynamic_Testing/Unit_Test_Report.pdf` §3, `Test_Cases.xlsx` |

### Geliştirme, inceleme, statik analiz

| Teslim | Durum | Dosya / not |
|---|---|---|
| Kaynak kod + testler, README (kurulum, örnek veri, komutlar, teslim bilgileri, araç sürümleri, belge bağlantıları) | ✅ | `README.md` "Teslim bilgileri" |
| v1.0 ve v1.1 etiketleri | ✅ | `v1.0` → `11aca35`, `v1.1` → teslim commit'i |
| Code_Review_Report.pdf | ✅ / ⏳ | `04_Static_Verification/Code_Review_Report.pdf`: CR-REV-01 (PR #1, Malik inceledi) tamamlandı. **⏳ CR-REV-02:** ekip arkadaşının Malik'in bir PR'ını incelemesi gerekiyor (yönerge "her öğrenci"). |
| Static_Analysis_Report.pdf (≥ 3 ölçüt, önce–sonra) | ✅ | LOC, CC, MI, kod tekrarı, lint, tip, güvenlik, kapsam; v1.0 → v1.1 aynı araç/ayarla; bulgular önceliklendirildi; düzeltilen bulgu örneği (`1068ee4` → `fa657c8`) |
| "Her ekip üyesi kendi hesabıyla" | ⏳ | 223 commit'in 222'si tek hesaptan; `Individual_Contributions.pdf`'te açıkça belirtildi |

### Dinamik testler — `05_Dynamic_Testing/`

| Teslim | Durum | Dosya |
|---|---|---|
| Unit_Test_Report.pdf | ✅ | 1.637 test |
| Integration_Test_Report.pdf | ✅ | 596 test |
| System_Test_Report.pdf (fonksiyonel olmayan dâhil) | ✅ | MT-01…MT-17, PT-01…03, ST-01…07, UX-01 (Not Run) |
| Coverage_Report/ | ✅ | coverage.py ve V8 HTML/XML (v1.0 ve v1.1) |
| CI yapılandırması + başarılı/başarısız çalışma açıklaması | ✅ | `.github/workflows/ci.yml`, `CI_Report.pdf` (doğal başarısızlıklar: ruff E501 ve FFmpeg kurulumu) |
| Özgün test çıktıları | ✅ | `raw/` (JUnit XML, gereksinim etiketleri, retest kanıtı), `reports/` (Locust CSV) |

### Geçerleme ve hata yönetimi

| Teslim | Durum | Dosya / not |
|---|---|---|
| UAT_Report.pdf | ☑️ ⏳ | `06_Validation/UAT_Report.pdf`: 7 senaryo, 22 kabul kriteri (Given–When–Then) hazır; **değerlendirici grup** doldurur. Kılavuz: `UAT_Guide.pdf`. |
| Bug_Report.xlsx (Issue bağlantılı) | ✅ / ⏳ | `07_Defect_Management/Bug_Report.xlsx`: severity, priority, ortam, sürümler, kök neden, düzeltme commit'i, retest, durum akışı. **⏳ GitHub Issues** henüz açılmadı: `tools/reports/create_issues.sh` (gerekir: `gh auth login`); sonra Issue bağlantıları tabloya eklenir. |
| Change_Request.pdf | ✅ | CR-01 (D-005, D-006 + kalite araçları), gerekçe, etki, risk, onay |
| Regression_Test_Report.pdf | ✅ | Retest (3 test v1.0'da Fail, v1.1'de Pass) ve regresyon (1.991 test, değişen 0) ayrı |
| Kullanılabilirlik testi | ⏳ | `Usability_Test.pdf` + `Kurulum_ve_Test_Rehberi.md` hazır; gerçek katılımcılarla yapılmalı (D-008 geçici çözümüyle) |

### Sonuç değerlendirmesi — `08_Final_Assessment/`

| Teslim | Durum | Dosya |
|---|---|---|
| Quality_Metrics_Report.pdf | ✅ | v1.0 ve v1.1; ham Pass/Fail/Blocked/Not Run; tüm yönerge metrikleri |
| VV_Summary_Report.pdf | ✅ | Doğrulama vs geçerleme, kanıt–iddia eşlemesi, hedef–gerçekleşen, açık hatalar, kalan riskler, koşullu kabul, dersler |
| Individual_Contributions.pdf | ☑️ | Taslak; öğrenciler kendi bölümlerini doldurup imzalar |
| AI_Usage_Declaration.pdf | ☑️ | Taslak; öğrenciler kontrol edip imzalar |

## 3. Teslimden önce yapılacaklar (insan eylemi)

1. **GitHub Issues:** `brew install gh && gh auth login`, ardından `tools/reports/create_issues.sh`; açılan Issue bağlantılarını `Bug_Report.xlsx`'teki "GitHub Issue" sütununa yaz.
2. **Bireysel katkı ve AI beyanı:** taslakları kontrol edin, Aşama 1 katkılarını ekleyin, imzalayın.
3. **Karşı yön kod incelemesi (CR-REV-02):** küçük bir değişiklik için PR açılıp ekip arkadaşı GitHub'da incelesin; `Code_Review_Report.md` §3'e işlensin.
4. **Kullanılabilirlik testi ve bağımsız UAT:** sonuçlar `Usability_Test.md` ve `UAT_Report.md`'ye; ardından metrik ve V&V raporu güncellenir.
5. **Teslim bildirimi:** depo URL'si, `v1.1` etiketi ve `git rev-parse v1.1` çıktısı (commit SHA).
