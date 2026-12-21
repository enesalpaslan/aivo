# AIVO — Arayüz Terimler Sözlüğü ve Bilgi Mimarisi (v2.0)

Bu belge, kullanıcıya görünen **her** metnin dayandığı kaynaktır (SRS v2.0 NFR-11, FR-25(c); karar K-87). Kodda, API'de ve SRS'te teknik adlar (proje, render, seri…) aynen kalır; arayüzde yalnızca bu sözlükteki karşılıklar görünür. Yeni bir ekran veya metin yazılırken önce buraya bakılır; sözlükte olmayan bir kavram gerekiyorsa önce buraya eklenir.

## 1. Yazım ilkeleri

1. **Kime yazıyoruz:** Teknik bilgisi olmayan bir kafe, butik veya kuaför sahibi. Her ekranı 5 saniyede anlamalı.
2. **Hitap "sen"**: kısa, sıcak ve doğrudan ("Markanı tanıt", "İlk videonu oluştur"). Hata mesajları da "sen" ile.
3. **Eylem bildiren düğmeler:** Düğme ne yapacağını söyler ("Videoyu oluştur", "Paylaşımı zamanla"); "Tamam", "Gönder", "İşle" gibi belirsiz düğme yok.
4. **Cümle düzeni:** Başlıklar ve düğmeler yalnızca ilk harf büyük ("Yeni video", "Bağlı hesaplar").
5. **Ham değer yok:** `DRAFT`, `SCHEDULED`, hata kodları, İngilizce teknik kelimeler (render, slot, CTA, hashtag kuyruğu, token…) ekranda görünmez.
6. **Her kurallı alanın altında kısa açıklama:** kuralı ve bir örneği söyler ("En az 10 karakter. Örnek: Kışın sıcak çikolata kampanyası").
7. **Boş ekran bir sonraki adımı söyler:** "Henüz videon yok. İlk videonu 2 dakikada oluştur." + düğme.
8. **Sayılar insan diliyle:** "Bu ay 3 video oluşturdun, 7 hakkın kaldı"; süreler "30 saniye"; tarihler "28 Aralık Pazartesi, 18:00".

## 2. Terimler

| Teknik terim (kod/SRS) | Arayüzde | Not / örnek |
|---|---|---|
| Pano | **Ana sayfa** | |
| Proje (VideoProject) | **Video** | "Videolarım", "Yeni video" |
| Konu (proje konusu) | **Video ne hakkında?** | Alan etiketi; açıklama: "Örnek: Kışın sıcak çikolata kampanyası" |
| Hedef platformlar | **Nerede paylaşılacak?** | YouTube Shorts, TikTok, Instagram Reels (marka adları aynen) |
| Dil | **Video dili** | Türkçe / İngilizce |
| Ses (TR_FEMALE…) | **Seslendiren** | "Kadın sesi (Türkçe)", "Erkek sesi (Türkçe)" |
| Görsel stil | **Görüntü tarzı** | REALISTIC → "Gerçekçi fotoğraf", ILLUSTRATION → "Çizim", MINIMAL → "Sade ve modern" |
| Hedef süre | **Video uzunluğu** | "30 saniye"; açıklama seçilen platformlara göre aralığı söyler |
| Senaryo | **Video metni** | "Yapay zekâ yazsın" / "Kendim yazacağım" |
| Senaryo başlığı | **Video başlığı** | |
| Sahne | **Sahne** | "Sahne 1" |
| Anlatım (narration) | **Seslendirme metni** | |
| Görsel tanımı | **Ekranda ne görünsün?** | |
| Render / render işi | **Videoyu oluştur** (eylem), **Video hazırlanıyor** (durum) | "Render" kelimesi hiç geçmez |
| Kota | **Video hakkı** | "Bu ay 7 video hakkın kaldı (10'dan)" |
| Maliyet tahmini | **Tahmini maliyet** | "Bu video yaklaşık 0,48 $ tutacak" (yalnızca gerçek modda) |
| Açılış klibi | **Hareketli açılış** | "İlk 6 saniye yapay zekâ videosu" |
| Açıklama (caption) | **Paylaşım yazısı** | |
| Hashtag | **Etiketler** | Alan içinde `#` ile; açıklama "En fazla 30 etiket" |
| Yayın metni | **Paylaşım yazısı** | Yazı + etiketlerin toplamı; uzunluk sayacı bunu sayar |
| Planlı yayın (ScheduledPost) | **Paylaşım** / **zamanlanmış paylaşım** | "Paylaşımlar" sayfası |
| Yayın zamanı | **Paylaşım zamanı** | |
| Yeniden zamanla | **Zamanı değiştir** | |
| Yayın denemesi | **Paylaşım denemesi** | Ayrıntı sayfasında "Denemeler" |
| Sosyal hesap | **Bağlı hesap** | "Bağlı hesaplar" sayfası; düğme "YouTube hesabını bağla" |
| Bağlantıyı kaldır | **Bağlantıyı kaldır** | |
| Marka profili | **Markam** | |
| İşletme adı | **İşletmenin adı** | |
| Sektör | **Ne iş yapıyorsun?** | Liste: Kafe ve restoran (FOOD_BEVERAGE), Mağaza ve butik (RETAIL), Güzellik ve bakım, Sağlık ve spor, Emlak, Eğitim, Hizmet, Diğer |
| Hedef kitle | **Müşterilerin kim?** | Örnek: "Kahve seven üniversite öğrencileri ve genç çalışanlar" |
| Ton | **Nasıl konuşalım?** | INFORMATIVE → "Bilgilendirici", ENTERTAINING → "Eğlenceli", PERSUASIVE → "İkna edici", FRIENDLY → "Samimi"; her birinin altında örnek cümle |
| Kapanış çağrısı (CTA) | **Videonun sonundaki çağrı** | Örnek: "Siparişler için profildeki linke tıkla" |
| Yasaklı kelime | **Asla kullanılmasın** | "Videolarında ve yazılarında geçmesini istemediğin kelimeler" |
| İçerik serisi (Seri) | **Otomatik plan** | "Otomatik planlar"; tanım: "Belirlediğin günlerde kendiliğinden video üretip paylaşır" |
| Seri adı | **Planın adı** | |
| İçerik başlığı (pillar) | **Planın konusu** | Örnek: "Evde kahve demleme ipuçları" |
| Takvim (günler + saat) | **Paylaşım günleri** ve **saati** | "Her Pazartesi ve Perşembe, 18:00" |
| Konu kuyruğu | **Sıradaki konular** | |
| AI konu önerisi | **Konu öner** | |
| Slot | **Paylaşım zamanı** | |
| Seri çalıştırması | **Otomatik üretim** | Geçmiş tablosu: "Geçmiş" |
| Onay modu | **Paylaşmadan önce** | MANUAL_APPROVAL → "Bana göster, ben onaylayayım"; AUTO_PUBLISH → "Kontrol etmeden paylaş" |
| Onay bekleyenler | **Kontrol bekleyenler** | |
| Onayla / Reddet | **Onayla** / **Paylaşma** | Reddetme onay penceresiyle |
| Aktifleştir / Duraklat / Durdur (seri) | **Başlat** / **Beklet** / **Sonlandır** | Sonlandırma geri alınamaz uyarısıyla |
| Trend raporu | **Trend taraması** | "Fikirler" sayfası; düğme "Trendleri tara" |
| Trend videosu | **Popüler video** | "Bu fikrin ilham aldığı videolar" |
| Trend fikri | **Video fikri** | |
| Kanca | **Açılış cümlesi** | "İlk 3 saniyede dikkat çeken cümle" |
| Çalışma modu DENEME | **Deneme modu** | Şerit: "Deneme modundasın: videolar örnek görsellerle hazırlanır ve gerçek hesaplarda paylaşılmaz." |
| Bildirim | **Bildirim** | Üst çubukta zil simgesi + sayı |
| Plan (Free/Pro) | **Ücretsiz** / **Pro** | |
| Test modu (C-07) | **Test araçları** | Yalnızca test modunda, "Test araçları" başlıklı kutu |

## 3. Durum metinleri

| Varlık | Kod | Arayüzde | Renk |
|---|---|---|---|
| Video | DRAFT | Metin bekliyor | gri |
| | SCRIPT_READY | Metin hazır | mavi |
| | RENDERING | Video hazırlanıyor | mavi (animasyonlu) |
| | RENDERED | Video hazır | yeşil |
| | RENDER_FAILED | Oluşturulamadı | kırmızı |
| Paylaşım | PENDING_APPROVAL | Kontrolünü bekliyor | turuncu |
| | SCHEDULED | Zamanlandı | mavi |
| | RETRY_WAIT | Tekrar denenecek | turuncu |
| | PUBLISHING | Paylaşılıyor | mavi (animasyonlu) |
| | PUBLISHED | Paylaşıldı | yeşil |
| | FAILED | Paylaşılamadı | kırmızı |
| | CANCELLED | İptal edildi | gri |
| | REJECTED | Paylaşılmadı | gri |
| | EXPIRED | Kontrol süresi geçti | gri |
| Otomatik plan | ACTIVE | Çalışıyor | yeşil |
| | PAUSED | Beklemede | turuncu |
| | STOPPED | Sonlandırıldı | gri |
| Konu | QUEUED | Sırada | gri |
| | IN_PROGRESS | Hazırlanıyor | mavi |
| | PUBLISHED | Paylaşıldı | yeşil |
| Otomatik üretim | RUNNING | Üretiliyor | mavi |
| | COMPLETED | Tamamlandı | yeşil |
| | SKIPPED | Atlandı | turuncu (nedeniyle) |
| Bağlı hesap | ACTIVE | Bağlı | yeşil |
| | EXPIRED | Yeniden bağlanmalı | turuncu |
| Trend taraması | QUEUED / RUNNING | Taranıyor | mavi |
| | COMPLETED | Hazır | yeşil |
| | FAILED | Tamamlanamadı | kırmızı |

Renk tek başına anlam taşımaz; her durumda metin de vardır (erişilebilirlik).

## 4. Bilgi mimarisi

### 4.1. İşletme menüsü (soldaki yan menü; mobilde alt menü + "Daha fazla")

| Sıra | Menü | Adres | İçerik |
|---|---|---|---|
| 1 | Ana sayfa | `/` | İlk kurulum rehberi (FR-25), kontrol bekleyenler, yaklaşan paylaşımlar, son videolar, video hakkı |
| 2 | Videolarım | `/videolar` | Liste + "Yeni video"; ayrıntı `/videolar/:id` |
| 3 | Fikirler | `/fikirler` | Trend taraması (Faz 24'te açılır) |
| 4 | Otomatik planlar | `/otomatik-planlar` | Liste, yeni plan, ayrıntı (sıradaki konular, geçmiş) |
| 5 | Paylaşımlar | `/paylasimlar` | Takvim + liste; "Kontrol bekleyenler" sekmesi; ayrıntı `/paylasimlar/:id` |
| 6 | Bağlı hesaplar | `/hesaplar` | YouTube, TikTok, Instagram kartları |
| 7 | Markam | `/markam` | Marka bilgileri |

Üst çubuk: logo, bildirim zili (`/bildirimler`), kullanıcı menüsü (e-posta, "Çıkış yap"). DENEME modunda üst çubuğun altında kalıcı şerit.

**Kural:** Bir özellik bitmeden menüde görünmez (CLAUDE.md §4.1). "Fikirler" Faz 24'e kadar menüde yoktur.

**Eski adresler:** `/projeler…`, `/seriler…`, `/yayinlar…`, `/onay-bekleyenler…`, `/sosyal-hesaplar…`, `/marka-profili` yeni karşılıklarına yönlenir (yer imleri ve bildirim bağlantıları kırılmasın). OAuth dönüş adresi `/sosyal-hesaplar/geri-donus` platform kayıtlarında kullanıldığı için aynen çalışmaya devam eder.

### 4.2. Yönetici menüsü

| Menü | Adres |
|---|---|
| Hesaplar | `/yonetim` |

### 4.3. Ana akışlar

1. **İlk kez gelen:** Kayıt → Ana sayfa (rehber: Markanı tanıt → Hesabını bağla → İlk videonu oluştur).
2. **Tek video:** Yeni video → (1) Video ne hakkında → (2) Video metni → (3) Videoyu oluştur → (4) İzle → (5) Paylaşım yazısı → (6) Paylaş / zamanla. Adımlar üstte numaralı göstergeyle.
3. **Otomatik plan:** Yeni plan → günler/saat, hesap, ayarlar → sıradaki konular (yaz veya "Konu öner") → Başlat.
4. **Kontrol:** Bildirim / Ana sayfa kartı → videoyu izle → Onayla veya Paylaşma.
5. **Fikirden video (Faz 24):** Fikirler → Trendleri tara → fikir kartı → "Bu fikirle video oluştur" veya "Otomatik plana ekle".
