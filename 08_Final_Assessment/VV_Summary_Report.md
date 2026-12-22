# AIVO — V&V Summary Report (Doğrulama ve Geçerleme Özet Raporu)

| Alan | Değer |
|---|---|
| Ürün | AIVO — KOBİ'ler için marka profiline göre yapay zekâ destekli kısa video üretimi ve zamanlanmış yayın |
| Sürümler | v1.0 (`11aca35`), v1.1 (`3295ee6` kod; etiket `v1.1`), v1.2.0, **v2.0.0 (CR-03, teslim sürümü)** |
| Tarih | 12.12.2026 (v1.x) · 23.12.2026 (v2.0 bölümü) |
| Dayanak | SRS v1.1 (ISO/IEC/IEEE 29148'e uyarlanmış), STP (29119-3), test teknikleri (29119-4), kalite modeli (ISO/IEC 25010), V&V (IEEE 1012) — tam uyumluluk değil, yönergedeki uyarlanmış içerik |

## 0. v2.0 değerlendirmesi (23.12.2026)

v2.0 (CR-03) ürünü "mock servislerle çalışan demo"dan **gerçek servislerle çalışan ürüne** taşıdı: Google Gemini ile video üretimi, YouTube trend ajanı, YouTube Shorts ve Instagram Reels'e gerçek yayın, yeni arayüz. Aşağıdaki §1–§8 v1.x dönemini anlatır; bu bölüm v2.0'ın özetidir.

### 0.1. Doğrulama ve geçerleme kanıtları

| Faaliyet | Kanıt | Sonuç |
|---|---|---|
| Otomatik testler (birim, API, entegrasyon, güvenlik, arayüz) | `05_Dynamic_Testing/Test_Report_v2.0.md` | 2.802 test (2.456 + 346), hepsi Pass |
| Statik analiz (NFR-09) | `04_Static_Verification/Static_Analysis_Report.md` | ruff/mypy/oxlint/tsc 0; bandit yüksek/orta 0; CC ≤ 10; MI ort. 69,3 |
| Kapsam | aynı | backend %99,4 / %97,0 · arayüz %96,0 / %92,0 |
| İzlenebilirlik (SRS v2.0 eki) | `02_Test_Planning/Traceability_v2.0.md` | 57 / 59 karşılandı (25 FR, 11 NFR, 23 BR); testi olmayan gereksinim yok; 2 bekliyor: NFR-07 kullanılabilirlik (K-124) ve NFR-10 gerçek mod maliyet/süre ölçümü (sistematik ölçüm ertelendi, K-102; MT-23 gözlemi var) |
| Faz sonu öz denetimleri (🔍 T20…T25) | `06_Validation/evidence/` | Her fazın ekranları ve çıktıları §4.1 listesiyle incelendi; bulunan kusurlar aynı görevde düzeltildi |
| Gerçek modda kabul testleri | `06_Validation/MANUAL_TESTS.md` MT-23/24/25 | Pass: 0,64 $'lık gerçek video, gerçek trend raporu, YouTube ve Instagram'da herkese açık yayın |
| Ürün çıktısının incelenmesi (geçerleme) | T25.1b, video kareleri | Türkçe metin, altyazı, 9:16 görüntü ve ses incelendi; altyazı çakışması ve tekrarlanan kapanış cümlesi düzeltildi |

### 0.2. Hedef ve gerçekleşen (CR-03)

| Hedef | Gerçekleşen | Durum |
|---|---|---|
| Video başına < 1 $ | 0,64 $ (4 gerçek render; tahmin = gerçekleşen) | ✅ |
| YouTube + Instagram + TikTok'a gerçek yayın | YouTube ✅, Instagram ✅; TikTok kullanıcı kararıyla kapsam dışı (K-121) | 🟡 (kapsam daraltıldı) |
| YouTube trend ajanı | Gerçek Shorts → analiz → fikir → video (MT-24) | ✅ |
| Yeni arayüz, "dümenden yok" | MT-19 + öz denetimler; bitmemiş özellik arayüzde görünmez | ✅ |
| Kapsam ≥ %80 / %70, CC ≤ 10, açık kritik hata yok | Karşılandı; açık hata 0 | ✅ |
| Kullanılabilirlik testi (NFR-07) | Yürütülmedi (K-124, kullanıcı kararı) | ❌ |
| Kapsamlı regresyon ve performans (T26.1/T26.2) | Ertelendi (K-102); tam `check.sh` her görevde koştu | 🟡 |

### 0.3. Kabul kararı (v2.0)

**Kabul (ekip görüşü), bilinen sınırlamalarla.** Tüm Must gereksinimler ve CR-03'ün ana hedefleri gerçek servislerle kanıtlandı; açık hata yok. Sınırlamalar: TikTok kapsam dışı, kullanılabilirlik gerçek kullanıcılarla ölçülmedi, ürün ekibin kendi bilgisayarında çalıştırılmak üzere hazırlandı (sunucuya kurulum kapsam dışı).

### 0.4. v2.0'dan çıkarılan dersler

1. **Sahte servis gerçeğin yerini tutmaz.** Gerçek servislere geçince sahte istemcilerle yazılmış testlerin göremediği hatalar çıktı: bağlantı kopması (D-013), tarayıcı önbelleği (D-011), platformun giriş yöntemini değiştirmesi (K-122). Gerçek modda uçtan uca test şarttır.
2. **Dış platform kuralları değişir.** Meta yeni uygulamalarda "Instagram girişi"ni kapatmıştı; adaptör katmanı (C-01) sayesinde değişiklik iki dosyada kaldı ve testler yeniden yazılan akışı hemen doğruladı.
3. **Çıktının kendisine bakmak gerekir.** Testler "video üretildi" diyordu; kareler incelenince altyazı çakışması ve tekrarlanan cümle bulundu (T25.1b).
4. **Maliyet bir test ölçütüdür.** Tahmin ve gerçekleşen maliyetin aynı ekranda gösterilmesi ve karşılaştırılması (D-012) bütçe hedefini doğrulanabilir kıldı.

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
