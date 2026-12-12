# Final Projesi Yönergesi — Eksik Analizi

12.12.2026 tarihinde `main` (`3295ee6`) yönergenin her maddesiyle karşılaştırıldı. **Final teslim: 12.12.2026 · Sunum: 17.12.2026.**

Durum: ✅ var · 🟡 içerik var, biçim/ayrıntı eksik · ❌ yok · 👥 yalnızca ekip üyeleri / başka grup yapabilir

## 1. Özet: en kritik eksikler

| # | Eksik | Yönerge | Puan etkisi | Kim yapabilir |
|---|---|---|---|---|
| 1 | **Code Review**: her öğrenci diğerinin kodunu en az bir **Pull Request** üzerinden incelemeli; bağlantı, bulgu, yanıt, kapanış kanıtı | §4.3 | 10 puanlık kriterin parçası | 👥 iki öğrenci (Claude rapor taslağı hazırlar) |
| 2 | **Bağımsız UAT**: başka grubun yürüttüğü UAT ve `UAT_Report.pdf` | §6.1 | 5 | 👥 eşleştirilen grup (kılavuz hazır) |
| 3 | **v1.0 / v1.1 etiketleri**, değişiklik talebi (CR), regresyon raporu | §4.2, §6.3 | 5 + 5 | Claude (etiket ve GitHub Release kullanıcı onayıyla) |
| 4 | **Hatalar GitHub Issues'ta** takip edilmeli; `Bug_Report.xlsx` Issue bağlantılı, severity + priority, New → … → Closed akışı | §6.2 | 5 | Claude (Issue açmak kullanıcı onayıyla) |
| 5 | **Excel teslimleri**: `Risk_Analysis.xlsx`, `Test_Cases.xlsx`, `Traceability_Matrix.xlsx`, `Bug_Report.xlsx` | §3, §4, §6, §8 | 7 + 10 + 5 + 5 | Claude |
| 6 | **PDF teslimleri**: tüm raporların PDF hâli | §8 | tümü | Claude |
| 7 | **Kullanılabilirlik testi** (≥ 3 gerçek katılımcı) | §5.2 | 7'nin parçası | 👥 (rehber hazır; önce D-008 düzeltilmeli) |
| 8 | **Bireysel katkı** ve **yapay zekâ kullanım beyanı** | §8.1 | 5 | 👥 içerik ekipten; Claude taslak |

## 2. Madde madde karşılaştırma

### Aşama 1 — İşveren (`01_Requirements/`) ✅

| Teslim | Durum | Not |
|---|---|---|
| Project_Vision.pdf | ✅ | |
| SRS.pdf (ID, öncelik, doğrulama yöntemi) | ✅ | 19 FR / 9 NFR / 18 BR (asgari 8 / 4 / 3) |
| User_Stories.pdf (Given–When–Then, pozitif/negatif) | ✅ | 16 hikâye (asgari 6) |
| Use_Case_Specs.pdf | ✅ | |
| Requirements_Review.pdf (ilk ve düzeltilmiş sürüm) | ✅ | `Review_Evidence/` içinde v0.1, v1.0, v1.1 taslak |
| Kapsam: 2 rol / 3 modül | ✅ | İşletme + Yönetici; hesap, proje/render, yayın, seri, yönetim |

### Aşama 2 — Test planı ve tasarım (`02_Test_Planning/`)

| Teslim | Durum | Eksik |
|---|---|---|
| Software_Test_Plan.pdf | 🟡 | `Test_Plan.md` var. Eksik: **risk tablosunda olasılık (1–5) × etki (1–5) = skor ve sorumlu**; "araçlar ve sürümler", "veri yönetimi" başlıkları; çıkış ölçütüne "yürütülen testlerin ≥ %95'i başarılı" eklenmeli. Yönerge STP'nin **kod geliştirmeden önce** kaydedilmesini ister: test kuralları (`TESTING.md`) baştan beri vardı, ama `Test_Plan.md` 11.12.2026'da (T17.1) yazıldı — dürüstçe belirtilmeli. |
| Risk_Analysis.xlsx | ❌ | Olasılık, etki, skor, önlem, sorumlu |
| Test_Cases.xlsx | ❌ | Her test için ID, gereksinim, amaç, seviye, teknik, pozitif/negatif, ön koşul, veri, adımlar, beklenen; yürütme: gerçek sonuç, Pass/Fail/Blocked/Not Run, tarih, commit, kanıt, Bug ID; aynı testin farklı sürümleri ayrı satırda. 2.233 otomatik testin tamamı değil, temsilî TC seti + MT'ler + otomatik testlere bağlantı önerilir. |
| Test tasarım teknikleri (EP, BVA, karar tablosu, durum geçişi) — tasarım tablosu + türetilen testler | 🟡 | Testler var; tasarım tabloları `Unit_Test_Report.md` §3'e eklendi. Test_Cases.xlsx'e de girmeli. |
| Traceability_Matrix.xlsx (çift yönlü, AC bağlantılı, Bug ID, Retest, öncelik, seviye, sürüm, kanıt) | 🟡 | `Traceability.md` var (gereksinim → test → sonuç). Eksik: **User Story / AC sütunu, Bug ID, Retest, test seviyesi, sürüm** ve Excel biçimi. |
| Test_Data/ | ❌ | Demo ve referans veri betikleri var (`tools/seed_demo.py`, `tools/seed_reference.py`); klasör ve açıklama eklenmeli. |

### Geliştirme, inceleme, statik analiz

| Teslim | Durum | Eksik |
|---|---|---|
| Kaynak kod + testler GitHub'da; README (kurulum, örnek veri, komutlar) | ✅ | README'ye **teslim bilgileri**, araç sürümleri ve doküman bağlantıları eklenmeli (§8). |
| v1.0 ve v1.1 etiketleri | ❌ | Hiç etiket yok. |
| "Her ekip üyesi kendi hesabıyla çalışmalı" | 🟡 | 223 commit'in 222'si bir hesaptan (birleştirme commit'i dâhil); ekip arkadaşının 1 commit'i (PR #1). Sunumda ve bireysel katkıda açıklanmalı. |
| Code_Review_Report.pdf (PR üzerinden, iki yönlü) | ❌ | 👥 Her öğrencinin diğerinin bir PR'ını incelemesi gerekir. Şu an tek PR var (#1, arkadaşın) ve inceleme yorumu yok. |
| Static_Analysis_Report.pdf (≥ 3 ölçüt, **önce–sonra** aynı araçla) | 🟡 | `Static_Analysis_Report.md` var (kapsam, CC, ruff/mypy/bandit). Eksik: **LOC**, **kod tekrarı** ölçümü ve **önce–sonra karşılaştırması** (git geçmişindeki eski bir commit'te aynı araçlarla ölçülebilir). |

### Dinamik testler (`05_Dynamic_Testing/`)

| Teslim | Durum | Not |
|---|---|---|
| Unit_Test_Report.pdf | ✅ (md) | 12.12.2026'da yazıldı; PDF'e dönüştürülecek |
| Integration_Test_Report.pdf | ✅ (md) | 〃 |
| System_Test_Report.pdf (fonksiyonel olmayan dâhil) | ✅ (md) | 〃; kullanılabilirlik Not Run |
| Coverage_Report/ | ✅ | HTML (backend + arayüz) ve XML eklendi |
| CI yapılandırması + bir başarılı **ve bir başarısız** çalışmanın açıklaması | 🟡 | `.github/workflows/ci.yml` var; 30 başarılı ve 5 doğal başarısız çalışma mevcut (ör. https://github.com/enesalpaslan/aivo/actions/runs/48767759970). Bir başarısız çalışmanın nedenini açıklayan kısa bölüm yazılmalı. |
| Asgari sayılar | ✅ | Unit 1.637 (≥ 15), Integration 596 (≥ 6), System 15 (≥ 8), kapsam %100/%100 (≥ %80/%70), gereksinim kapsamı 45/46 (NFR-07 bekliyor) |
| Regresyon: ≥ 5 test yeniden yürütüldü, retest ile regresyon ayrı | 🟡 | MT retest'leri var; v1.1 değişikliği sonrası **Regression_Test_Report** yok. |

### Geçerleme ve hata yönetimi (`06_Validation/`, `07_Defect_Management/`)

| Teslim | Durum | Eksik |
|---|---|---|
| UAT_Report.pdf (değerlendirici grup, sürüm, AC, G-W-T, sonuç, karar, onay) | ❌ | 👥 Başka grup yürütür. `UAT_Guide.md` hazır; rapor şablonu hazırlanabilir. |
| Bug_Report.xlsx (GitHub Issue bağlantılı) | ❌ | `Defect_Log.md` var (D-001…D-009). Eksik: **GitHub Issues**, **priority (P1–P4)**, sorumlu, ortam, tespit/düzeltme sürümü, kök neden, durum akışı (New → … → Closed). |
| Change_Request.pdf | ❌ | Faz 18'de planlı (kullanıcının kendi LLM anahtarı); henüz yazılmadı. Daha küçük ve gerçek bir CR seçilebilir (ör. D-007…D-009 düzeltmeleri + CR). |
| Regression_Test_Report.pdf | ❌ | v1.1 sonrası |
| Açık hatalar | 🟡 | D-007, D-008, D-009 açık; düzeltilmeli (D-008 kullanılabilirlik testini engeller). |

### Sonuç değerlendirmesi (`08_Final_Assessment/`)

| Teslim | Durum | Eksik |
|---|---|---|
| Quality_Metrics_Report.pdf (v1.0 ve v1.1; Pass rate, Requirements coverage, Defect density / KLOC, Defect closure rate, statement/branch; Pass/Fail/Blocked/Not Run ham sayılar) | ❌ | Ölçümler var, rapor yok; LOC ölçülmeli |
| VV_Summary_Report.pdf (doğrulama vs geçerleme, hangi kanıt hangi iddiayı destekler, açık hatalar, kalan riskler, kabul kararı, dersler, kapsamın hatasızlık garantisi olmadığı) | ❌ | `Test_Report_v1.0.md` iyi bir başlangıç |
| Individual_Contributions.pdf | ❌ | 👥 |
| AI_Usage_Declaration.pdf | ❌ | 👥 + Claude taslak. Proje yoğun biçimde Claude Code ile geliştirildi; araç, amaç, doğrulama yöntemi (testler, MT'ler, ekip incelemesi) ve düzeltmeler (D-001…D-009, kendi yanlışlarımın düzeltilmesi) açıkça yazılmalı. |

## 3. Önerilen sıra (bugün teslim)

1. **Açık hataları düzelt** (D-007, D-008, D-009) — kısa, D-008 kullanılabilirlik testini açar. *(Claude)*
2. **v1.0.0 etiketi + GitHub Release** *(kullanıcı onayıyla)*; MT-16 temiz kurulum testi. *(Claude)*
3. **GitHub Issues**: D-001…D-009 için Issue aç, durumlarını işle *(kullanıcı onayıyla)*; `Bug_Report.xlsx`. *(Claude)*
4. **Excel'ler**: Risk_Analysis, Test_Cases, Traceability_Matrix (AC, Bug, Retest sütunlarıyla). *(Claude)*
5. **STP güncellemesi** (risk skoru, araç sürümleri, veri yönetimi, %95 çıkış ölçütü). *(Claude)*
6. **Statik analiz önce–sonra** + LOC + tekrar. *(Claude)*
7. **Change Request + v1.1 + Regression_Test_Report** — küçük ve gerçek bir değişiklik (ör. D-007/D-008/D-009 düzeltmeleri bir CR altında) en hızlısı; büyük Faz 18 (gerçek LLM) teslime yetişmeyebilir. *(Claude; etiket kullanıcı onayıyla)*
8. **Quality_Metrics + VV_Summary** (v1.0 ve v1.1). *(Claude)*
9. **Code Review**: iki öğrenci birbirinin PR'ını GitHub'da inceler; Claude raporu derler. *(👥)*
10. **Individual_Contributions, AI_Usage_Declaration**: Claude taslak, ekip doldurur ve onaylar. *(👥)*
11. **Kullanılabilirlik testi** ve **UAT** (başka grup). *(👥)*
12. **PDF'ler**: tüm Markdown raporlar PDF'e çevrilir; README'ye teslim bilgileri. *(Claude)*
