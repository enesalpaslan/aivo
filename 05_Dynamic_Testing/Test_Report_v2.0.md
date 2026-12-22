# AIVO — Test Raporu v2.0

| Alan | Değer |
|---|---|
| Belge | Test Raporu · v2.0 · 23.12.2026 |
| Ürün sürümü | v2.0.0 (`main`, CR-03 / Faz 20–26) |
| Dayandığı plan | `02_Test_Planning/Test_Plan.md`, SRS v2.0 eki (CR-03) |
| Önceki rapor | `Test_Report_v1.0.md` (v1.0/v1.1) |
| Hazırlayan | Geliştirme + QA ekibi (Claude ile) |

## 1. Özet

| Gösterge | Sonuç |
|---|---|
| Otomatik testler | **2.802 test, hepsi geçti** (backend 2.456, arayüz 346); `tools/check.sh` yeşil |
| Kapsam (NFR-09) | backend satır %99,4 / dal %97,0; arayüz satır %96,0 / dal %92,0 (eşik %80 / %70) |
| Statik analiz | ruff, mypy (strict, 123 dosya), oxlint, tsc: 0 bulgu; bandit: 0 yüksek/orta, 12 düşük (incelendi, yanlış alarm); CC > 10 yok (961 blok, ort. 2,42) |
| İzlenebilirlik (v2.0) | 57 / 59 karşılandı (25 FR, 11 NFR, 23 BR); testi olmayan gereksinim yok; 2 bekliyor: NFR-07 kullanılabilirlik (K-124) ve NFR-10 gerçek mod maliyet/süre ölçümü (sistematik ölçüm ertelendi, K-102; MT-23 gözlemi var) |
| Gerçek modda kabul testleri | MT-23 (gerçek video), MT-24 (gerçek trend raporu), MT-25 (gerçek YouTube + Instagram yayını) **geçti** |
| Deneme modunda kabul testleri | MT-19 (yeni arayüz, ilk kullanıcı) **geçti**; MT-16 (temiz kurulum) yeniden **geçti** |
| Hatalar (v2.0 dönemi) | 5 hata (D-010…D-014: 1 Yüksek, 2 Orta, 2 Düşük); **hepsi düzeltildi**, regresyon testli; açık hata yok |
| Ertelenen | MT-20/21/22, T26.1, T26.2 (K-102), T26.3 kullanılabilirlik testi (K-124) — §8 |

**Değerlendirme:** v2.0'ın asıl yeniliği olan gerçek dış servisler (Google Gemini ile video, YouTube Trend araması, YouTube ve Instagram'a yayın) gerçek hesaplarla uçtan uca çalıştırıldı ve kanıtlandı: iki gerçek video herkese açık yayınlandı. Otomatik testler, kapsam, karmaşıklık ve statik analiz çıkış ölçütleri karşılandı. Kapsamlı regresyon/performans ölçümleri ve kullanılabilirlik testi kullanıcı kararıyla ertelendi; bunun yerine faz sonu öz denetimleri ve gerçek mod MT'leri yürütüldü.

## 2. Test ortamı

- **Geliştirici makineleri:** macOS (Darwin 25.5, Apple M1, 8 GB) ve Windows 11 (ekip arkadaşı); Python 3.12 (uv), Node 24, FFmpeg; SQLite.
- **Otomatik testler:** pytest + `pytest-xdist` (paralel, tam koşu macOS'ta ≈ 12 dk, Windows'ta ≈ 8,5 dk); Vitest + Testing Library. Testler ağa çıkmaz: dış servisler sahte HTTP istemcisi ve mock/sandbox adaptörlerle sınanır (C-01).
- **Gerçek mod kabul (MT-23/24/25):** `ADAPTER_MODE=real`; Google Gemini API (ön ödemeli kredi), YouTube Data API v3 (OAuth), Instagram Graph API (Meta birleşik giriş, K-122). Instagram'ın videoyu çekebilmesi için yerel sunucu ngrok tüneliyle `https` olarak dışarı açıldı (`PUBLIC_BASE_URL`).
- **Tarayıcı:** Claude in Chrome bağlı olmadığından yerleşik tarayıcı; izin ekranlarında (Google, Meta) giriş ve onay adımlarını kullanıcı yaptı.

## 3. Otomatik testler

| Seviye | Araç | Kapsam | Sonuç |
|---|---|---|---|
| Birim | pytest | iş kuralları (`rules/`), servisler, adaptörler (mock + gerçek adaptörler sahte HTTP ile), kurgu | Hepsi geçti |
| API | pytest + TestClient | tüm uç noktalar, erişim matrisi (NFR-04), hata kodları (SRS 6.5) | Hepsi geçti |
| Entegrasyon | pytest | migration upgrade/downgrade (0001…0015), yeniden başlatma (NFR-06), gerçek FFmpeg render | Hepsi geçti |
| Güvenlik | pytest + bandit + gizli bilgi taraması | NFR-03 sızıntı, NFR-05 enjeksiyon/hata enjeksiyonu, belirteç şifreleme | Hepsi geçti |
| **Backend toplam** | | **2.456 test** | **Hepsi geçti** |
| Arayüz | Vitest + Testing Library | 27 dosya, sayfa ve bileşen davranışları | **346 test, hepsi geçti** |

v2.0'da eklenen başlıca test grupları:

| Alan | Örnek test dosyaları | Ne sınanıyor |
|---|---|---|
| Gerçek video hattı | `tests/unit/test_real_adapters.py`, `test_google_image.py`, `test_google_clip.py`, `test_ffmpeg_composer.py`, `test_cost.py`, `test_render_pipeline.py` | Gemini yanıtlarının doğrulanması, hata eşlemesi, yeniden deneme, maliyet hesabı (FR-21), FFmpeg filtre grafiği, altyazı zamanlaması |
| Gerçek yayın | `test_youtube_uploader.py`, `test_instagram_uploader.py`, `test_oauth_providers.py`, `test_social_callback_api.py` | OAuth adresleri ve belirteç değişimi, yenileme (BR-23), yükleme adımları, `#Shorts` ekleme (D-014), kalıcı/geçici hata ayrımı |
| Trend ajanı | `test_trend_service.py`, `test_trend_rules.py`, `test_trend_writer.py`, `tests/api/test_trends_api.py` | Arama ifadeleri, Shorts seçimi, analiz, fikir üretimi, bağlantı kopması (D-013) |
| Yeni arayüz | `src/pages/**/*.test.tsx` | Rehber, ilerleme çubuğu, maliyet kartı, hesap kartları, boş/hata durumları |

## 4. Kapsam ve statik analiz (NFR-09)

| Ölçüt | Backend | Arayüz | Hedef |
|---|---|---|---|
| Satır (statement) | %99,4 | %96,0 (1.757/1.830) | ≥ %80 |
| Dal (branch) | %97,0 | %92,0 (1.592/1.731) | ≥ %70 |
| CC > 10 fonksiyon | 0 (en yüksek 10) | — | 0 veya gerekçeli |
| Kritik/blocker bulgu | 0 | 0 | 0 |

Ayrıntı, v1.1 → v2.0 karşılaştırması ve bandit gerekçeleri: `04_Static_Verification/Static_Analysis_Report.md`.

## 5. Performans ve maliyet (gerçek servislerle, MT gözlemleri)

T26.2'deki 5 videoluk sistematik ölçüm ertelendi (K-102). Gerçek mod MT'lerinde gözlenen değerler:

| Ölçüt | Hedef (CR-03) | Gözlem | Sonuç |
|---|---|---|---|
| Video başına maliyet | < 1 $ | 4 gerçek render, her biri **0,64 $** (tahmin = gerçekleşen) | Karşılandı |
| Render süresi (≈ 30 sn video) | NFR-02 (≤ 120 sn, mock hat için) | 98 sn (MT-23), 156 sn (MT-24, açılış klibi kuyrukta bekledi) | Bilgi: gerçek servis süresi dış servise bağlı |
| Trend raporu süresi | — | 75 sn (MT-24, 2. tur) | Bilgi |
| Zamanlanmış yayın | ≤ 2 dk gecikme (NFR-08) | YouTube 00:40:2x, Instagram 01:20'de PUBLISHED | Karşılandı |

v1.0'daki NFR-01/02/08 ölçümleri (`reports/`) mock hat için geçerlidir; v2.0'da bu kod yolları değişmedi.

## 6. Tarayıcı kabul testleri (v2.0)

Ayrıntılı adım sonuçları `06_Validation/MANUAL_TESTS.md`'de, kanıtlar `06_Validation/evidence/`'da.

| MT | Konu | Mod | Deneme | Sonuç |
|---|---|---|---|---|
| MT-16 | Temiz kurulumdan çalıştırma | deneme | 2 (D-010) | Geçti |
| MT-18 | Gerçek demo modu (CR-02, Gemini + Pixabay) | gerçek | 1 | Geçti |
| MT-19 | Yeni arayüz: ilk kez gelen kullanıcı | deneme | 2 (D-008) | Geçti |
| MT-20 | Video hattı deneme modunda | — | — | Ertelendi (K-102), T22.8 öz denetiminde kısa kontrol |
| MT-21 | Hesap bağlama ve yayın (sandbox) | — | — | Ertelendi (K-102), T23 öz denetiminde kısa kontrol |
| MT-22 | Trend fikirleri (deneme modu) | — | — | Ertelendi (K-102), T24 öz denetiminde kısa kontrol |
| MT-23 | Gerçek yapay zekâ videosu | gerçek | 1 (D-012 yolda düzeltildi) | Geçti |
| MT-24 | Gerçek trend raporu | gerçek | 2 (D-013) | Geçti |
| MT-25 | Gerçek yayın: YouTube Shorts + Instagram Reels | gerçek | 1 (K-122 uyarlaması, D-014) | Geçti |

Gerçek yayın kanıtları: https://youtube.com/shorts/FD7C1v8JYdQ · https://www.instagram.com/reel/DhRHLYWiYo3/

MT-25 adım 7 (hesap kaldırma) kullanıcı isteğiyle gerçek hesaplarda yürütülmedi; bu davranış API testlerinde ve MT-07/MT-19'da sandbox hesabıyla sınanmıştır (K-124).

## 7. Hatalar (v2.0 dönemi)

Hepsi `07_Defect_Management/Defect_Log.md`'de; her biri regresyon testiyle düzeltildi.

| ID | Kaynak | Gereksinim | Önem | Özet | Durum |
|---|---|---|---|---|---|
| D-010 | MT-16 | C-07 | Orta | `TEST_MODE=true tools/dev.sh` test modunu açmıyordu (`.env` komut satırını eziyordu) | Doğrulandı |
| D-011 | 🔍 T22.8 | FR-08, FR-07 | Orta | Video yeniden oluşturulunca oynatıcı tarayıcı önbelleğinden eski videoyu gösteriyordu | Düzeltildi (MT'de yeniden denendi) |
| D-012 | MT-23 | FR-21 | Düşük | Gerçekleşen maliyet hiçbir ekranda görünmüyordu | Düzeltildi (MT'de yeniden denendi) |
| D-013 | MT-24 | FR-23, NFR-05 | Yüksek | Gemini bağlantıyı yanıtsız kapatınca yeniden deneme yapılmıyor, rapor başarısız oluyordu | Düzeltildi (MT'de yeniden denendi) |
| D-014 | MT-25 | FR-22, BR-07 | Düşük | `#Shorts` eklenirken kullanıcının son etiketi kesiliyordu | Düzeltildi |

**Açık hata:** yok.

Gözlem: v2.0 hatalarının dördü gerçek kullanımda (MT ve öz denetim) bulundu; özellikle D-013 (gerçek ağın bağlantı kopması) ve D-011 (tarayıcı önbelleği) sahte servislerle yazılmış otomatik testlerin göremeyeceği türdendi. Her biri bulunduktan sonra önce yeniden üreten otomatik test yazıldı, sonra düzeltildi.

## 8. Ertelenen etkinlikler ve riskler

| Etkinlik | Karar | Gerekçe / telafi |
|---|---|---|
| MT-20, MT-21, MT-22 | K-102 | Süreyi kısaltmak için; her fazın 🔍 öz denetiminde tarayıcıda kısa kontrol yapıldı |
| T26.1 kapsamlı regresyon (v1.0 MT'lerinin yeniden yürütülmesi) | K-102 | Tam `tools/check.sh` (2.802 otomatik test) her görevde koştu; MT-19 yeni arayüzün ana akışını kapsadı |
| T26.2 sistematik performans (5 gerçek video) | K-102 | Maliyet; MT'lerdeki 4 gerçek render gözlemi §5'te |
| T26.3 kullanılabilirlik testi (NFR-07) | K-124 | Kullanıcı kararı: ürünün yalnızca ekibin bilgisayarında çalışması yeterli |
| TikTok yayını | K-121 | Kapsam dışı (kullanıcı kararı); arayüzde görünmez |

Kalan riskler: (1) Gerçek servislerin davranışı (kota, fiyat, API sürümü) değişebilir; adaptör katmanı (C-01) değişikliği tek dosyaya sınırlar. (2) Instagram yayını için uygulamanın `https` ile dışarıdan erişilebilir olması gerekir (ngrok veya sunucu). (3) Kullanılabilirlik gerçek kullanıcılarla ölçülmedi.
