# AIVO — System Test Report (Sistem Test Raporu, fonksiyonel olmayan testler dâhil)

| Alan | Değer |
|---|---|
| Ürün / sürüm | AIVO v1.0 sürüm adayı (`main`; her testin commit'i ilgili kanıt dosyasında) |
| Dönem | 10.12.2026 – 12.12.2026 |
| Ortam | Tarayıcı kabul: test modu (`TEST_MODE=true`), geçici SQLite, `.env.example` + tek kullanımlık anahtarlar; Claude in Chrome ve yerleşik tarayıcı. Performans: SRS 2.6 referans ortamı (macOS, 8 çekirdek, 8 GB RAM; uygulama + SQLite + iş kuyruğu aynı makinede; mock/sandbox servisler, gecikme enjeksiyonu kapalı; `tools/seed_reference.py`: 50 işletme, 1.000 proje, 100 seri, 2.000 planlı yayın) |
| Araçlar | Gerçek tarayıcı (uçtan uca, bir kullanıcı gibi); Locust 2.48.0 (yük); ölçüm betikleri `tools/perf/`; pytest (güvenlik ve dayanıklılık) |
| Kanıt | `06_Validation/MANUAL_TESTS.md` (adım adım sonuçlar), `06_Validation/evidence/`, `05_Dynamic_Testing/reports/` |

## 1. Özet

| Gösterge | Hedef (yönerge §5) | Gerçekleşen |
|---|---|---|
| Fonksiyonel sistem testi (uçtan uca senaryo) | ≥ 8 | **15** yürütüldü (MT-01…MT-15) |
| Son sonuç Pass / Fail / Blocked / Not Run | — | **15 / 0 / 0 / 2** (MT-16 sürümde, MT-17 v1.1'de) |
| İlk deneme sonuçları | — | 12 Pass, **3 Fail** (MT-02, MT-06, MT-07 → D-001, D-002, D-003 düzeltildi, tekrar Pass) |
| Performans testleri (NFR-01, NFR-02, NFR-08) | yük ve yanıt süresi | **3 / 3 Pass** |
| Güvenlik testleri (NFR-03, NFR-04, NFR-05) | yetkilendirme, girdi doğrulama, erişim kontrolü | **Pass** (aşağıda) |
| Kullanılabilirlik (NFR-07) | ≥ 3 kullanıcı görevi | **Not Run** — gerçek katılımcılarla yapılacak (hazırlık tamam) |

## 2. Fonksiyonel sistem testleri (uçtan uca, tarayıcıda)

Her test gerçek tarayıcıda, bir kullanıcı gibi yürütüldü; her adımdan sonra ekran okunup beklenen sonuçla karşılaştırıldı, gerekirse API/veritabanıyla doğrulandı. Aynı testin farklı denemeleri ayrı satırdadır.

| Test ID | Gereksinim | Senaryo | Tarih | Sonuç | Bug ID | Kanıt |
|---|---|---|---|---|---|---|
| MT-01 | NFR-05, C-03 | Uygulama iskeleti açılıyor, sağlık kontrolü, CI | 10.12.2026 | Pass | — | `MANUAL_TESTS.md` |
| MT-02 | FR-01, FR-02, BR-10, BR-11 | Kayıt, giriş, çıkış, 5 hatalı girişte kilit | 10.12.2026 | **Fail** | D-001 | `MANUAL_TESTS.md` |
| MT-02 (retest) | 〃 | 〃 | 10.12.2026 | Pass | — | 〃 |
| MT-03 | FR-15, BR-12 | Marka profili ve doğrulama mesajları | 10.12.2026 | Pass | — | 〃 |
| MT-04 | FR-05, FR-06, FR-07, BR-01, BR-13 | Proje, AI senaryo, elle senaryo, düzenleme | 11.12.2026 | Pass | — | 〃 |
| MT-05 | FR-08, BR-03 | Video üretimi ve oynatma (gerçek MP4) | 11.12.2026 | Pass | — | 〃 |
| MT-06 | FR-09, BR-07 | Açıklama ve hashtag | 11.12.2026 | **Fail** | D-002 | 〃 |
| MT-06 (retest) | 〃 | 〃 | 11.12.2026 | Pass | — | 〃 |
| MT-07 | FR-04, NFR-03 | Sosyal hesap bağlama (sandbox OAuth), kaldırma | 11.12.2026 | **Fail** | D-003 | 〃 |
| MT-07 (retest) | 〃 | 〃 | 11.12.2026 | Pass | — | 〃 |
| MT-08 | FR-10, FR-11, BR-04/05/06 | Yayın planlama kuralları, iptal, yeniden zamanlama | 11.12.2026 | Pass (D-004 bulundu, ayrı düzeltildi) | D-004 | 〃 |
| MT-09 | FR-12, BR-08, BR-09 | Otomatik yayınlama ve yeniden deneme (test modu); D-004 doğrulaması | 11.12.2026 | Pass | — | 〃 |
| MT-10 | FR-16, FR-17, BR-14, BR-15 | Seri, konu kuyruğu, AI önerisi, aktifleştirme kuralları | 11.12.2026 | Pass | — | 〃 |
| MT-11 | FR-18, BR-16 | Serinin kendi kendine video üretmesi | 11.12.2026 | Pass | — | `evidence/MT-11_seri-otomatik-uretim.md` |
| MT-12 | FR-19, BR-17 | Onaylama, reddetme, onay süresi dolumu | 11.12.2026 | Pass | — | `evidence/MT-12_onay-ret-sure-dolumu.md` |
| MT-13 | FR-13 | Bildirimler ve pano | 11.12.2026 | Pass | — | `evidence/MT-13_bildirimler-pano.md` |
| MT-14 | FR-14, FR-03 | Yönetici: hesap listesi, askıya alma, plan (iki eş zamanlı oturum) | 11.12.2026 | Pass | — | `evidence/MT-14_yonetici-islemleri.md` |
| MT-15 | FR-16, FR-18, FR-19, NFR-06 | Uçtan uca bir hafta (iki seri, onay/ret, yeniden başlatma) | 11.12.2026 | Pass | — | `evidence/MT-15_uctan-uca-hafta.md` |
| MT-16 | C-03, README | v1.0 son kontrol: temiz kurulum | — | Not Run | — | v1.0 etiketinden sonra |
| MT-17 | v1.1 CR | Kendi API anahtarıyla gerçek yapay zekâ | — | Not Run | — | v1.1 kapsamı |

Ek kurulum doğrulaması (ekip arkadaşı, 12.12.2026, PR #1): Windows/WSL, bulut ve VMware Ubuntu'da kurulum ve G1–G3 akışı tamamlandı; D-007, D-008, D-009 bulundu (`evidence/Kurulum_ve_Otomatik_Testler_2026-12-12.md`).

## 3. Fonksiyonel olmayan testler

### 3.1. Performans

| Test ID | NFR | Ölçüt | Ölçüm | Sonuç | Rapor |
|---|---|---|---|---|---|
| PT-01 | NFR-01 API yanıt süresi | 20 sanal kullanıcı, 30 sn artış + 5 dk sabit yük; `GET /api/projects` ve `GET /api/projects/{id}`; p95 ≤ 2 sn, hata < %1 | p95 **14 ms** / **13 ms**; 5.915 istek, **0 hata** (Locust 2.48.0) | Pass | `reports/NFR-01_yuk_testi.md` (+ ham CSV) |
| PT-02 | NFR-02 Render süresi | 6 sahneli ≈ 60 sn video, 10 ardışık ölçümün ≥ 9'u ≤ 120 sn | **10/10**; en kısa 5,8 · medyan 6,1 · en uzun 6,6 sn (gerçek FFmpeg) | Pass | `reports/NFR-02_render_suresi.md` |
| PT-03 | NFR-08 Zamanlayıcı | ≥ 20 yayın ve ≥ 10 slot; ilk deneme / çalıştırma − hedef ≤ 2 dk, %100 | Yayın **20/20**, seri **10/10**; gecikme 3,3–4,2 sn (gerçek saat) | Pass | `reports/NFR-08_zamanlayici.md` |

PT-03'ün ilk koşusu da Pass'ti; ancak sunucu günlüğünde iki hata görüldü (D-005 referans verisi, D-006 takılı kalan çalıştırma). İkisi düzeltilip ölçüm tekrarlandı; ikinci koşuda günlükte hata yok.

### 3.2. Güvenlik (yalnızca grubun kendi yerel test ortamında)

| Test ID | NFR | Ne doğrulandı | Sonuç | Test |
|---|---|---|---|---|
| ST-01 | NFR-04 Erişim kontrolü | Rota listesinden üretilen matris: 43 korumalı uç nokta × {belirteçsiz, geçersiz, süresi dolmuş, çıkış yapılmış} → 401; yanlış rol → 403; 26 kimlikli uç nokta × başka hesabın kaydı → 404 (sahibinde değil); yeni uç nokta matrise yazılmazsa test kırmızı | Pass (288 test) | `backend/tests/api/test_access_matrix.py` |
| ST-02 | NFR-03 Hassas veri | Tam akış sonrası: DB'de düz metin parola/belirteç 0; bcrypt maliyet 12; AES-GCM; API yanıtlarında parola/özet/platform belirteci yok; günlükte eşleşme 0 | Pass | `backend/tests/security/test_sensitive_data.py` |
| ST-03 | NFR-05 Girdi doğrulama | 12 SQL enjeksiyonu yükü × metin alanları, sorgu ve yol parametreleri: 500 yok, sızıntı yok, metin aynen saklanır | Pass | `backend/tests/security/test_input_robustness.py` |
| ST-04 | NFR-05 Hata yönetimi | Her adaptöre zaman aşımı/5xx/geçersiz çıktı → tanımlı kod; beklenmeyen istisnada temiz 500; servis ayakta | Pass | 〃 + `backend/tests/api/test_error_handlers.py` |
| ST-05 | NFR-06 Dayanıklılık | Gerçek süreç SIGKILL → yeniden başlatma: veri %100 korunur, yarım işler düzgün kapanır | Pass | `backend/tests/integration/test_restart.py` |
| ST-06 | FR-02 Hesap kilitleme | 5 hatalı girişte kilit; tarayıcıda da doğrulandı | Pass | MT-02 + birim testleri |
| ST-07 | Statik güvenlik | bandit: yüksek 0, orta 0 (10 düşük incelendi) | Pass | `04_Static_Verification/Static_Analysis_Report.md` |

### 3.3. Kullanılabilirlik

| Test ID | NFR | Ölçüt | Durum |
|---|---|---|---|
| UX-01 | NFR-07, SC-01 | ≥ 3 ekip dışı, ilk kez kullanan katılımcı; G1 kayıt + marka profili, G2 proje + senaryo + render, G3 seri + 3 konu + aktifleştirme; (a) denemelerin ≥ %80'i yardımsız, (b) G1+G2 ortancası ≤ 7 dk; görev başına hata ve geri bildirim | **Not Run** — form, görev kartları ve moderatör rehberi hazır (`06_Validation/Usability_Test.md`, `06_Validation/Kurulum_ve_Test_Rehberi.md`); ekip arkadaşının deneme turu G1–G3'ü tamamladı ve D-008'i buldu |

## 4. Hatalar

| Bug ID | Bulunduğu test | Önem | Durum |
|---|---|---|---|
| D-001 | MT-02 | Orta | Doğrulandı (MT-02 retest Pass) |
| D-002 | MT-06 | Düşük | Doğrulandı (MT-06 retest Pass) |
| D-003 | MT-07 | Yüksek | Doğrulandı (MT-07 retest Pass) |
| D-004 | MT-08 | Düşük | Doğrulandı (MT-09) |
| D-005 | PT-03 günlüğü | Orta | Doğrulandı (PT-03 tekrarı) |
| D-006 | PT-03 günlüğü | Orta | Doğrulandı (regresyon testleri) |
| D-007 | Kurulum (Windows) | Orta | **Açık** |
| D-008 | Kullanılabilirlik hazırlığı | Orta | **Açık** — UX-01'i 2. katılımcıda engeller |
| D-009 | Otomatik test (zamana bağlı) | Düşük | **Açık** |

## 5. Değerlendirme

- Fonksiyonel sistem testlerinin tamamı son durumda Pass; 3 test ilk denemede Fail oldu ve hata düzeltildikten sonra baştan tekrarlandı.
- Performans ve güvenlik NFR'leri ölçülebilir ölçütleriyle karşılandı.
- Açık konular: kullanılabilirlik testi (gerçek katılımcı), MT-16 (v1.0 etiketi sonrası), D-007/D-008/D-009.
- Gözlem: 9 hatanın 4'ü tarayıcı testlerinde, 2'si performans ölçümü günlüğünde, 3'ü ekip arkadaşının farklı ortamdaki kurulum denemesinde bulundu — %100 otomatik test kapsamı bu hataları yakalamadı. Sistem düzeyi ve farklı ortam testleri otomatik testleri tamamlar.
