# AIVO — V&V Summary Report (Doğrulama ve Geçerleme Özet Raporu)

| Alan | Değer |
|---|---|
| Ürün | AIVO — KOBİ'ler için marka profiline göre yapay zekâ destekli kısa video üretimi ve zamanlanmış yayın |
| Sürümler | v1.0 (`11aca35`), v1.1 (`3295ee6` kod; teslim etiketi `v1.1`) |
| Tarih | 12.12.2026 |
| Dayanak | SRS v1.1 (ISO/IEC/IEEE 29148'e uyarlanmış), STP (29119-3), test teknikleri (29119-4), kalite modeli (ISO/IEC 25010), V&V (IEEE 1012) — tam uyumluluk değil, yönergedeki uyarlanmış içerik |

## 1. Doğrulama (Verification) — "ürünü doğru mu yaptık?"

| Faaliyet | Kanıt | Desteklediği iddia | Sonuç |
|---|---|---|---|
| Gereksinim incelemesi | `01_Requirements/Requirements_Review.pdf`, `Review_Evidence/` (v0.1 → v1.0 → v1.1) | SRS ölçülebilir, tutarlı, test edilebilir | Bulgular düzeltildi (ör. RR-01 NFR-02 ölçütü, RR-02 NFR-07 süre ölçütü) |
| Kod incelemesi | `04_Static_Verification/Code_Review_Report.md` | Değişiklikler doğru, güvenli, okunur | PR #1 incelendi ve birleştirildi; karşı yön inceleme yapılacak |
| Statik analiz | `04_Static_Verification/Static_Analysis_Report.md` | Bakım yapılabilirlik (NFR-09), güvenlik | ruff/mypy 0, bandit yüksek/orta 0, CC ≤ 10, MI ort. 73,7, 1 kabul edilen tekrar |
| Birim testleri | `05_Dynamic_Testing/Unit_Test_Report.md` | İş kuralları ve sınırlar SRS'e birebir uygun | 1.637 Pass; BVA, EP, karar tablosu, durum geçişi, error guessing |
| Entegrasyon testleri | `05_Dynamic_Testing/Integration_Test_Report.md` | Modüller, veritabanı, iş kuyruğu birlikte doğru; hatalar tanımlı biçimde yayılır | 596 Pass |
| Fonksiyonel olmayan teknik testler | `System_Test_Report.md` §3, `05_Dynamic_Testing/reports/` | NFR-01…NFR-06, NFR-08 ölçütleri | Hepsi Pass |
| İzlenebilirlik | `02_Test_Planning/Traceability_Matrix.xlsx` | Her gereksinim en az bir teste bağlı | 45/46; NFR-07 Not Run |
| CI | `05_Dynamic_Testing/CI_Report.md` | Kontroller her değişiklikte otomatik | 30 başarılı / 6 başarısız (2 kod, 4 altyapı) açıklandı |

## 2. Geçerleme (Validation) — "doğru ürünü mü yaptık?"

| Faaliyet | Kanıt | Desteklediği iddia | Sonuç |
|---|---|---|---|
| Kabul kriterleri (Given–When–Then) | `01_Requirements/User_Stories.pdf`, RTM "Story / AC" sütunu | Kullanıcı ihtiyaçları test edilebilir biçimde tanımlı | 16 hikâye, tüm FR'ler AC'ye bağlı |
| Uçtan uca sistem senaryoları (kullanıcı gibi, gerçek tarayıcı) | `06_Validation/MANUAL_TESTS.md`, `evidence/` | Bir işletme sahibi ürünü baştan sona kullanabilir (MT-15: bir haftalık gerçekçi kullanım) | MT-01…MT-15 Pass (3'ü ikinci denemede) |
| Farklı ortamda kurulum ve görev denemesi | `06_Validation/evidence/Kurulum_ve_Otomatik_Testler_2026-12-12.md` (ekip arkadaşı) | Ürün başka bir makinede kurulup kullanılabilir | Linux/VMware'de sorunsuz; Windows'ta D-007 |
| Bağımsız UAT | `06_Validation/UAT_Report.md` (şablon), `UAT_Guide.md` | Bağımsız kullanıcılar kabul kriterlerini doğrular (SC-07) | **Not Run** — eşleştirilen grup yürütecek |
| Kullanılabilirlik | `06_Validation/Usability_Test.md` | İlk kez kullanan kişi yardımsız çalışır, G1+G2 ≤ 7 dk (NFR-07, SC-01) | **Not Run** — gerçek katılımcı bekleniyor |

İki amaca da hizmet eden faaliyetler: NFR testleri (teknik ölçüt = doğrulama; SC-02/SC-03 iş hedefi = geçerleme); MT'ler (SRS'e uygunluk = doğrulama; kullanıcı akışı = geçerleme).

## 3. Hedef ve gerçekleşen

| Hedef (yönerge / STP) | Gerçekleşen | Durum |
|---|---|---|
| Unit ≥ 15 · Integration ≥ 6 · System ≥ 8 | 1.637 · 596 · 15 (+3 performans, 7 güvenlik) | ✅ |
| UAT ≥ 5 bağımsız senaryo | 7 senaryo hazır, yürütülmedi | ❌ (bağımsız grupta) |
| Regresyon ≥ 5 yeniden yürütülen test | 1.991 test v1.0 → v1.1, değişen 0 | ✅ |
| Statement / branch ≥ %80 / %70 | Backend %100 / %100 · arayüz %96,8 / %92,9 | ✅ |
| Gereksinim kapsamı %100 (FR + NFR) | %96,4 (NFR-07 Not Run) | 🟡 |
| Yürütülen testlerin ≥ %95'i Pass | Otomatik %100; sistem son sonuç %100 (ilk denemeler dâhil %85,7) | ✅ |
| Açık kritik hata yok | Kritik 0, Yüksek 0 açık | ✅ |
| v1.0 / v1.1 etiketleri, CR, regresyon | `v1.0`, `v1.1`, CR-01, Regression_Test_Report | ✅ |

Metrikler: `08_Final_Assessment/Quality_Metrics_Report.md`.

## 4. Önce / sonra (v1.0 → v1.1)

CR-01 iki gerçek hatayı (D-005, D-006) düzeltti; düzeltme testleri v1.0'da Fail, v1.1'de Pass; 1.991 mevcut testin hiçbirinin sonucu değişmedi; kapsam %100 korundu; statik ölçütler (CC, MI, lint, tip, güvenlik) değişmedi (`Regression_Test_Report.md`, `Static_Analysis_Report.md`).

## 5. Açık hatalar ve kalan riskler

| Konu | Önem | Neden açık | Etki / önlem |
|---|---|---|---|
| D-007 Windows CRLF | Orta | Ertelendi (teslim önceliği belgeler) | Windows'ta WSL içinde `git clone` veya `core.autocrlf` ayarı; `.gitattributes` önerisi |
| D-008 Kullanılabilirlik protokolünde ikinci katılımcı | Orta | Ertelendi | Geçici çözüm: katılımcı sandbox hesap adına kendi kodunu yazar |
| D-009 Zamana bağlı 5 test | Düşük | Ertelendi | Uygulama hatası değil; 17:00–18:00 dışında koşulur; sabit saatle düzeltilecek |
| R1 Mock dış servisler | Orta | Tasarım kararı (v1.0) | Gerçek servis davranışı v1.1+ değişikliğinde (gerçek LLM) doğrulanacak |
| NFR-07 / SC-07 doğrulanmadı | — | Dış katılımcı gerekir | Kılavuzlar hazır; sonuçlar gelince rapora işlenecek |

## 6. Kabul kararı

**Koşullu kabul (ekip görüşü):** v1.1 tüm Must fonksiyonel gereksinimleri ve ölçülebilir teknik NFR'leri karşılıyor; açık Kritik/Yüksek hata yok. Kabul, (1) bağımsız UAT'nin en az %80 Pass vermesi (SC-07) ve (2) kullanılabilirlik testinin NFR-07 ölçütlerini karşılaması koşuluna bağlıdır. Nihai karar bağımsız UAT raporundaki değerlendirici onayıyla verilir.

## 7. Çıkarılan dersler

1. **Yüksek kapsam hatasızlık garantisi değildir.** %100 statement/branch kapsamına rağmen 9 hata bulundu; hiçbirini birim testleri yakalamadı. Hataları gerçek tarayıcıda kullanıcı gibi test etmek (4), gerçek ortamda ölçüm yapıp günlükleri okumak (2) ve başka bir işletim sisteminde kurmak (3) buldu.
2. **Zaman bir test girdisidir.** Enjekte saat (C-06) zamana bağlı mantığı test edilebilir kıldı; ancak gerçek saatten başlayan bir test yine de günün belirli saatinde kırıldı (D-009). Test başlangıç zamanı da sabitlenmeli.
3. **Test verisi de koddur ve test edilmelidir.** Referans verisindeki hata (D-005) gerçek bir uygulama hatasını (D-006) ortaya çıkardı.
4. **Otomatik kapılar işe yarar.** Commit öncesi `check.sh` ve CI, satır uzunluğu gibi hataların `main`'de kalmasını engelledi; iki doğal CI başarısızlığı bir sonraki commit'te düzeltildi.
5. **Testi yürüten kişi farklı olmalı.** Ekip arkadaşının bağımsız denemesi, geliştiricinin kendi ortamında göremediği üç sorunu buldu.

## 8. Gelecekte yapılacak iyileştirmeler

- D-007, D-008, D-009'u düzeltmek (`.gitattributes`, sandbox hesap adının kullanıcıya özgü olması, test başlangıç saatini sabitlemek).
- Gerçek LLM sağlayıcısını kullanıcının kendi anahtarıyla bağlamak (planlanan CR-02, MT-17).
- CI'da FFmpeg kurulumuna yeniden deneme/önbellek; testleri farklı saatlerde ve Windows'ta da koşmak (matris).
- Kullanılabilirlik ve UAT sonuçlarına göre arayüz iyileştirmeleri (ör. konu ekleme alanında Enter davranışı, kart–ekran adı uyumu).
