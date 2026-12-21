# AIVO — Test Planı (v1.0)

| Alan | Değer |
|---|---|
| Belge | Software Test Plan (STP) · sürüm 1.1 · 12.12.2026 (ilk sürüm 1.0: 11.12.2026) |
| Ürün | AIVO v1.0 (SRS v1.1'e göre) |
| Hazırlayan | Geliştirme + QA ekibi (Claude ile) |
| İlgili belgeler | `01_Requirements/src/SRS.md` (v1.1), `Project_Vision.md` (BO, SC), `User_Stories.md` (AC, UAT senaryoları), `Use_Case_Specs.md`; `02_Test_Planning/TESTING.md` (test kuralları), `Traceability.md` (T17.2) |


### Belge geçmişi

| Sürüm | Tarih | Commit | Değişiklik |
|---|---|---|---|
| 0.1 | 10.12.2026 18:22 | `6b9a6c2` | Test yaklaşımı (`TESTING.md`: seviyeler, teknikler, etiketleme, "bitti" tanımı) ve tarayıcı kabul testi tasarımları (`MANUAL_TESTS.md`, MT-01…MT-17) — **ilk uygulama kodundan önce** (ilk kod commit'i `58b8e0f`, 18:31) GitHub'a kaydedildi. |
| 1.0 | 11.12.2026 | `17783e2` | Bu belge: kapsam, yaklaşım, ortamlar, giriş/çıkış ölçütleri, riskler (T17.1). |
| 1.1 | 12.12.2026 | — | Final yönergesine göre: puanlı risk tablosu (olasılık × etki, sorumlu), araçlar ve sürümler, test verisi yönetimi, %95 çıkış ölçütü, v1.0/v1.1 sürüm tanımı. |
| 2.0 | 21.12.2026 | — | Ek B: v2.0 (CR-03, SRS v2.0) test yaklaşımı — gerçek servis adaptörleri, DENEME/GERÇEK mod, maliyet, trend ajanı, arayüz kalite çıtası, yeni MT'ler, çıkış ölçütleri ve riskler (T20.3). |

Not: Tek belge hâlindeki STP 1.0 kod geliştirmeyle birlikte yazıldı; kodlamadan önce kaydedilen test planı içeriği 0.1 sürümündeki `TESTING.md` ve `MANUAL_TESTS.md`'dir.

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

### 4.1. Araçlar ve sürümler

| Amaç | Araç | Sürüm |
|---|---|---|
| Backend birim/entegrasyon testi | pytest · pytest-cov · coverage.py | 9.2.0 · 7.1.0 · 7.18.0 |
| Backend çatısı | Python · FastAPI · SQLAlchemy · Alembic · uvicorn | 3.12.16 · 0.166.0 · 2.1.10 · 1.20.1 · 0.56.0 |
| Arayüz testi | Vitest · Testing Library · @vitest/coverage-v8 | 5.1.2 · 16.3.3 · 5.1.2 |
| Arayüz çatısı | React · Vite · TypeScript · Node | 19.3.1 · 8.4.2 · 7.0.2 · 26.15 |
| Statik analiz | ruff · mypy (strict) · bandit · radon · oxlint · tsc | 0.17.6 · 2.4.1 · 1.9.4 · 6.0.1 · 1.97.0 · 7.0.2 |
| Performans | Locust · ölçüm betikleri (`tools/perf/`) | 2.48.0 |
| Video | FFmpeg | 9.1 |
| CI | GitHub Actions (ubuntu-latest) | `.github/workflows/ci.yml` |
| Sistem/kabul | Claude in Chrome, Claude yerleşik tarayıcı (gerçek tarayıcıda kullanıcı gibi) | — |

### 4.2. Test verisi yönetimi

- **Kurgusal veri:** tüm test verisi uydurmadır ("Moda Kahve", "Elif'in Kahvecisi", `*.test` / `*.example` alan adları). Gerçek kişisel veri, gerçek parola veya gerçek sosyal medya hesabı kullanılmaz.
- **Otomatik testler:** her test kendi verisini fikstür ve fabrika fonksiyonlarıyla kurar; bellek içi veya geçici SQLite; testler birbirinden bağımsızdır.
- **Demo verisi:** `tools/seed_demo.py` — yönetici ve örnek işletme hesabı; parolalar `.env`'deki `DEMO_*` değişkenlerinden (örnek değerler `.env.example`'da).
- **Referans verisi (SRS 2.6):** `tools/seed_reference.py` — 50 işletme, 1.000 proje, 100 seri, 2.000 planlı yayın; deterministik, iş kurallarına uygun (testle doğrulanır).
- **Gizli bilgi:** anahtarlar yalnızca `.env`'de (git dışı); `check.sh` gizli bilgi taraması yapar.
- Ayrıntı: `02_Test_Planning/Test_Data/README.md`.

### 4.3. Sürümler

| Etiket | Commit | Tanım |
|---|---|---|
| `v1.0` | `11aca35` (11.12.2026) | İlk çalışan ve sistem testinden geçen sürüm (tüm Must işlevleri, MT-01…MT-14, NFR-01…NFR-06, NFR-02 ölçümü) |
| `v1.1` | teslim commit'i | CR-01 (D-005, D-006 düzeltmeleri ve izlenebilirlik/kapsam araçları) sonrası; regresyon: `07_Defect_Management/Regression_Test_Report.md` |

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
| Yürütülen testlerin başarı oranı (yönerge) | ≥ %95 Pass (Pass ÷ (Pass + Fail)) |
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

Olasılık (O) ve etki (E) 1–5; skor = O × E. Skor ≥ 12 olan riskler **yüksek**tir ve ilgili gereksinimler önce test edilir (aşağıdaki "öncelikli testler"). Excel sürümü: `02_Test_Planning/Risk_Analysis.xlsx`.

| ID | Risk | İlgili gereksinim | O | E | Skor | Önlem | Öncelikli testler | Sorumlu | Gerçekleşti mi? |
|---|---|---|---|---|---|---|---|---|---|
| R1 | Gerçek dış servisler yerine mock kullanılması gerçek davranışı göstermeyebilir | FR-06, FR-08, FR-12, C-01 | 3 | 3 | 9 | Adaptör arayüzü + hata/gecikme enjeksiyonu; sandbox OAuth ve yükleme uçtan uca; gerçek LLM v1.1 kapsamında | Hata enjeksiyonu (NFR-05d), MT-07, MT-09 | Malik E. Alpaslan | Kısmen (kalan risk) |
| R2 | Zamana bağlı mantığın (slot, onay penceresi, kota ayı, yeniden deneme) yanlış çalışması | FR-12, FR-18, FR-19, BR-08, BR-16, BR-17, NFR-08 | 4 | 4 | **16** | Enjekte saat (C-06), test modu saati (C-07), gerçek saatle NFR-08 ölçümü | Durum/zaman testleri, MT-09, MT-11, MT-12, MT-15, PT-03 | Malik E. Alpaslan | Evet → D-009 (test zamana bağlıydı) |
| R3 | Test verisinin gerçekçi olmaması | NFR-01, NFR-02, NFR-08 | 3 | 3 | 9 | SRS 2.6 hacminde deterministik referans verisi, testle doğrulanır | `test_reference_data.py` | Malik E. Alpaslan | Evet → D-005 |
| R4 | Arka plan işlerinde beklenmeyen hatanın sessizce kaybolması | FR-18, NFR-05, NFR-06 | 3 | 5 | **15** | Günlük, SKIPPED + bildirim, SIGKILL yeniden başlatma testi | IT-08, `test_series_production.py` | Malik E. Alpaslan | Evet → D-006 |
| R5 | Erişim kontrolünün bir uç noktada unutulması | NFR-04, FR-03 | 3 | 5 | **15** | Rota listesinden üretilen erişim matrisi | ST-01 (288 test) | Malik E. Alpaslan | Hayır |
| R6 | Gizli bilginin depoya, yanıta veya günlüğe sızması | NFR-03, C-02 | 3 | 5 | **15** | `.env` git dışı, gizli bilgi taraması, günlük maskeleme, uçtan uca tarama | ST-02, MT-07 | Malik E. Alpaslan | Evet → D-003 (günlükte OAuth kodu) |
| R7 | İki kişilik ekipte aynı işe aynı anda girilmesi | — | 2 | 2 | 4 | Görev sahiplenme commit'i, devir notları | — | Ekip | Hayır |
| R8 | Tarayıcı otomasyonunun kullanılamaması | Sistem testleri | 3 | 2 | 6 | Yerleşik tarayıcı yedeği, iki köken | — | Malik E. Alpaslan | Evet (yedek kullanıldı) |
| R9 | Kullanılabilirlik ve UAT için ekip dışı kişilere erişim | NFR-07, SC-07 | 4 | 3 | **12** | Erken hazırlık; kılavuz ve kartlar hazır | UX-01, UAT-01…07 | Ekip arkadaşı (tigergetir) | Açık |
| R10 | Farklı işletim sistemlerinde kurulumun bozulması | README, C-03 | 3 | 3 | 9 | Temiz kurulum testi (MT-16), farklı ortamda kurulum denemesi | MT-16, kurulum denemesi | Ekip arkadaşı (tigergetir) | Evet → D-007 (Windows CRLF) |
| R11 | Kullanılabilirlik test protokolünün ortam koşullarıyla çakışması | NFR-07, FR-04 | 3 | 3 | 9 | Moderatör deneme turu | Deneme turu | Ekip arkadaşı (tigergetir) | Evet → D-008 |

## 10. Hata yönetimi

Bulunan ve görev içinde hemen düzeltilmeyen her hata `07_Defect_Management/Defect_Log.md`'ye kaydedilir (ID, kaynak, gereksinim, önem, yeniden üretme adımları, durum, düzelten commit). Önem: Kritik (veri kaybı/güvenlik), Yüksek (Must karşılanmıyor), Orta (Should veya geçici çözümlü), Düşük (görsel/metin). Durum akışı: Açık → Düzeltildi → Doğrulandı. Her düzeltme regresyon testiyle birlikte gelir; MT kaynaklı hatalarda MT baştan tekrarlanır.

## 11. Onay

| Rol | Ad | Tarih | Onay |
|---|---|---|---|
| Geliştirme + QA | Malik Enes Alpaslan | | |
| Geliştirme + QA | (ekip arkadaşı) | | |

## Ek B. v2.0 test planı eki (CR-03)

Kaynak gereksinimler: `01_Requirements/src/SRS_v2.0.md` (FR-20…FR-25, NFR-10, NFR-11, BR-19…BR-23, C-01/C-08/C-09). İzlenebilirlik: `02_Test_Planning/Traceability_v2.0.md` (`traceability.py --v2`; bir MT yalnızca `MANUAL_TESTS.md`'de "Geçti" satırı varsa kanıt sayılır). v1.1 matrisi ve bu planın 1–11. bölümleri v1.x için geçerliliğini korur.

### B.1. Kapsam

| Alan | Gereksinim | Seviyeler |
|---|---|---|
| Yeni arayüz, terimler sözlüğü, ilk kurulum rehberi, deneme modu şeridi | FR-25, NFR-11, NFR-07 (G4) | Bileşen (Vitest), tarayıcı kabul (MT-19), ekran görüntüsü incelemesi, kullanılabilirlik (T26.3) |
| Gerçek video hattı, ilerleme | FR-20 | Birim (sahte HTTP), entegrasyon (render servisi + sahte adaptörler + gerçek FFmpeg), MT-20 (deneme), MT-23 (gerçek) |
| Maliyet tahmini ve sınırı | FR-21, BR-19 | Birim (sınır değer, karar tablosu: klip 6→4→0 sn → `COST_LIMIT_EXCEEDED`), API, seri çalıştırması (SKIPPED + kuyruk başı) |
| Gerçek platform bağlantısı, yükleme, belirteç yenileme | FR-22, BR-23, BR-09 | Birim (sahte HTTP: OAuth, yenileme, yükleme adımları, hata sınıflandırma), durum geçişi (EXPIRED), MT-21 (sandbox), MT-25 (gerçek) |
| Trend raporu ve fikirden üretim | FR-23, FR-24, BR-20…BR-22 | Birim (BR-22 sınırları, günlük izlenme, BR-20 denetimi), karar tablosu (FAILED nedenleri), API, MT-22 (deneme), MT-24 (gerçek) |
| Gerçek mod maliyeti ve süresi | NFR-10 | Ölçüm (T26.2), faturalama paneliyle çapraz kontrol |

Kapsam dışı: harici servislerin kendi doğruluğu ve içerik kalitesinin nesnel ölçümü (çıktı kalitesi CLAUDE.md §4.1'deki öz denetim listesiyle incelenir ve kanıtlanır).

### B.2. Yaklaşım

- **Ağa çıkmayan testler (C-01):** Her gerçek adaptör, istek biçimini, yanıt ayrıştırmayı, zaman aşımı/5xx/429/4xx eşlemesini ve geçersiz çıktıyı sahte HTTP istemcisiyle (`FakeHttp`) test eder. Otomatik test koşusunda dış ağ isteği sayısı 0'dır; CI ağ erişimi olmadan da yeşil olmalıdır.
- **İki mod:** Mevcut 2.000+ test DENEME modunda regresyon olarak koşar. GERÇEK mod başlangıç doğrulaması (C-08: eksik anahtar → açılmaz) birim testtir.
- **Maliyet:** Birim fiyat tablosu yapılandırmadır; tahmin fonksiyonu sınır değerlerle (sınıra eşit kabul, 0,01 $ fazlası ret) ve plan küçültme karar tablosuyla test edilir. Gerçekleşen maliyet, sahte adaptörlerin bildirdiği kullanım miktarlarından hesaplanır.
- **Uzun süren işlemler:** Klip üretimi ve platform yüklemesi "bekliyor → bitti / hata / zaman aşımı" dizileriyle, `FakeClock` ve sahte HTTP yanıt sırasıyla test edilir; gerçek bekleme yapılmaz.
- **Arayüz:** Her yeni ekran için boş/yükleniyor/hata durumu testleri; sözlük dışı ham terim (DRAFT, RENDERING, hata kodu) görünmemesi testi; 375 px ve 1440 px ekran görüntüsü öz denetimi (kanıt `06_Validation/evidence/v2_ui/`).
- **Hata kataloğu:** Yeni hata kodları eklendiğinde katalog testleri `SRS_v2.0.md` 6.5'e göre çalışır.

### B.3. Yeni tarayıcı kabul testleri

| MT | Konu | Mod | Kim yürütür |
|---|---|---|---|
| MT-19 | Yeni arayüz: ilk kez gelen kullanıcı | DENEME | Claude |
| MT-20 | Video hattı: ilerleme, maliyet tahmini, sınır aşımı | DENEME | Claude |
| MT-21 | Hesap bağlama ve yayın akışı | DENEME (sandbox) | Claude |
| MT-22 | Trend fikirleri: tara → fikir → video / seri konusu | DENEME | Claude |
| MT-23 | Gerçek yapay zekâ videosu (< 1 $) | GERÇEK | Claude, anahtarları kullanıcı girdikten sonra |
| MT-24 | Gerçek trend raporu | GERÇEK | Claude, anahtarlardan sonra |
| MT-25 | Üç platformda gerçek yayın | GERÇEK | Claude, hesap kurulumlarından sonra |

Adımlar ilgili fazın görevinde `06_Validation/MANUAL_TESTS.md`'ye yazılır.

### B.4. Ortam

- DENEME modu: Bölüm 4'teki ortam aynen.
- GERÇEK mod: aynı makine; Google Cloud projesi (Gemini, görsel, Veo, YouTube Data API), platform geliştirici uygulamaları; anahtarlar yalnızca kök `.env`'de (C-02, C-08). Gerçek mod testlerinde bütçe uyarısı (aylık 10 $) önerilir; her MT'nin gerçekleşen maliyeti kanıta yazılır.

### B.5. Çıkış ölçütleri (v2.0)

1. `tools/check.sh` yeşil (statement ≥ %80, branch ≥ %70; hedef mevcut %100 / %99,6 düzeyini korumak).
2. `Traceability_v2.0.md`'de Must gereksinimlerin tamamı "Karşılandı"; NFR-07 ve NFR-10 ölçüm kanıtlı.
3. MT-19…MT-25 "Geçti".
4. Açık Kritik/Yüksek hata yok (`Defect_Log.md`).
5. Faz sonu öz denetimleri (T21.9, T22.8, T23.7, T24.7, T25.1b) tamamlanmış ve kanıtlanmış.

### B.6. Ek riskler

| Risk | Olasılık | Etki | Önlem | Sorumlu |
|---|---|---|---|---|
| Servis fiyatı veya model adı değişir, maliyet sınırı aşılır | Orta | Yüksek | Birim fiyatlar ve model adları yapılandırmada; T22.1'de resmi sayfadan doğrulama; NFR-10 ölçümü | Geliştirici |
| Platform denetimi gecikir (YouTube gizli, TikTok yalnızca ben) | Yüksek | Orta | Görünürlük kısıtı arayüzde gösterilir (FR-22(e)); kabulde gizli yükleme başarılı sayılır | Ürün sahibi |
| OAuth dönüş adresi https ister (localhost) | Orta | Orta | T23.1'de platform kuralları; gerekirse yerel tünel, Platform_Setup.md | Geliştirici |
| Gerçek servis kesintisi test gününde | Orta | Orta | Yeniden deneme + yedek model (K-78); MT'ler başka gün tekrarlanabilir; DENEME modu MT'leri bağımsız | Geliştirici |
| Yapay zekâ çıktısı kalitesiz/uygunsuz | Orta | Yüksek | BR-13/BR-20 denetimleri, istem iyileştirme öz denetimleri, onay modu | Geliştirici |
| YouTube Data API günlük kotası | Düşük | Orta | BR-21 (günde 3 rapor), rapor başına ≤ 600 birim, önbellek | Geliştirici |

