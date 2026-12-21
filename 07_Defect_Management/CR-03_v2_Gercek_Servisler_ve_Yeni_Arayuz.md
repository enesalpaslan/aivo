# AIVO — Değişiklik Talebi CR-03: v2.0 — Yeni arayüz, gerçek yapay zekâ video hattı, gerçek sosyal medya yayını, trend ajanı

| Alan | Değer |
|---|---|
| CR ID | CR-03 |
| Başlık | v2.0: anlaşılır yeni arayüz; gerçek API'lerle video üretimi (video başına < 1 $); YouTube + Instagram + TikTok'a gerçek yayın; YouTube trend ajanı |
| Talep eden | Malik Enes Alpaslan (ürün sahibi / geliştirici) |
| Tarih | 21.12.2026 |
| Temel sürüm | `v1.0.0` etiketi (T17.7) — v2.0 işleri bu etiketten sonra başlar |
| Öncelik | Yüksek (ürün yönü değişikliği) |
| Karar kaydı | `03_Application/DECISIONS.md` K-79 … K-84 |
| Durum | Onaylandı · Planlandı (`GELISTIRME.md` Faz 20–26) |

## 1. Gerekçe

Kullanıcı (ürün sahibi) v1.0'ı denedikten sonra şunları istedi (21.12.2026):

1. **Arayüz:** "Arayüz çok kötü… hiç bilmeyen biri bu seçenekleri tam olarak anlamlandıramaz." Seçeneklerin adları ve arayüz baştan tasarlanmalı.
2. **Gerçek sosyal medya bağlantısı:** sandbox yerine gerçek YouTube, Instagram ve TikTok hesaplarına yayın; üç platform birlikte.
3. **Her şey API ile:** mock görsel/ses yerine gerçek yapay zekâ; "güzel çıktılar". Bütçe: **video başına 1 doların altında**, güvenilir tek sağlayıcı ("güvenli bir yer").
4. **Trend ajanı:** marka tanımlandıktan sonra ajanlar markanın temasına uygun, sosyal medyada en popüler videoları bulsun; yapay zekâ bu videolara bakarak benzer konularda video üretsin. Kaynak: yalnızca YouTube (resmi ve ücretsiz API; kazıyıcı yok).
5. **API anahtarı girişi sona bırakılır:** kod anahtarsız geliştirilir ve test edilir; anahtar isteyen gerçek uçtan uca testler son faza toplanır.

## 2. Değişiklik özeti

| # | Değişiklik | Faz |
|---|---|---|
| 1 | v1.0 etiketlenir; SRS v2.0 hazırlanır (yeni FR/NFR/BR, değişen C-01/K-02 kapsamı) | 17, 20 |
| 2 | Arayüz yenileme: sade Türkçe terimler sözlüğü, yeni görsel tasarım sistemi, yeniden düzenlenmiş menü, adım adım "Yeni video" sihirbazı, ilk kurulum rehberi, boş ekran yönlendirmeleri, alan açıklamaları | 21 |
| 3 | Gerçek video hattı (tek sağlayıcı Google): Gemini (senaryo/metin), Gemini TTS (ses), Google görsel modeli (sahne görselleri, Pixabay'in yerine), Veo (kısa açılış klibi), FFmpeg (hareket, geçiş, altyazı, müzik yok) | 22 |
| 4 | Maliyet koruması: render öncesi maliyet tahmini, video başına üst sınır (varsayılan 1,00 $), her render'ın gerçekleşen maliyet kaydı | 22 |
| 5 | Gerçek yayıncılar: YouTube Data API v3, Instagram Graph API (Reels), TikTok Content Posting API; gerçek OAuth, belirteç yenileme, platform hata kodu eşlemesi | 23 |
| 6 | Trend ajanı: YouTube Data API ile markaya uygun popüler Shorts araması, Gemini ile video analizi (YouTube bağlantısından), markaya uyarlanmış fikir üretimi, fikirden tek tıkla video veya seri konusu | 24 |
| 7 | Anahtar ve hesap kurulumları ([KULLANICI]) + gerçek uçtan uca kabul testleri | 25 |
| 8 | v2.0 QA: regresyon, test raporu, sürüm | 26 |

## 3. Etki analizi

| Alan | Etkilenen |
|---|---|
| Gereksinimler | SRS v2.0 gerekir: yeni FR'ler (trend ajanı, maliyet tahmini/sınırı, gerçek platform bağlantısı), değişen NFR (render süresi gerçek servislerle yeniden ölçülür), yeni BR'ler (maliyet sınırı, trend fikri → konu). v1.1 metni taban çizgisi olarak kalır; v2.0 ayrı dosyadır (`01_Requirements/src/SRS_v2.0.md`). |
| Arayüz | Tüm sayfaların metinleri ve düzeni; frontend testlerindeki metin eşleşmeleri güncellenir. İş kuralları ve API değişmez (Faz 21). |
| Adaptörler | Yeni gerçek adaptörler `app/adapters/real/` altında; Protocol'ler korunur, gerekirse genişletilir (ör. `VideoClipProvider`). Mock'lar **yalnızca otomatik testler ve anahtarsız deneme modu** için kalır. |
| Veri modeli | Yeni tablolar: maliyet kaydı, trend raporu/video/fikir; sosyal hesapta yenileme belirteci ve süre alanları. Alembic göçleri. |
| Testler | Testler ağa çıkmaz (CLAUDE.md §7): tüm gerçek adaptörler sahte HTTP istemcisiyle test edilir. Mevcut testler regresyon olarak koşar. |
| Güvenlik | Anahtarlar yalnızca `.env`'de; OAuth belirteçleri AES-GCM şifreli (mevcut `TokenCipher`). Yalnızca `https` dış istek. Loglarda anahtar/belirteç yok. |
| Maliyet | Hedef video başına < 1 $ (K-81). Fiyatlar T22.1'de Google'ın resmi sayfasından doğrulanır. |
| Platform kısıtları (riskler) | YouTube: doğrulanmamış Google Cloud projesinden yüklenen videolar Google denetimi bitene kadar "gizli" kalır. TikTok: denetimden (audit) geçmemiş uygulama yalnızca "yalnızca ben" görünürlüğünde paylaşabilir. Instagram: yalnızca İşletme/İçerik Üreticisi hesabı + Meta geliştirici uygulaması; herkese açık kullanım için Meta uygulama incelemesi. OAuth dönüş adresi için bazı platformlar `https` ister (gerekirse yerel tünel, T23.1'de karar). Bu onaylar kullanıcının işidir ([KULLANICI], Faz 25). |

## 4. Doğrulama

- Her görevde `tools/check.sh` yeşil.
- Anahtarsız 🧪 tarayıcı testleri (arayüz, akışlar) fazların sonunda Claude tarafından yürütülür.
- Anahtar isteyen 🧪 testler (gerçek video, gerçek yayın, trend raporu) Faz 25'te, kullanıcı anahtarları girdikten sonra.

## 5. Onay

| Rol | Ad | Karar | Tarih |
|---|---|---|---|
| Ürün sahibi / Geliştirici | Malik Enes Alpaslan | Onaylandı ("Önce v1.0 etiketle", "Üçü birlikte", trend için "Yalnızca YouTube", "video başı 1 doların altında… direkt api bağlayalım", "API key koyma işini biraz geçe bırak") | 21.12.2026 |
| Geliştirici/QA | tigergetir | | |
