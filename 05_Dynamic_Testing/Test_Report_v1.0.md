# AIVO — Test Raporu v1.0

| Alan | Değer |
|---|---|
| Belge | Test Raporu · v1.0 · 11.12.2026 |
| Ürün sürümü | v1.0 sürüm adayı (`main`, T17.2 sonrası `c0d452c`) |
| Dayandığı plan | `02_Test_Planning/Test_Plan.md` |
| Hazırlayan | Geliştirme + QA ekibi (Claude ile) |

## 1. Özet

| Gösterge | Sonuç |
|---|---|
| Otomatik testler | **2.233 test, hepsi geçti** (backend 1.998, arayüz 235); CI yeşil |
| Kapsam (NFR-09) | backend satır %100 / dal %100; arayüz satır %96,8 / dal %92,9 (eşik %80 / %70) |
| Statik analiz | ruff, mypy (strict), oxlint, tsc: 0 bulgu; bandit: 0 yüksek/orta, 10 düşük (incelendi, yanlış alarm); CC > 10 yok |
| İzlenebilirlik | 46 gereksinimden **45 karşılandı**, 1 bekliyor (NFR-07); testi olmayan gereksinim yok |
| Performans | NFR-01, NFR-02, NFR-08 **geçti** (ayrıntı §5) |
| Tarayıcı kabul testleri | MT-01…MT-15 **geçti** (3'ü ikinci denemede); MT-16 sürümde, MT-17 v1.1'de |
| Hatalar | 6 hata bulundu (1 Yüksek, 3 Orta, 2 Düşük); **hepsi düzeltildi ve doğrulandı**; açık hata yok |
| Bekleyen | NFR-07 kullanılabilirlik testi (T17.5, gerçek kullanıcılarla), UAT (T17.6), MT-16 (v1.0 son kontrol) |

**Değerlendirme:** Test planındaki çıkış ölçütlerinden otomatik testler, kapsam, karmaşıklık, statik analiz, izlenebilirlik, performans ve hata ölçütleri karşılandı. Sürüm için kalan ölçütler: kullanılabilirlik testi, UAT (SC-07) ve MT-16.

## 2. Test ortamı

- **Geliştirici:** macOS (Darwin 25.5), 8 çekirdek, 8 GB RAM; Python 3.12.16 (uv), Node 24, FFmpeg; SQLite.
- **CI:** GitHub Actions, ubuntu-latest, FFmpeg kurulu; her push'ta `tools/check.sh`.
- **Tarayıcı kabul:** test modu (`TEST_MODE=true`), geçici veritabanı, `.env.example` + tek kullanımlık anahtarlar; Claude in Chrome bağlı olmadığından yerleşik tarayıcı (iki oturum için `localhost` / `[::1]` kökenleri).
- **Referans (SRS 2.6):** yukarıdaki makine; uygulama + SQLite + iş kuyruğu aynı makinede; mock/sandbox servisler, gecikme enjeksiyonu kapalı; `tools/seed_reference.py` verisi (50 işletme, 1.000 proje, 100 seri, 2.000 planlı yayın).

## 3. Otomatik testler

### 3.1. Seviyelere göre

| Seviye | Araç | Dosya | Test | Sonuç |
|---|---|---|---|---|
| Birim | pytest | 62 | 1.402 | Hepsi geçti |
| API | pytest + TestClient | 33 | 562 | Hepsi geçti |
| Entegrasyon | pytest (migration, SIGKILL yeniden başlatma) | 2 | 3 | Hepsi geçti |
| Güvenlik | pytest (NFR-03 tarama, NFR-05 enjeksiyon) | 2 | 31 | Hepsi geçti |
| **Backend toplam** | | **99** | **1.998** | **Hepsi geçti** (2'si gerçek FFmpeg ister; CI'da çalışır) |
| Arayüz | Vitest + Testing Library | 20 | 235 | Hepsi geçti |

Erişim matrisi (NFR-04) API seviyesinde rota listesinden üretilir: 43 korumalı uç nokta × {belirteçsiz, geçersiz, süresi dolmuş, çıkış yapılmış} → 401, × rol → 403, kimlikli 26 uç nokta × başka hesabın kaynağı → 404.

### 3.2. Gereksinim etiketleri

Etiketsiz backend testi yok (`check.sh` her koşuda denetler). Gereksinim → test eşlemesi `02_Test_Planning/Traceability.md`'de (`tools/traceability/traceability.py` gerçek koşu sonuçlarıyla üretir).

## 4. Kapsam ve statik analiz (NFR-09)

| Ölçüt | Backend | Arayüz | Hedef |
|---|---|---|---|
| Satır (statement) | %100,0 (4.382/4.382) | %96,8 (1.298/1.341) | ≥ %80 |
| Dal (branch) | %100,0 (682/682) | %92,9 (1.050/1.130) | ≥ %70 |
| CC > 10 fonksiyon | 0 (en yüksek 10) | — | 0 veya gerekçeli |
| Kritik/blocker bulgu | 0 | 0 | 0 |

Dışlamalar ve bandit düşük bulgularının gerekçeleri: `04_Static_Verification/Static_Analysis_Report.md`.

## 5. Performans (SRS 2.6 referans ortamında)

| Gereksinim | Hedef | Ölçüm | Sonuç | Rapor |
|---|---|---|---|---|
| NFR-01 API yanıt süresi | 20 kullanıcı, 5 dk sabit yük; p95 ≤ 2 sn, hata < %1 | Proje listesi p95 14 ms, ayrıntı p95 13 ms; 5.915 istek, 0 hata (Locust 2.48.0) | Geçti | `reports/NFR-01_yuk_testi.md` |
| NFR-02 Render süresi | 6 sahneli ≈ 60 sn video, 10 ölçümün ≥ 9'u ≤ 120 sn | 10/10; en kısa 5,8 · medyan 6,1 · en uzun 6,6 sn (gerçek FFmpeg) | Geçti | `reports/NFR-02_render_suresi.md` |
| NFR-08 Zamanlayıcı zamanlılığı | ≥ 20 yayın ve ≥ 10 slot, %100 ≤ 2 dk | Yayın 20/20, seri 10/10; gecikme 3,3–4,2 sn (gerçek saat) | Geçti | `reports/NFR-08_zamanlayici.md` |

Diğer fonksiyonel olmayan gereksinimler testlerle doğrulandı: NFR-03 (uçtan uca sızıntı taraması: DB, yanıtlar, günlük), NFR-04 (erişim matrisi), NFR-05 (12 SQL enjeksiyonu yükü, her adaptöre hata enjeksiyonu, beklenmeyen hatada temiz 500), NFR-06 (gerçek süreci SIGKILL ile öldürüp yeniden başlatma, 16 tablo satır satır karşılaştırma).

## 6. Tarayıcı kabul testleri (🧪 MT)

Ayrıntılı adım sonuçları `06_Validation/MANUAL_TESTS.md`'de, kanıtlar `06_Validation/evidence/`'da.

| MT | Konu | Deneme | Sonuç |
|---|---|---|---|
| MT-01 | Uygulama iskeleti, sağlık, CI | 1 | Geçti |
| MT-02 | Kayıt, giriş, çıkış, kilitleme | 2 (D-001) | Geçti |
| MT-03 | Marka profili | 1 | Geçti |
| MT-04 | Proje, AI/elle senaryo, düzenleme | 1 | Geçti |
| MT-05 | Video üretimi ve oynatma | 1 | Geçti |
| MT-06 | Açıklama ve hashtag | 2 (D-002) | Geçti |
| MT-07 | Sosyal hesap bağlama (sandbox) | 2 (D-003) | Geçti |
| MT-08 | Yayın planlama kuralları | 1 (D-004 bulundu, MT-09'da doğrulandı) | Geçti |
| MT-09 | Otomatik yayınlama, yeniden deneme | 1 | Geçti |
| MT-10 | Seri, konu kuyruğu, AI önerisi | 1 | Geçti |
| MT-11 | Serinin kendi kendine üretimi | 1 | Geçti |
| MT-12 | Onay, ret, süre dolumu | 1 | Geçti |
| MT-13 | Bildirimler ve pano | 1 | Geçti |
| MT-14 | Yönetici: askıya alma, plan | 1 | Geçti |
| MT-15 | Uçtan uca bir hafta + yeniden başlatma | 1 | Geçti |
| MT-16 | v1.0 son kontrol (temiz kurulum) | — | Sürümde (T17.7 sonrası) |
| MT-17 | Kendi API anahtarıyla gerçek AI | — | v1.1 kapsamı, `[KULLANICI]` |

## 7. Hatalar

Hepsi `07_Defect_Management/Defect_Log.md`'de; her biri regresyon testiyle düzeltildi.

| ID | Kaynak | Gereksinim | Önem | Özet | Durum |
|---|---|---|---|---|---|
| D-001 | MT-02 | FR-01, FR-03 | Orta | Geçersiz eski belirteç varken `/kayit` sayfası `/giris`'e atıyordu | Doğrulandı |
| D-002 | MT-06 | FR-09 | Düşük | Açıklama kaydı onay mesajı görünmüyordu | Doğrulandı |
| D-003 | MT-07 | FR-04, NFR-03 | Yüksek | Erişim günlüğü OAuth `code`/`state` değerlerini açık yazıyordu | Doğrulandı |
| D-004 | MT-08 | FR-07, AC-05.4 | Düşük | Aktif yayınlı projede senaryo düzenleme hatasında yönlendirme eksikti | Doğrulandı |
| D-005 | NFR-08 ölçümü | SRS 2.6, FR-15 | Orta | Referans verisi geçersiz sektör yazıyordu | Doğrulandı |
| D-006 | NFR-08 ölçümü | FR-18, NFR-05 | Orta | Seri hattında beklenmeyen hata çalıştırmayı RUNNING'de bırakıyordu | Doğrulandı |

**Açık hata:** yok (Kritik 0, Yüksek 0, Orta 0, Düşük 0).

Gözlem: hataların 4'ü tarayıcı kabul testlerinde, 2'si performans ölçümünün sunucu günlüğünde bulundu — otomatik birim/API testlerinin kaçırdığı türden (tarayıcı oturum durumu, arayüz mesaj durumu, günlük içeriği, üretilmiş veri). Bu, MT'lerin ve gerçek ortam ölçümlerinin otomatik testleri tamamladığını gösteriyor.

## 8. Bekleyen etkinlikler ve riskler

| Etkinlik | Görev | Not |
|---|---|---|
| Kullanılabilirlik testi (NFR-07, SC-01) | T17.4 hazırlık, T17.5 yürütme | Ekip dışından ≥ 3 kişiyle; `[KULLANICI]` |
| UAT (SC-07) | T17.6 | Bağımsız kabul ekibi; senaryoların ≥ %80'i Pass |
| v1.0 son kontrol | MT-16 | Temiz kurulumdan çalıştırma |
| Gerçek LLM (v1.1) | Faz 18, MT-17 | Değişiklik talebiyle |

Kalan risk: Ürün v1.0'da tüm dış servisleri mock/sandbox ile çalıştırır (Test planı R1). Gerçek servis davranışı (gecikme, hata biçimleri, içerik kalitesi) v1.1'de gerçek LLM ile kısmen doğrulanacaktır.
