# AIVO — Test Planı (v1.0)

| Alan | Değer |
|---|---|
| Belge | Test Planı · sürüm 1.0 · 11.12.2026 |
| Ürün | AIVO v1.0 (SRS v1.1'e göre) |
| Hazırlayan | Geliştirme + QA ekibi (Claude ile) |
| İlgili belgeler | `01_Requirements/src/SRS.md` (v1.1), `Project_Vision.md` (BO, SC), `User_Stories.md` (AC, UAT senaryoları), `Use_Case_Specs.md`; `02_Test_Planning/TESTING.md` (test kuralları), `Traceability.md` (T17.2) |

Bu plan, AIVO v1.0'ın **neyi, nasıl, nerede ve hangi ölçütlerle** doğrulayıp geçerleyeceğini tanımlar. Günlük test yazım kuralları (seviyeler, teknikler, etiketleme, `tools/check.sh`, "bitti" tanımı) `TESTING.md`'dedir; bu plan onları tekrar etmez, çerçeveyi verir.

## 1. Amaç

- **Doğrulama (verification):** Ürünün SRS v1.1'deki her fonksiyonel gereksinimi (FR-01…FR-19), fonksiyonel olmayan gereksinimi (NFR-01…NFR-09) ve iş kuralını (BR-01…BR-18) birebir — sınırlar, hata kodları, durum adları dâhil — karşıladığını göstermek.
- **Geçerleme (validation):** Ürünün hedef kullanıcının (KOBİ sahibi) işini gördüğünü, Project Vision'daki başarı ölçütleriyle (SC-01…SC-09) ve bağımsız kabul testleriyle (UAT) göstermek.

## 2. Kapsam

### 2.1. Test edilecekler

| Alan | Gereksinimler | Öncelik |
|---|---|---|
| Hesap, oturum, rol, marka profili | FR-01, FR-02, FR-03, FR-15; BR-10, BR-11, BR-12 | Must |
| Sosyal hesaplar (sandbox OAuth) | FR-04, FR-05 | Must |
| Video projesi, senaryo, render, açıklama | FR-06…FR-09; BR-01, BR-02, BR-03, BR-04, BR-07, BR-13, BR-18 | Must (FR-09 Should) |
| Elle yayın planlama, iptal, otomatik yayınlama | FR-10, FR-11, FR-12; BR-05, BR-06, BR-08, BR-09; SRS 5.3 karar tablosu, Şekil 3 | Must |
| Takip, bildirim, pano | FR-13 | Should |
| Yönetici | FR-14 | Must |
| İçerik serisi, konu kuyruğu, çalıştırma, onay | FR-16…FR-19; BR-14…BR-17; SRS 5.5, 5.6, Şekil 4 | Must |
| Kalite özellikleri | NFR-01…NFR-09 | 6 Must, 3 Should (NFR-02, NFR-07, NFR-09) |
| Kısıtlar | C-01 (adaptör + hata enjeksiyonu), C-02 (gizli bilgi), C-04 (UTC/İstanbul), C-05 (platform profili yapılandırmadan), C-06 (enjekte saat), C-07 (test modu) | — |

Toplam 46 gereksinim (19 FR, 9 NFR, 18 BR). SRS 7 özet tablosunda FR ve NFR'lerden 23'ü Must, 5'i Should (FR-09, FR-13, NFR-02, NFR-07, NFR-09); iş kuralları (BR) ilgili Must gereksinimlerin parçası olarak doğrulanır.

### 2.2. Kapsam dışı

- Gerçek LLM, TTS, görsel ve platform servisleri (v1.0'da hepsi mock/sandbox; K-03). Gerçek LLM v1.1 değişiklik talebiyle ayrı test edilir (Faz 18, MT-17).
- SRS 1.2'de v1.x dışı bırakılanlar: parola sıfırlama, anında yayın, iki aşamalı doğrulama, çoklu marka, ekip/rol zinciri.
- Tarayıcı uyumluluk matrisi ve mobil görünüm (SRS'te gereksinim yok); testler güncel Chromium tabanlı tarayıcıda yapılır.
- Yük testi dışındaki kapasite/dayanıklılık (uzun süreli soak) testleri.

## 3. Yaklaşım

### 3.1. Test seviyeleri

| Seviye | Araç | Ne doğrular | Ne zaman |
|---|---|---|---|
| Birim | pytest, Vitest | `rules/` saf fonksiyonları, durum makineleri, servisler, form doğrulama | Her görevde (`check.sh`) |
| API / bileşen | pytest + FastAPI TestClient | Uç noktaların kod, gövde, hata biçimi (SRS 6.5), yetki | Her görevde |
| Entegrasyon | pytest | İş kuyruğu + zamanlayıcı + `FakeClock`, gerçek FFmpeg, migration, SIGKILL ile yeniden başlatma | Her görevde |
| Güvenlik | pytest | NFR-03 sızıntı taramaları, NFR-04 erişim matrisi (rota listesinden üretilir), NFR-05 enjeksiyon ve hata enjeksiyonu | Her görevde |
| Performans | Locust, ölçüm betikleri (`tools/loadtest/`, `tools/perf/`) | NFR-01, NFR-02, NFR-08 | Faz 16'da ve sürüm öncesi, referans ortamda |
| Statik analiz | ruff, mypy (strict), bandit, radon, oxlint, tsc, coverage | NFR-09 | Her görevde; resmi rapor sürümde |
| Sistem (tarayıcı kabul, 🧪 MT) | Gerçek tarayıcı, kullanıcı gibi | Uçtan uca kullanıcı senaryoları (MT-01…MT-16) | Her kritik bileşen kullanılabilir olunca (`MANUAL_TESTS.md`) |
| Kabul (UAT) | Bağımsız ekip, `UAT_Guide.md` | Kullanıcı hikâyelerinin kabul kriterleri, UAT-01…UAT-07 | v1.0 sürüm adayı (T17.6) |
| Kullanılabilirlik | Gözlem + süre ölçümü (`Usability_Test.md`) | NFR-07, SC-01 | Sürüm öncesi, gerçek kişilerle (T17.5) |

### 3.2. Test tasarım teknikleri

Her kural, doğasına uygun teknikle test edilir (ayrıntı ve kural listesi `TESTING.md` §2):

- **Sınır değer analizi:** tüm sayısal ve uzunluk sınırları (ör. BR-05 için 14/15 dk ve 30 gün sınırı; BR-17 için tam 60. dakika).
- **Denklik sınıfları:** enum alanlar, e-posta, hashtag, ses–dil eşleşmesi.
- **Karar tablosu:** SRS 5.3 (R1–R8) ve 5.5 (S1–S5) — her sütun ve koşul **sırası** testi.
- **Durum geçişi:** proje (Şekil 2), yayın (Şekil 3), seri (Şekil 4) ve konu (SRS 5.6) — geçerli ve temsilî geçersiz geçişler.
- **Hata enjeksiyonu:** her adaptöre zaman aşımı, 5xx, 429, 4xx, geçersiz çıktı, yasaklı kelime (C-01, NFR-05d).
- **Zaman yolculuğu:** `FakeClock` (C-06) ve test modu saati (C-07) ile kilit süresi, onay penceresi, slot üretimi, yeniden deneme, ay dönümü.
- **Senaryo tabanlı:** MT ve UAT senaryoları kullanıcı hikâyelerinden türetilir.
- **Regresyon:** bulunan her hata için önce hatayı yeniden üreten test yazılır (`Defect_Log.md`).

### 3.3. İzlenebilirlik

Her backend testi `@pytest.mark.req("FR-xx", ...)` ile etiketlenir (etiketsiz test `check.sh`'ta uyarıdır); frontend testleri `describe("FR-xx …")` ile adlandırılır. `tools/traceability.py` etiketlerden gereksinim → test → sonuç matrisini üretir (`Traceability.md`, T17.2). Hedef: her FR/NFR/BR en az bir teste bağlı; yalnızca inceleme (I) veya analizle (A) doğrulananlar gerekçeyle işaretlenir.

## 4. Test ortamları

| Ortam | Tanım | Kullanım |
|---|---|---|
| Geliştirici | macOS, Python 3.12 (uv), Node 24, FFmpeg; bellek içi / geçici SQLite | Birim, API, entegrasyon, güvenlik testleri (`tools/check.sh`) |
| CI | GitHub Actions, ubuntu-latest, FFmpeg kurulu | Her push'ta `tools/check.sh` (`.github/workflows/`) |
| Tarayıcı kabul | `tools/dev.sh` veya test modu (`TEST_MODE=true`), geçici veritabanı, `.env.example` + tek kullanımlık anahtarlar, demo hesaplar; Claude in Chrome veya yerleşik tarayıcı (iki oturum için `localhost` ve `[::1]` ayrı kökenleri) | MT-01…MT-16 |
| Referans (SRS 2.6) | Tek makine (≥ 4 çekirdek, 8 GB RAM); uygulama + SQLite + iş kuyruğu aynı makinede; tüm harici servisler mock/sandbox, gecikme enjeksiyonu kapalı; veri `tools/seed_reference.py` (50 işletme, 1.000 proje, 100 seri, 2.000 planlı yayın) | NFR-01, NFR-02, NFR-08 ölçümleri |
| UAT | `UAT_Guide.md`'deki temiz kurulum + test modu (C-07) | Bağımsız kabul ekibi |

Dış ağ kullanılmaz; testler yalnızca mock/sandbox adaptörlerle çalışır. Gerçek parola, anahtar veya kişisel veri kullanılmaz (C-02).

## 5. Giriş, çıkış ve askıya alma ölçütleri

### 5.1. Giriş ölçütleri

- **Görev düzeyi:** ilgili SRS maddeleri okunmuş; testler kodla birlikte (iş kuralı için önce) yazılmış.
- **🧪 MT:** kapıdan önceki tüm görevler tamamlanmış ve `tools/check.sh` yeşil.
- **Performans:** referans verisi kurulmuş, ölçüm sırasında makinede başka ağır iş yok.
- **UAT:** v1.0 sürüm adayı etiketlenmiş, `UAT_Guide.md` hazır, MT-01…MT-16 geçmiş, açık Kritik/Yüksek hata yok.

### 5.2. Çıkış ölçütleri (v1.0 sürümü)

| Ölçüt | Hedef |
|---|---|
| Otomatik testler | %100 geçer (`tools/check.sh` yeşil; CI yeşil) |
| Kapsam (NFR-09) | statement ≥ %80, branch ≥ %70 (backend ve arayüz) |
| Karmaşıklık | CC > 10 fonksiyon yok ya da gerekçeli |
| Statik analiz | kritik/blocker açık bulgu yok |
| İzlenebilirlik | her FR/NFR/BR en az bir teste bağlı (veya I/A gerekçeli) |
| Must gereksinimleri | hepsi karşılanmış (test, MT veya ölçüm kanıtıyla) |
| Performans | NFR-01 (p95 ≤ 2 sn, hata < %1), NFR-02 (10 ölçümün ≥ 9'u ≤ 120 sn), NFR-08 (%100 ≤ 2 dk) |
| Tarayıcı kabul | MT-01…MT-16 Geçti (MT-17 v1.1 kapsamında) |
| Hatalar | açık Kritik ve Yüksek hata yok; açık Orta/Düşük hatalar sürüm notlarında |
| UAT (SC-07) | senaryoların en az %80'i Pass, açık kritik hata yok |

### 5.3. Askıya alma ve yeniden başlatma

- `tools/check.sh` kırmızıysa yeni göreve geçilmez; önce düzeltilir.
- Bir 🧪 MT 3 düzeltme turunda geçmezse test askıya alınır ve ekibe bildirilir (CLAUDE.md §5.2).
- Kritik hata (veri kaybı, güvenlik) bulunursa ilgili alandaki testler askıya alınır; düzeltme + regresyon testinden sonra etkilenen MT'ler baştan yürütülür.

## 6. Teslimatlar

| Belge | Yer | Görev |
|---|---|---|
| Test kuralları | `02_Test_Planning/TESTING.md` | Yürürlükte |
| Test planı (bu belge) | `02_Test_Planning/Test_Plan.md` | T17.1 |
| İzlenebilirlik matrisi | `02_Test_Planning/Traceability.md` | T17.2 |
| Statik analiz raporu | `04_Static_Verification/Static_Analysis_Report.md` | T16.9 |
| Performans raporları | `05_Dynamic_Testing/reports/NFR-0{1,2,8}_*.md` | T16.6–T16.8 |
| Test raporu | `05_Dynamic_Testing/Test_Report_v1.0.md` | T17.3 |
| Tarayıcı kabul sonuçları ve kanıtlar | `06_Validation/MANUAL_TESTS.md`, `06_Validation/evidence/` | Her MT |
| Kullanılabilirlik testi | `06_Validation/Usability_Test.md` | T17.4–T17.5 |
| UAT kılavuzu | `06_Validation/UAT_Guide.md` | T17.6 |
| Hata kaydı | `07_Defect_Management/Defect_Log.md` | Sürekli |
| Final değerlendirme | `08_Final_Assessment/Final_Report.md` | T17.8 |

## 7. Roller ve sorumluluklar

| Rol | Sorumluluk |
|---|---|
| Geliştirme + QA ekibi (2 kişi) | Planlama, test tasarımı, otomatik testler, MT yürütme ve kanıt, hata kaydı ve düzeltme, raporlar |
| Claude (asistan) | Ekip adına test yazma, `check.sh` koşturma, MT'leri tarayıcıda yürütme, ölçümleri alma; belirsizlikte `DECISIONS.md`'ye VARSAYIM yazar, ekip gözden geçirir |
| Bağımsız kabul ekibi | UAT senaryolarını yürütür, sonucu raporlar (SC-07) |
| Gerçek kullanıcılar (≥ 3, ekip dışından) | Kullanılabilirlik testi (NFR-07, SC-01) |

## 8. Takvim

Test etkinlikleri geliştirme fazlarına gömülüdür (`GELISTIRME.md` §3): her görev kendi testleriyle kapanır; her fazın sonunda ilgili 🧪 MT yürütülür; Faz 16'da fonksiyonel olmayan gereksinimler ölçülür; Faz 17'de belgeler, kullanılabilirlik testi, UAT ve v1.0 sürümü gelir; v1.1 değişikliği Faz 18'de regresyon ve MT-17 ile doğrulanır.

## 9. Riskler ve önlemler

| # | Risk | Etki | Önlem |
|---|---|---|---|
| R1 | Gerçek dış servisler yerine mock kullanılması, gerçek ortamdaki davranışı göstermeyebilir | Orta | Adaptör arayüzü (C-01) + mock'larda hata/gecikme enjeksiyonu; sandbox OAuth ve yükleme akışı uçtan uca; gerçek LLM v1.1'de MT-17 ile |
| R2 | Zamana bağlı mantığın (slot, onay penceresi, kota ayı, yeniden deneme) gerçek zamanda test edilememesi | Yüksek | Enjekte saat (C-06) ile birim/entegrasyon testleri; test modu saati (C-07) ile tarayıcıda uçtan uca (MT-11, MT-12, MT-15); gerçek saatle zamanlayıcı ölçümü (NFR-08) |
| R3 | Test verisinin gerçekçi olmaması (performans sonuçlarını iyimser gösterebilir) | Orta | SRS 2.6 hacminde deterministik referans verisi, iş kurallarına uygunluğu testle doğrulanır (D-005 bu yolla bulundu) |
| R4 | Arka plan işlerinde beklenmeyen hatanın sessizce kaybolması | Yüksek | İş kuyruğu hataları günlüğe yazar; seri hattında beklenmeyen hata SKIPPED + bildirim (D-006); SIGKILL yeniden başlatma testi (NFR-06) |
| R5 | Erişim kontrolünün yeni uç noktalarda unutulması | Yüksek | Erişim matrisi rota listesinden üretilir; tabloya yazılmayan uç nokta testi kırmızı yapar (NFR-04) |
| R6 | Gizli bilginin depoya veya günlüğe sızması | Yüksek | `.env` gitignore, `check.sh` gizli bilgi taraması, günlük maskeleme ve NFR-03 uçtan uca tarama testi |
| R7 | İki kişilik ekipte aynı işe aynı anda girilmesi | Düşük | Görev sahiplenme commit'i (`GELISTIRME.md`), her görev sonunda push, devirde oturum günlüğü |
| R8 | Tarayıcı otomasyonunun (eklenti) kullanılamaması | Orta | Yerleşik tarayıcı yedeği; iki oturum için ayrı kökenler (`localhost` / `[::1]`) |
| R9 | Kullanılabilirlik ve UAT için ekip dışı kişilere erişim | Orta | Erken planlama; görev kartları ve kılavuz hazır (T17.4, T17.6); bu adımlar `[KULLANICI]` olarak işaretli |

## 10. Hata yönetimi

Bulunan ve görev içinde hemen düzeltilmeyen her hata `07_Defect_Management/Defect_Log.md`'ye kaydedilir (ID, kaynak, gereksinim, önem, yeniden üretme adımları, durum, düzelten commit). Önem: Kritik (veri kaybı/güvenlik), Yüksek (Must karşılanmıyor), Orta (Should veya geçici çözümlü), Düşük (görsel/metin). Durum akışı: Açık → Düzeltildi → Doğrulandı. Her düzeltme regresyon testiyle birlikte gelir; MT kaynaklı hatalarda MT baştan tekrarlanır.

## 11. Onay

| Rol | Ad | Tarih | Onay |
|---|---|---|---|
| Geliştirme + QA | Malik Enes Alpaslan | | |
| Geliştirme + QA | (ekip arkadaşı) | | |
