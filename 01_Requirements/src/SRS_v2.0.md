# Software Requirements Specification (SRS)

<div class="subtitle">AIVO — Sosyal Medya Platformları İçin AI Video Otomasyonu (İşletme sürümü)</div>

<div class="meta" markdown="1">

| Alan | Değer |
|---|---|
| Doküman ID | AIVO-SRS |
| Sürüm | 2.0 (CR-03) |
| Tarih | 21.12.2026 |
| Durum | Onaylandı (CR-03, ürün sahibi 21.12.2026) — v2.0 geliştirmesine esas sürüm. v1.1 metni `SRS.md`'de taban çizgisi olarak korunur. |
| Hazırlayan | İşveren (Product Owner) ekibi — [Öğrenci 1], [Öğrenci 2] |
| Esas alınan standart | ISO/IEC/IEEE 29148 (uyarlanmış), ürün kalitesi için ISO/IEC 25010 |
| İlgili dokümanlar | Project Vision v1.1, User Stories v1.1, Use Case Specs v1.1, Requirements Review v1.1, CR-03 (`07_Defect_Management/CR-03_v2_Gercek_Servisler_ve_Yeni_Arayuz.md`), Arayüz terimler sözlüğü (`03_Application/UI_GLOSSARY.md`) |

</div>

**Revizyon geçmişi**

| Sürüm | Tarih | Açıklama | Hazırlayan |
|---|---|---|---|
| 0.1 | 05.12.2026 | İlk taslak (Review_Evidence/SRS_v0.1.pdf) | İşveren ekibi |
| 1.0 | 05.12.2026 | İnceleme turu 1 bulguları RR-01…RR-22 düzeltildi (Review_Evidence/SRS_v1.0.pdf) | İşveren ekibi |
| 1.1-taslak | 06.12.2026 | Ürün KOBİ'lere özel konumlandırıldı: marka profili, içerik serisi, konu kuyruğu, otomatik seri üretimi, video onayı, ses/görsel stil seçimi, kendi senaryosunu girme eklendi (Review_Evidence/SRS_v1.1_taslak.pdf) | İşveren ekibi |
| 1.1 | 06.12.2026 | İnceleme turu 2 bulguları RR-25…RR-35 düzeltildi (Ek A) | İşveren ekibi |
| 2.0 | 21.12.2026 | CR-03: gerçek yapay zekâ video hattı ve maliyet sınırı, gerçek platform yayını, YouTube trend ajanı, yeni arayüz ve deneme modu (Ek A.4) | Ürün sahibi + geliştirici ekip |

[TOC]

## 1. Giriş

### 1.1. Amaç

Bu doküman AIVO sisteminin fonksiyonel ve fonksiyonel olmayan gereksinimlerini, iş kurallarını ve sistem arabirimlerini tanımlar. Hedef okuyucular geliştirici/QA ekibi, bağımsız kabul ekibi ve ders sorumlusudur. Her gereksinim benzersiz bir ID, öncelik, doğrulama yöntemi ve kaynak (iş hedefi / user story) taşır; test tasarımına doğrudan girdi olacak biçimde ölçülebilir ve tek anlamlı yazılmıştır.

### 1.2. Kapsam

AIVO, küçük ve orta ölçekli işletmelerin (KOBİ) markalarına uygun kısa videoları düzenli olarak üretip sosyal medyada yayınlamasını sağlayan bir web uygulamasıdır. İşletme bir kez marka profilini tanımlar; ardından tek seferlik video projeleri oluşturabilir veya bir içerik serisi tanımlayarak sistemin belirlediği günlerde ve saatlerde konu kuyruğundan otomatik video üretmesini ve (isteğe bağlı onaydan sonra) YouTube Shorts, TikTok ve Instagram Reels hesaplarına yayınlamasını sağlar.

**v2.0 ile gelenler (CR-03):** Video üretimi gerçek yapay zekâ servisleriyle yapılır (senaryo, seslendirme, sahne görselleri, kısa açılış klibi) ve video başına maliyet bir üst sınırla korunur. Bağlanan YouTube, TikTok ve Instagram hesaplarına gerçek yayın yapılır. İşletme, markasına uygun ve YouTube'da son dönemde popüler olan kısa videolardan yapay zekânın çıkardığı **trend fikirlerini** görebilir ve bir fikirden tek adımda video üretebilir veya fikri bir serinin konu kuyruğuna ekleyebilir. Arayüz, teknik bilgisi olmayan bir işletme sahibinin yardımsız kullanabileceği sade bir dille yeniden tasarlanır.

Kapsam ve kapsam dışı özellikler Project Vision Bölüm 7'de verilmiştir. Ayrıca şunlar v2.0 kapsamı dışındadır: parola sıfırlama, anında (zamanlamasız) yayın, iki aşamalı kimlik doğrulama, bir hesapta birden fazla marka, ekip üyeleri ve rol bazlı onay zinciri, kullanıcının kendi yapay zekâ API anahtarını girmesi (ertelendi, CR-01/K-03), TikTok ve Instagram'dan trend toplama (resmî API yok; platform kurallarına aykırı veri kazıma yapılmaz), arka plan müziği.

### 1.3. Tanımlar ve kısaltmalar

| Terim | Tanım |
|---|---|
| İşletme hesabı | Bir işletmeyi temsil eden kullanıcı hesabı; tek bir marka profiline sahiptir. |
| Marka profili | İşletme adı, sektör, hedef kitle, ton, kapanış çağrısı ve yasaklı kelimelerden oluşan; tüm AI üretimlerinde kullanılan kayıt. |
| Kapanış çağrısı (CTA) | Videonun sonunda ekranda gösterilen eylem çağrısı metni (ör. "Siparişler için profildeki linke tıklayın"). |
| Yasaklı kelime | Marka profilinde tanımlı, hiçbir senaryo veya açıklamada geçmemesi gereken kelime. |
| Proje (Video Projesi) | Bir konudan üretilen senaryo, video ve açıklamaları bir arada tutan kayıt. Elle veya bir seri tarafından oluşturulur. |
| Senaryo | Başlık ve sahnelerden oluşan video metni; AI tarafından üretilir veya kullanıcı tarafından girilir. |
| Sahne | Senaryonun bir anlatım metni ve bir görsel tanımı içeren birimi. |
| Render / Render işi | Senaryodan seslendirme, görsel ve altyazı birleştirilerek video dosyasının üretilmesi; her başlatma bir RenderJob kaydıdır. |
| Sosyal hesap | İşletmenin AIVO'ya bağladığı platform hesabı (durum: ACTIVE veya EXPIRED). |
| İçerik serisi (Seri) | Bir içerik başlığı, bir sosyal hesap ve haftalık paylaşım takviminden oluşan; konu kuyruğundaki konulardan otomatik video üreten tanım. |
| İçerik başlığı | Serinin konusunu çerçeveleyen ifade (ör. "Kahve demleme ipuçları"). |
| Konu kuyruğu | Bir serinin sırayla işleyeceği konuların listesi. |
| Slot | Serinin takviminden türeyen tek bir paylaşım zamanı (ör. 08.12.2026 Salı 18:00). |
| Seri çalıştırması | Bir slot için yürütülen otomatik üretim kaydı (SeriesRun). |
| Onay modu | Seri videolarının yayından önce kullanıcı onayı bekleyip beklemeyeceği: MANUAL_APPROVAL veya AUTO_PUBLISH. |
| Planlı yayın | Bir projenin videosunun belirli bir sosyal hesaba belirli bir zamanda yayınlanması kaydı (ScheduledPost). |
| Aktif yayın | Durumu PENDING_APPROVAL, SCHEDULED, RETRY_WAIT veya PUBLISHING olan planlı yayın. |
| Yayın metni | Platforma gönderilen metin: açıklama + (varsa) bir boşluk + boşlukla ayrılmış hashtag'ler. |
| Platform profili | Bir platform için sistemde tanımlı süre, yayın metni uzunluğu ve hashtag sınırları (Bölüm 5.2). |
| Adaptör | Harici bir servise erişimi soyutlayan bileşen; gerçek ve mock/sandbox uygulamaları vardır. |
| Çalışma modu | Sistemin harici servisleri nasıl kullandığı: **GERÇEK** (gerçek yapay zekâ ve platform servisleri) veya **DENEME** (mock/sandbox adaptörler; gerçek servis anahtarları tanımlı değilken ürünü denemek, otomatik testler ve UAT için). Mod yapılandırmayla belirlenir; çalışırken değişmez. |
| Açılış klibi | Videonun başına eklenen, yapay zekâ video modeliyle üretilmiş 4–8 saniyelik hareketli görüntü. |
| Maliyet tahmini | Render başlamadan önce, render planındaki harici servis kullanımından (görsel sayısı, klip saniyesi, seslendirme karakteri, metin üretimi) birim fiyatlarla hesaplanan ABD doları tutarı. |
| Gerçekleşen maliyet | Render sırasında harici servislere yapılan başarılı çağrıların birim fiyatlarla hesaplanan toplamı. |
| Trend raporu | Bir işletme için, marka profiline uygun popüler kısa videoların toplanıp analiz edildiği ve bunlardan video fikirleri üretildiği tek çalıştırma (TrendReport). |
| Trend videosu | Trend raporunda kaynak olarak kullanılan, YouTube'da yayınlanmış kısa video ve yapay zekâ analizinin sonucu (TrendVideo). |
| Trend fikri | Trend videolarından esinlenerek markaya uyarlanmış video önerisi: başlık, açılış cümlesi (kanca), sahne taslağı, kaynak videolar (TrendIdea). |
| Kanca | Videonun ilk 3 saniyesinde izleyicinin dikkatini çeken cümle veya görüntü. |
| Kota | Hesabın planına göre bir takvim ayında başlatabileceği render işi sayısı. |
| Sunucu zamanı | İsteğin veya işin sunucuda işlendiği andaki saat; tüm zaman kuralları buna göre değerlendirilir. |
| LLM / TTS | Büyük dil modeli / metinden konuşma sentezi. |
| MoSCoW | Must / Should / Could / Won't önceliklendirmesi. |

### 1.4. Referanslar

- AIVO Project Vision Document v1.1
- ISO/IEC/IEEE 29148:2018 — Requirements engineering
- ISO/IEC 25010:2023 — Product quality model
- VV Final Projesi Yönergesi, 2026–2027 Güz

### 1.5. Gereksinim yazım kuralları

- **ID:** `FR-xx` fonksiyonel, `NFR-xx` fonksiyonel olmayan gereksinim, `BR-xx` iş kuralı. ID'ler silinse bile yeniden kullanılmaz.
- **Öncelik:** Must (sürüm için zorunlu), Should (sürümde beklenir; eksikliği kabul kararında gerekçelendirilir), Could (zaman kalırsa). v1.1'den gelen öncelikler v2.0 için de geçerlidir.
- **v2.0 işaretleri:** v2.0'da eklenen veya değişen maddeler başlıkta **(v2.0)** ile işaretlidir; değişikliklerin tam listesi Ek A.4'tedir.
- **Doğrulama yöntemi:** T = Test, I = İnceleme (Inspection), A = Analiz, D = Gösterim (Demonstration).
- **Kaynak:** Gereksinimin dayandığı iş hedefi (BO, Project Vision 6.1) ve user story (US).
- Sayısal aralıklar aksi belirtilmedikçe **sınırlar dâhil** yorumlanır.

## 2. Genel tanım

### 2.1. Ürün perspektifi

AIVO bağımsız bir web uygulamasıdır. Harici yapay zekâ servisleri (metin, konuşma, görsel, video, video analizi), video arama servisi (YouTube Data API) ve sosyal medya platform API'leri adaptörler arkasından kullanılır; uzun süren işler (render, seri üretimi, yayın, trend raporu, belirteç yenileme) arka plan iş kuyruğunda yürütülür.

<figure>
<img src="diagrams/context.svg" alt="Sistem bağlam diyagramı">
<figcaption>Şekil 1 — AIVO sistem bağlam diyagramı</figcaption>
</figure>

### 2.2. Ürün işlevleri

1. Kayıt, giriş ve rol tabanlı yetkilendirme (FR-01…FR-03)
2. Marka profili (FR-15)
3. Sosyal medya hesabı bağlama (FR-04)
4. Video projesi oluşturma; AI ile veya elle senaryo; senaryo düzenleme (FR-05…FR-07)
5. Video render etme ve kota yönetimi (FR-08)
6. Açıklama ve hashtag üretimi (FR-09)
7. Elle yayın planlama, iptal ve yeniden zamanlama (FR-10, FR-11)
8. İçerik serisi, konu kuyruğu ve otomatik seri üretimi (FR-16…FR-18)
9. Video onayı (FR-19)
10. Otomatik yayınlama ve yeniden deneme (FR-12)
11. Durum takibi ve bildirimler (FR-13)
12. Sistem yöneticisi kullanıcı yönetimi (FR-14)
13. **(v2.0)** Gerçek yapay zekâ video hattı ve maliyet sınırı (FR-20, FR-21)
14. **(v2.0)** Gerçek platform bağlantısı, yayını ve belirteç yenileme (FR-22)
15. **(v2.0)** Trend raporu ve trend fikirlerinden üretim (FR-23, FR-24)
16. **(v2.0)** Çalışma modu göstergesi ve ilk kurulum rehberi (FR-25)

### 2.3. Kullanıcı sınıfları

| Sınıf | Açıklama | Yetkiler |
|---|---|---|
| İşletme Kullanıcısı (BUSINESS) | Kayıt olan her hesap bu roldedir ve bir işletmeyi temsil eder (ör. kafe, butik, güzellik salonu, emlak ofisi). Plan: Free (varsayılan) veya Pro. | Yalnızca kendi marka profili, projeleri, serileri, sosyal hesapları, yayınları ve bildirimleri üzerinde işlem. Yönetim işlemlerine erişemez. |
| Sistem Yöneticisi (ADMIN) | AIVO'yu işleten kişi. Kurulumda seed/komut ile oluşturulur; kayıt ekranından oluşturulamaz. | Yalnızca yönetim işlemleri (FR-14). İçerik üretim işlevlerini kullanmaz. |

### 2.4. Çalışma ortamı

Sunucu tarafı tek bir makinede çalışabilen bir web uygulaması, ilişkisel veritabanı ve dosya sistemi tabanlı medya deposundan oluşur. İstemci olarak Chrome ve Firefox'un güncel kararlı sürümleri desteklenir.

### 2.5. Tasarım ve uygulama kısıtları

- C-01 **(v2.0)**: Harici servisler (LLM, TTS, görsel, video klibi, video analizi, video arama, platform) adaptör arayüzü arkasında olmalıdır. Sistem GERÇEK modda gerçek servisleri, DENEME modunda mock/sandbox uygulamaları kullanır (Bölüm 1.3). Mock/sandbox adaptörler hata ve zaman aşımı enjeksiyonunu desteklemelidir. GERÇEK modda bir harici servis hatası mock çıktıyla **gizlenmemeli**, tanımlı hata koduyla bildirilmelidir. Otomatik testler gerçek servislere ağ isteği göndermemelidir.
- C-02: Gizli bilgiler (API anahtarları, şifreleme anahtarı, oturum imza anahtarı) kaynak kodda veya depoda bulunmamalı; ortam değişkenleriyle verilmelidir.
- C-03: Kaynak kod ve testler GitHub'da tutulmalıdır.
- C-04: Zamanlar veritabanında UTC saklanır; arayüzde, seri takviminde ve takvim ayı hesaplarında Europe/Istanbul saat dilimi kullanılır.
- C-05: Platform profili değerleri kod içine gömülmemeli, yapılandırmadan okunmalıdır.
- C-06: Zamana bağlı iş mantığı (zamanlayıcı, seri üretimi, kota ayı, onay süresi) testlerde sistem saatini değiştirmeden doğrulanabilmesi için enjekte edilebilir bir saat kaynağı kullanmalıdır.
- C-08 **(v2.0)**: GERÇEK modda servis erişim anahtarları ve platform uygulama kimlik bilgileri yalnızca sunucu yapılandırmasından (ortam değişkenleri) okunur (C-02); eksik bir anahtar varsa uygulama GERÇEK modda başlamamalı ve eksik değişkenin adını bildirmelidir.
- C-09 **(v2.0)**: Harici servislere yalnızca HTTPS üzerinden istek gönderilmelidir.
- C-07: Bağımsız kabul testinde (UAT) zamana bağlı senaryoların beklemeden yürütülebilmesi için uygulama, yalnızca yapılandırmayla açılan bir **test modu** sunmalıdır: (a) bir serinin bir sonraki slotu için çalıştırmayı hemen başlatma, (b) uygulama saatini ileri alma. Test modu kapalıyken bu uç noktalar 404 dönmeli (NFR-04) ve test modu varsayılan olarak kapalı olmalıdır.

### 2.6. Referans test ortamı

Performans ve zamanlama gereksinimleri (NFR-10 hariç) şu ortamda ölçülür: tek makine (en az 4 çekirdek, 8 GB RAM), uygulama, veritabanı ve iş kuyruğu aynı makinede, tüm harici servisler mock/sandbox adaptörde (gecikme enjeksiyonu kapalı). Test verisi: 50 işletme hesabı, 1.000 proje, 100 seri, 2.000 planlı yayın. Ölçüm aracı ve sürümü test raporunda belirtilir. NFR-10 (gerçek mod süre ve maliyeti) aynı makinede, GERÇEK modda ve gerçek servislerle ölçülür; ağ koşulları ve servis sürümleri test raporuna yazılır.

### 2.7. Varsayımlar ve bağımlılıklar

Project Vision Bölüm 9 geçerlidir. Ek olarak: Mock TTS adaptörü, sahne süresini anlatım metninin kelime sayısıyla orantılı ve deterministik üretir (öneri: kelime başına 0,4 sn); böylece video süresine bağlı kurallar tekrarlanabilir biçimde test edilebilir.

**(v2.0) Platform ve servis varsayımları:** (a) Platformlar, uygulama denetimi (YouTube API denetimi, TikTok uygulama denetimi, Meta uygulama incelemesi) tamamlanana kadar API ile yapılan paylaşımları kısıtlayabilir: YouTube'da yüklenen videolar gizli kalabilir, TikTok'ta yalnızca "yalnızca ben" görünürlüğü kullanılabilir. Sistem bu kısıtı hesap bilgisinde gösterir (FR-22(e)); denetim başvuruları ürün sahibinin sorumluluğundadır. (b) Instagram'a yayın yalnızca İşletme veya İçerik Üreticisi hesabıyla yapılabilir. (c) Harici servislerin fiyatları zamanla değişebilir; birim fiyatlar yapılandırmadır (BR-19) ve ürün sahibi tarafından güncel tutulur. (d) YouTube Data API günlük kotası trend raporu sayısını sınırlar (BR-21).

## 3. Fonksiyonel gereksinimler

### 3.1. Hesap ve marka

<div class="req" markdown="1">

| FR-01 | Kullanıcı kaydı |
|---|---|
| Açıklama | Sistem; e-posta ve parola ile yeni işletme hesabı oluşturmalıdır. (a) E-posta geçerli biçimde (`yerel@alan.uzantı`, en fazla 254 karakter) olmalı ve büyük/küçük harf duyarsız olarak sistemde benzersiz olmalıdır; aksi hâlde `VALIDATION_ERROR` veya `EMAIL_ALREADY_EXISTS` dönmelidir. (b) Parola BR-11'e uymalıdır. (c) Yeni hesabın rolü BUSINESS, planı Free, durumu ACTIVE olmalıdır. (d) Hatalı girdide kayıt oluşturulmamalı, hatalı alanlar yanıtta `fields` içinde belirtilmelidir. |
| Öncelik | Must |
| Doğrulama | T |
| İlgili kural | BR-11 |
| Kaynak | BO-05; US-01 |

</div>

<div class="req" markdown="1">

| FR-02 | Giriş, çıkış ve hesap kilitleme |
|---|---|
| Açıklama | (a) Sistem, doğru e-posta/parola ile girişte 60 dakika geçerli bir oturum belirteci üretmelidir. (b) Hatalı e-posta veya parolada, hesabın var olup olmadığını açığa çıkarmadan aynı `INVALID_CREDENTIALS` yanıtı dönmelidir. (c) Ardışık başarısız girişlerde BR-10 uygulanmalıdır. (d) Durumu SUSPENDED olan kullanıcı doğru parolayla giriş yapsa bile `ACCOUNT_SUSPENDED` dönmelidir. (e) Çıkış yapıldığında belirteç sunucu tarafında geçersiz kılınmalı; aynı belirteçle yapılan sonraki istekler 401 almalıdır. |
| Öncelik | Must |
| Doğrulama | T |
| İlgili kural | BR-10 |
| Kaynak | BO-05; US-02 |

</div>

<div class="req" markdown="1">

| FR-03 | Rol tabanlı yetkilendirme |
|---|---|
| Açıklama | Sistem, kayıt ve giriş dışındaki tüm işlemlerde geçerli oturum belirteci istemelidir. BUSINESS yalnızca kendi kaynakları üzerinde içerik işlemleri yapabilmeli, yönetim uç noktalarına erişememelidir. ADMIN yalnızca yönetim uç noktalarını kullanabilmelidir. Yanıt kodları NFR-04'te tanımlıdır. |
| Öncelik | Must |
| Doğrulama | T |
| Kaynak | BO-05; US-02, US-11 |

</div>

<div class="req" markdown="1">

| FR-15 | Marka profili |
|---|---|
| Açıklama | (a) Sistem, her işletme hesabının tek bir marka profili oluşturmasına ve güncellemesine izin vermelidir. Alanlar: işletme adı, sektör (Yiyecek-İçecek, Perakende, Güzellik-Bakım, Sağlık-Spor, Emlak, Eğitim, Hizmet, Diğer), hedef kitle, ton (INFORMATIVE, ENTERTAINING, PERSUASIVE, FRIENDLY), kapanış çağrısı (isteğe bağlı) ve yasaklı kelimeler (isteğe bağlı). Alanlar BR-12'ye uymalıdır. (b) Marka profili oluşturulmamış hesapta proje veya seri oluşturma isteği `BRAND_PROFILE_REQUIRED` ile reddedilmelidir. (c) Marka profili; senaryo, açıklama ve konu önerisi üretiminde AI adaptörüne bağlam olarak gönderilmeli ve BR-13 (yasaklı kelime) tüm senaryo ve açıklamalara uygulanmalıdır. (d) Profil güncellemesi yalnızca güncellemeden sonra yapılan üretim ve kayıt işlemlerini etkilemelidir; mevcut senaryo, video ve yayınlar değişmez (BR-13). |
| Öncelik | Must |
| Doğrulama | T |
| İlgili kural | BR-12, BR-13 |
| Kaynak | BO-06; US-12 |

</div>

### 3.2. Sosyal hesaplar

<div class="req" markdown="1">

| FR-04 | Sosyal medya hesabı bağlama ve kaldırma |
|---|---|
| Açıklama | (a) Sistem, BUSINESS kullanıcının YOUTUBE_SHORTS, TIKTOK veya INSTAGRAM_REELS platformundaki bir hesabı platform adaptörü üzerinden OAuth 2.0 yetkilendirme kodu akışıyla bağlamasına izin vermelidir; geri dönüşte `state` parametresi doğrulanmalı, uyuşmazlıkta bağlantı oluşturulmamalıdır. (b) Erişim belirteci şifreli (NFR-03), son geçerlilik zamanıyla birlikte saklanmalıdır. Son geçerlilik zamanı geçmiş hesabın durumu EXPIRED kabul edilmelidir. (c) Bir platform hesabı (platform + platform hesap kimliği) sistem genelinde yalnızca bir AIVO hesabına bağlı olabilir: hesap ACTIVE olarak bağlıysa `ACCOUNT_ALREADY_CONNECTED` dönmeli; aynı kullanıcıya EXPIRED olarak bağlıysa yeniden bağlama belirteci güncellemeli ve hesabı ACTIVE yapmalıdır. (d) Kullanıcı bağlı hesabı kaldırabilmelidir; kaldırılan hesaba ait aktif yayınlar (PUBLISHING hariç) CANCELLED olmalı, hesabı kullanan seriler PAUSED olmalı ve her biri için bildirim oluşturulmalıdır. |
| Öncelik | Must |
| Doğrulama | T |
| Kaynak | BO-02, BO-05; US-03 |

</div>

### 3.3. Video projesi ve üretim

<div class="req" markdown="1">

| FR-05 | Video projesi oluşturma |
|---|---|
| Açıklama | Sistem, marka profili olan BUSINESS kullanıcının şu girdilerle proje oluşturmasına izin vermelidir: konu metni (BR-01); 1–3 farklı hedef platform; dil (TR, EN); ses (TR_FEMALE, TR_MALE, EN_FEMALE, EN_MALE; BR-18); görsel stil (REALISTIC, ILLUSTRATION, MINIMAL); hedef süre (BR-02). Ton marka profilinden alınır. Geçerli istekte proje DRAFT durumunda kaydedilmeli, geçersiz istekte kayıt oluşturulmadan `VALIDATION_ERROR` dönmelidir. |
| Öncelik | Must |
| Doğrulama | T |
| İlgili kural | BR-01, BR-02, BR-18 |
| Kaynak | BO-01; US-04 |

</div>

<div class="req" markdown="1">

| FR-06 | Senaryo üretimi (AI) ve senaryo girişi (elle) |
|---|---|
| Açıklama | (a) Sistem, DRAFT veya SCRIPT_READY durumundaki proje için LLM adaptörüne konu, dil, hedef süre ve marka profilini göndererek senaryo üretmelidir; diğer durumlarda `PROJECT_STATE_INVALID` dönmelidir. (b) Geçerli senaryo: başlık 1–100 karakter; 3–8 sahne; her sahnede 1–300 karakter anlatım metni ve 1–200 karakter görsel tanımı; BR-13'e uygun. (c) Başarılı üretimde senaryo kaydedilmeli (SCRIPT_READY'de önceki senaryonun yerine geçer) ve proje SCRIPT_READY olmalıdır. (d) Adaptör 30 saniye içinde yanıt vermezse veya hata döndürürse `AI_SERVICE_UNAVAILABLE`; yanıt (b)'ye uymazsa `AI_INVALID_OUTPUT` dönmeli; her iki durumda proje durumu ve varsa önceki senaryo değişmemelidir. (e) Kullanıcı DRAFT veya SCRIPT_READY durumundaki projede AI yerine kendi senaryosunu girebilmelidir: başlık (1–100 karakter) ve kırpıldıktan sonra 50–1.600 karakterlik metin; metin boş satırlarla (yalnızca boşluk içeren satırlar dâhil; ardışık boş satırlar tek ayırıcı sayılır) paragraflara bölünür ve her paragraf baştaki/sondaki boşlukları kırpılarak bir sahne olur; her sahnenin görsel tanımı paragrafın ilk 200 karakteridir. Sonuç (b)'ye uymalıdır; uymazsa `VALIDATION_ERROR` veya `BRAND_WORD_VIOLATION` dönmelidir. |
| Öncelik | Must |
| Doğrulama | T |
| İlgili kural | BR-13 |
| Kaynak | BO-01, BO-06; US-04, US-12 |

</div>

<div class="req" markdown="1">

| FR-07 | Senaryo düzenleme |
|---|---|
| Açıklama | (a) Sistem, SCRIPT_READY, RENDERED veya RENDER_FAILED durumundaki projede başlığın ve sahnelerin (anlatım metni, görsel tanımı) düzenlenmesine, sahne eklenmesine ve silinmesine izin vermelidir; DRAFT ve RENDERING durumlarında `PROJECT_STATE_INVALID` dönmelidir. (b) Kaydedilen senaryo FR-06(b)'deki sınırlara uymalıdır; aksi hâlde `VALIDATION_ERROR` veya `BRAND_WORD_VIOLATION` dönmeli ve senaryo değişmemelidir. (c) RENDERED veya RENDER_FAILED durumundaki projede kaydedilen düzenleme projeyi SCRIPT_READY'ye döndürmeli; RENDERED projenin mevcut videosu geçersiz sayılmalıdır. (d) Aktif yayını olan projede düzenleme `PROJECT_HAS_ACTIVE_POSTS` ile reddedilmelidir. |
| Öncelik | Must |
| Doğrulama | T |
| İlgili kural | BR-13 |
| Kaynak | BO-01; US-05 |

</div>

<div class="req" markdown="1">

| FR-08 | Video render |
|---|---|
| Açıklama | (a) Sistem, SCRIPT_READY veya RENDER_FAILED durumundaki proje için önce BR-03 kota kontrolünü yapmalı; kota uygunsa bir render işi oluşturup proje durumunu RENDERING yapmalı ve işi arka planda yürütmelidir. Diğer durumlarda `PROJECT_STATE_INVALID` dönmelidir. (b) Render; her sahne için projenin sesiyle TTS seslendirme ve projenin görsel stiliyle görsel üretimini, sahne anlatımından videoya gömülü altyazıyı ve bunların sahne sırasıyla birleştirilmesini kapsar. Sahne süresi, o sahnenin seslendirme süresidir. (c) Marka profilinde kapanış çağrısı varsa son sahne boyunca ekranda metin olarak gösterilmelidir. (d) Çıktı: MP4 (H.264 video, AAC ses), 1080×1920, 30 fps. (e) Başarılı render sonunda proje RENDERED olmalı ve videonun gerçek süresi 0,1 sn hassasiyetle kaydedilmelidir. (f) Herhangi bir adımda hata oluşursa veya iş 10 dakikada tamamlanmazsa proje RENDER_FAILED olmalı ve hata nedeni kaydedilmelidir. |
| Öncelik | Must |
| Doğrulama | T |
| İlgili kural | BR-03 |
| Kaynak | BO-01, BO-04, BO-06; US-06, US-12 |

</div>

<div class="req" markdown="1">

| FR-09 | Açıklama ve hashtag üretimi |
|---|---|
| Açıklama | (a) Sistem, SCRIPT_READY veya RENDERED durumundaki projenin her hedef platformu için marka profilini kullanarak AI ile açıklama ve hashtag önerisi üretmelidir; AI hatasında `AI_SERVICE_UNAVAILABLE` dönmeli ve mevcut açıklamalar değişmemelidir. (b) Kullanıcı önerileri düzenleyip platform bazında kaydedebilmelidir; kaydedilen açıklama ve hashtag'ler BR-07 ve BR-13'e uymalı, aksi hâlde `CAPTION_INVALID` veya `BRAND_WORD_VIOLATION` dönmelidir. |
| Öncelik | Should |
| Doğrulama | T |
| İlgili kural | BR-07, BR-13 |
| Kaynak | BO-01, BO-03; US-07 |

</div>

### 3.4. Yayın

<div class="req" markdown="1">

| FR-10 | Elle yayın planlama |
|---|---|
| Açıklama | (a) Sistem, kullanıcının kendi projesinin videosunu kendi sosyal hesabına; proje, sosyal hesap, yayın zamanı (dakika hassasiyetinde, saniye bileşeni 0) ve isteğe bağlı açıklama/hashtag'lerle planlamasına izin vermelidir. (b) Açıklama/hashtag verilmezse FR-09'da o platform için kaydedilmiş olanlar kullanılmalıdır; hiçbiri yoksa açıklama boş kabul edilir. (c) İstek Bölüm 5.3'teki karar tablosuna göre değerlendirilmeli; kabul edilen istek SCHEDULED durumunda kaydedilmeli, reddedilen istek için ilgili hata kodu dönmeli ve kayıt oluşturulmamalıdır. |
| Öncelik | Must |
| Doğrulama | T |
| İlgili kural | BR-04, BR-05, BR-06, BR-07 |
| Kaynak | BO-02, BO-03; US-08 |

</div>

<div class="req" markdown="1">

| FR-11 | Planlı yayın iptali ve yeniden zamanlama |
|---|---|
| Açıklama | (a) Sistem, BR-08 sağlandığında yayının iptal edilmesine (durum CANCELLED) veya yeni bir zamana taşınmasına izin vermelidir. (b) Yeni zaman BR-05 ve BR-06'ya uymalıdır; BR-06 değerlendirmesinde yayının kendisi dikkate alınmaz. (c) Yayın SCHEDULED değilse `POST_STATE_INVALID`, BR-08 süresi geçmişse `CANCEL_WINDOW_CLOSED` dönmelidir. |
| Öncelik | Must |
| Doğrulama | T |
| İlgili kural | BR-05, BR-06, BR-08 |
| Kaynak | BO-02; US-09 |

</div>

<div class="req" markdown="1">

| FR-12 | Otomatik yayınlama ve yeniden deneme |
|---|---|
| Açıklama | (a) Zamanlayıcı en fazla 60 saniyede bir çalışmalı; zamanı gelmiş SCHEDULED yayınları ve bekleme süresi dolmuş RETRY_WAIT yayınlarını PUBLISHING yapıp platform adaptörüyle yüklemelidir. (b) Her deneme (deneme no, başlangıç zamanı, sonuç, hata kodu) kaydedilmelidir. (c) Başarılı yüklemede yayın PUBLISHED olmalı, platformun döndürdüğü gönderi kimliği ve URL'si kaydedilmelidir. (d) Hata durumunda BR-09 uygulanmalıdır. (e) Aynı yayın için eş zamanlı birden fazla yükleme denemesi başlatılmamalıdır. |
| Öncelik | Must |
| Doğrulama | T |
| İlgili kural | BR-09 |
| Kaynak | BO-03; US-10 |

</div>

### 3.5. İçerik serisi ve onay

<div class="req" markdown="1">

| FR-16 | İçerik serisi oluşturma ve yönetimi |
|---|---|
| Açıklama | (a) Sistem, marka profili olan kullanıcının şu alanlarla seri oluşturmasına izin vermelidir: seri adı, içerik başlığı, bir sosyal hesap, paylaşım günleri ve saati (BR-14), dil, ses (BR-18), görsel stil, hedef süre (BR-02; hedef platform sosyal hesabın platformudur) ve onay modu (varsayılan MANUAL_APPROVAL). Yeni seri PAUSED durumunda oluşturulmalıdır. (b) Kullanıcı seriyi aktifleştirebilmeli (ACTIVE), duraklatabilmeli (PAUSED) ve durdurabilmelidir (STOPPED). Aktifleştirme; kuyrukta en az 1 konu olmasını (`QUEUE_EMPTY`), sosyal hesabın ACTIVE olmasını (`ACCOUNT_NOT_AVAILABLE`), BR-14 seri limitini (`SERIES_LIMIT_EXCEEDED`) ve aynı sosyal hesabı kullanan diğer ACTIVE serilerle ortak bir günde paylaşım saatleri arasında en az 60 dakika olmasını (`SCHEDULE_CONFLICT`) gerektirir. Sistem tarafından duraklatılan (kuyruk boş, kota dolu, hesap kullanılamaz, plan düşürme, hesap askıya alma) seri koşul düzelse bile kendiliğinden ACTIVE olmaz; kullanıcı yeniden aktifleştirmelidir. (c) Seri ayarları yalnızca PAUSED durumunda değiştirilebilmelidir; aksi hâlde `SERIES_STATE_INVALID` dönmelidir. (d) Durdurulan seri yeniden aktifleştirilemez; durdurmada serinin PENDING_APPROVAL ve SCHEDULED yayınları CANCELLED olmalıdır. (e) Durum geçişleri Şekil 4'e uymalıdır. |
| Öncelik | Must |
| Doğrulama | T |
| İlgili kural | BR-02, BR-14, BR-18 |
| Kaynak | BO-03, BO-06; US-13 |

</div>

<div class="req" markdown="1">

| FR-17 | Konu kuyruğu ve AI konu önerisi |
|---|---|
| Açıklama | (a) Sistem, kullanıcının bir serinin konu kuyruğuna konu eklemesine, konu silmesine ve konuların sırasını değiştirmesine izin vermelidir; eklenen konular BR-15'e uymalıdır. (b) Kullanıcı istediğinde sistem, marka profili ve içerik başlığına göre AI ile 5 konu önerisi üretmelidir; kuyrukta bulunan veya BR-15'e göre tekrar sayılan konular öneri listesinde yer almamalıdır. Öneriler kullanıcı seçmeden kuyruğa eklenmemelidir. AI hatasında `AI_SERVICE_UNAVAILABLE` dönmelidir. |
| Öncelik | Must |
| Doğrulama | T |
| İlgili kural | BR-01, BR-15 |
| Kaynak | BO-03, BO-06; US-14 |

</div>

<div class="req" markdown="1">

| FR-18 | Otomatik seri üretimi |
|---|---|
| Açıklama | (a) Zamanlayıcı, ACTIVE her seri için her slotun BR-16'daki üretim zamanında o slot için bir seri çalıştırması başlatmalıdır; aynı seri ve slot için birden fazla çalıştırma başlatılmamalıdır. (b) Çalıştırma Bölüm 5.5'teki karar tablosuna göre değerlendirilmelidir. (c) Koşullar sağlanırsa sistem kuyruğun başındaki konuyu almalı; serinin ayarları ve marka profiliyle bir proje oluşturmalı, senaryo üretmeli (FR-06), render etmeli (FR-08), CaptionGenerator adaptörüyle açıklama ve hashtag üretmeli ve slot zamanı için bir yayın oluşturmalıdır. Açıklama üretimi başarısız olursa veya çıktı BR-07/BR-13'e uymazsa yayın metni olarak hashtag'siz senaryo başlığı kullanılmalıdır. Yayın, onay modu MANUAL_APPROVAL ise PENDING_APPROVAL, AUTO_PUBLISH ise SCHEDULED durumunda oluşturulmalı ve Bölüm 5.3'teki C4–C7 koşullarına uymalıdır. (d) Adımlardan biri başarısız olursa çalıştırma SKIPPED olmalı, neden kaydedilmeli, konu Bölüm 5.6'ya göre kuyruğun başına dönmeli ve bildirim oluşturulmalıdır; seri ACTIVE kalmalıdır. (e) Her çalıştırma (slot, konu, durum, neden, oluşan proje ve yayın) kaydedilmeli ve kullanıcıya listelenmelidir. |
| Öncelik | Must |
| Doğrulama | T |
| İlgili kural | BR-03, BR-06, BR-07, BR-13, BR-16 |
| Kaynak | BO-01, BO-03; US-15 |

</div>

<div class="req" markdown="1">

| FR-19 | Video onayı |
|---|---|
| Açıklama | (a) Sistem, PENDING_APPROVAL durumundaki yayının videosunu, senaryosunu ve yayın metnini önizletmeli; kullanıcının yayını onaylamasına (SCHEDULED) veya reddetmesine (REJECTED) izin vermelidir. (b) Onay/ret BR-17'deki süre içinde yapılmalıdır. Kontrol sırası: yayın EXPIRED ise veya sunucu zamanı planlanan zaman − 60 dakikayı geçmişse (yayın henüz EXPIRED olarak işaretlenmemiş olsa bile) `APPROVAL_WINDOW_CLOSED`; yayın bunun dışında PENDING_APPROVAL değilse `POST_STATE_INVALID` dönmelidir. (c) Sunucu zamanı planlanan zaman − 60 dakikayı geçtiğinde (sınır anında onay hâlâ kabul edilir) yayın, zamanlayıcının bir sonraki çalışmasında (en geç 60 sn içinde) EXPIRED olmalı ve POST_EXPIRED bildirimi oluşturulmalıdır. (d) Onay bekleyen her yayın için üretim tamamlandığında APPROVAL_REQUIRED bildirimi oluşturulmalıdır. |
| Öncelik | Must |
| Doğrulama | T |
| İlgili kural | BR-17 |
| Kaynak | BO-06; US-16 |

</div>

### 3.6. Takip ve yönetim

<div class="req" markdown="1">

| FR-13 | Durum takibi ve bildirimler |
|---|---|
| Açıklama | (a) Sistem, kullanıcının projelerini durum, hedef platform ve oluşturulma tarihi aralığına; yayınlarını durum, platform, seri ve planlanan zaman aralığına göre filtrelenebilir, en yeniden eskiye sıralı ve sayfa başına 20 kayıt olacak şekilde listelemelidir. (b) Şu olaylarda olaydan sonra en geç 1 dakika içinde uygulama içi bildirim oluşturulmalıdır: RENDER_SUCCEEDED, RENDER_FAILED, POST_PUBLISHED, POST_FAILED, POST_CANCELLED_BY_SYSTEM, APPROVAL_REQUIRED, POST_EXPIRED, SERIES_RUN_SKIPPED, SERIES_PAUSED_BY_SYSTEM. (c) Kullanıcı okunmamış bildirim sayısını görebilmeli ve bildirimleri okundu olarak işaretleyebilmelidir. |
| Öncelik | Should |
| Doğrulama | T |
| Kaynak | BO-02; US-06, US-10, US-15, US-16 |

</div>

<div class="req" markdown="1">

| FR-14 | Sistem yöneticisi kullanıcı yönetimi |
|---|---|
| Açıklama | (a) Sistem, ADMIN'in hesapları (e-posta, işletme adı, plan, durum, bu ayki kota kullanımı, aktif seri sayısı) durum filtresiyle listelemesine izin vermelidir. (b) ADMIN bir hesabı askıya alabilmeli (SUSPENDED) ve yeniden aktifleştirebilmelidir (ACTIVE). Askıya alınan kullanıcı giriş yapamamalı, mevcut belirteçleriyle yaptığı istekler `ACCOUNT_SUSPENDED` ile reddedilmeli; kullanıcının PENDING_APPROVAL, SCHEDULED ve RETRY_WAIT yayınları CANCELLED, ACTIVE serileri PAUSED olmalıdır. Yeniden aktifleştirme iptal edilen yayınları ve duraklatılan serileri geri getirmez. (c) ADMIN kendi hesabını askıya alamamalıdır (`CANNOT_SUSPEND_SELF`). (d) ADMIN hesabın planını Free/Pro olarak değiştirebilmeli; yeni kota bir sonraki render isteğinden itibaren geçerli olmalıdır. Plan düşürüldüğünde ACTIVE seri sayısı yeni planın limitini (BR-14) aşıyorsa hesabın tüm ACTIVE serileri PAUSED olmalı ve SERIES_PAUSED_BY_SYSTEM bildirimi oluşturulmalıdır. |
| Öncelik | Must |
| Doğrulama | T |
| Kaynak | BO-04, BO-05; US-11 |

</div>

### 3.7. Gerçek servisler ve trend fikirleri (v2.0)

<div class="req" markdown="1">

| FR-20 | Gerçek yapay zekâ video hattı (v2.0) |
|---|---|
| Açıklama | GERÇEK modda FR-08(b)'deki render şu adımlarla yapılmalıdır: (a) Her sahne için sahnenin görsel tanımı, projenin görsel stili ve marka profiline göre 9:16 en-boy oranında bir görsel üretilmeli ve 1080×1920'ye ölçeklenmelidir; görsel servisi içerik filtresi nedeniyle reddederse aynı sahne için bir kez sadeleştirilmiş tanımla yeniden denenmelidir. (b) Render planı açılış klibi içeriyorsa (FR-21(b)) ilk sahnenin görsel tanımından 4–8 saniyelik, 9:16 bir video klibi üretilmeli ve ilk sahnenin görselinin yerine kullanılmalıdır. (c) Görsellere yavaş yakınlaşma veya kaydırma hareketi uygulanmalı, sahneler arasında en fazla 0,5 saniyelik geçiş kullanılmalıdır. (d) FR-08(b)–(f)'deki seslendirme, altyazı, CTA, çıktı biçimi ve 10 dakika sınırı aynen geçerlidir. (e) Render sırasında proje yanıtında ilerleme yüzdesi (0–100) ve o anki adımın adı (senaryo görselleri, açılış klibi, seslendirme, birleştirme) bulunmalıdır. (f) Bir adımın harici servisi hata verirse veya geçersiz çıktı döndürürse render FR-08(f)'ye göre RENDER_FAILED olmalı, hata nedeni kaydedilmeli; DENEME moduna veya mock çıktıya düşülmemelidir (C-01). |
| Öncelik | Must |
| Doğrulama | T |
| İlgili kural | BR-19 |
| Kaynak | CR-03 (ürün sahibi: "her şeyi API ile… güzel çıktıları olsun"); BO-01 |

</div>

<div class="req" markdown="1">

| FR-21 | Maliyet tahmini ve video başı maliyet sınırı (v2.0) |
|---|---|
| Açıklama | (a) Sistem, SCRIPT_READY veya RENDER_FAILED durumundaki projenin proje detayında render planının maliyet tahminini (ABD doları, 2 ondalık) ve kalemlerini (görsel sayısı, klip saniyesi, seslendirme karakteri) göstermelidir. (b) Render planı varsayılan olarak 6 saniyelik bir açılış klibi içerir. Tahmin BR-19'daki sınırı aşarsa plan sırasıyla şöyle küçültülmelidir: klip 4 saniyeye indirilir; yine aşıyorsa klip çıkarılır. (c) Küçültülmüş plan da sınırı aşıyorsa render başlatılmamalı, kota kullanılmamalı ve `COST_LIMIT_EXCEEDED` dönmelidir. Kontrol FR-08(a)'daki kota kontrolünden önce yapılır. (d) Başarılı veya başarısız her render işinde tahmini ve gerçekleşen maliyet kaydedilmelidir. (e) DENEME modunda tahmin ve gerçekleşen maliyet 0 olarak gösterilir ve "Deneme modu" etiketi taşır. |
| Öncelik | Must |
| Doğrulama | T |
| İlgili kural | BR-19 |
| Kaynak | CR-03 (ürün sahibi: "video başı 1 doların altında"); BO-04 |

</div>

<div class="req" markdown="1">

| FR-22 | Gerçek platform bağlantısı, yayını ve belirteç yenileme (v2.0) |
|---|---|
| Açıklama | GERÇEK modda: (a) FR-04'teki bağlama, platformun gerçek OAuth 2.0 yetkilendirme akışıyla yapılmalı; platform yenileme belirteci veriyorsa o da şifreli (NFR-03) saklanmalıdır. (b) Belirteç BR-23'e göre süresi dolmadan yenilenmelidir; yenileme kalıcı hatayla başarısız olursa hesap EXPIRED olmalı ve "Hesabı yeniden bağlayın" bildirimi oluşturulmalıdır. (c) FR-12'deki yükleme, platformun resmi video yükleme API'siyle yapılmalı; yayın metni ve video platforma gönderilmeli, platform gönderi kimliği ve gönderi URL'si kaydedilmelidir. Platform hataları BR-09'a göre geçici/kalıcı sınıflandırılmalıdır. (d) YOUTUBE_SHORTS yüklemelerinde başlık senaryo başlığından (en fazla 100 karakter) alınmalı ve yayın metnine `#Shorts` yoksa eklenmelidir (BR-07 uzunluğu aşılmadan). (e) Platformun uygulamaya tanıdığı görünürlük kısıtı (ör. TikTok'ta yalnızca "yalnızca ben") hesap bilgisinde saklanmalı ve sosyal hesaplar ekranında, yayın planlama ekranında ve yayın detayında gösterilmelidir. (f) DENEME modunda sandbox davranışı (FR-04, FR-12) aynen geçerlidir. |
| Öncelik | Must |
| Doğrulama | T (gerçek platformlarla uçtan uca: D) |
| İlgili kural | BR-09, BR-23 |
| Kaynak | CR-03 (ürün sahibi: "sosyal medyaya bağlantı kesin sağlansın"); BO-02, BO-05; US-03, US-10 |

</div>

<div class="req" markdown="1">

| FR-23 | Trend raporu (v2.0) |
|---|---|
| Açıklama | (a) Marka profili olan BUSINESS kullanıcı bir trend raporu başlatabilmelidir (BR-21); rapor QUEUED durumunda oluşturulur ve arka planda yürütülür (durumlar: QUEUED → RUNNING → COMPLETED / FAILED). (b) **Araştırma:** marka profilinden (sektör, hedef kitle, işletme adı hariç) yapay zekâyla 3–5 arama ifadesi üretilir. (c) **Toplama:** her ifade için video arama servisinde BR-22'ye uyan kısa videolar aranır; tekrarlar ayıklanır; günlük ortalama izlenmeye göre en yüksek en fazla 10 video seçilir. Uygun video bulunamazsa rapor FAILED olur (neden: NO_SOURCES). (d) **Analiz:** her video yapay zekâ ile analiz edilir: konu, kanca, anlatım biçimi, görsel üslup, neden ilgi gördüğü (her biri 1–300 karakter). Analizi başarısız olan video rapordan çıkarılır; en az 3 video analiz edilemezse rapor FAILED olur (neden: ANALYSIS_FAILED). (e) **Uyarlama ve denetim:** analizlerden markaya uyarlanmış 5–8 trend fikri üretilir ve BR-20'ye göre denetlenir; geçmeyen fikir 1 kez yeniden üretilir, yine geçmezse atılır. Hiç geçerli fikir kalmazsa rapor FAILED olur (neden: NO_VALID_IDEAS). (f) Rapor detayı kaynak videoları (başlık, kanal, izlenme, yayın tarihi, küçük resim, YouTube bağlantısı, analiz) ve fikirleri gösterir; çalışırken o anki adım gösterilir. (g) Video arama veya yapay zekâ servisi zaman aşımı/hata verirse rapor FAILED olur (neden: SOURCE_UNAVAILABLE / AI_UNAVAILABLE) ve kullanıcıya bildirim oluşturulur; başarılı raporda da bildirim oluşturulur. (h) Kullanıcı yalnızca kendi raporlarını görebilir (NFR-04). |
| Öncelik | Must |
| Doğrulama | T |
| İlgili kural | BR-20, BR-21, BR-22 |
| Kaynak | CR-03 (ürün sahibi: "markanın temasına uygun en popüler videolar… benzer konularda video üretsin"); BO-01, BO-06 |

</div>

<div class="req" markdown="1">

| FR-24 | Trend fikrinden video veya seri konusu (v2.0) |
|---|---|
| Açıklama | (a) Kullanıcı bir trend fikrinden yeni proje oluşturabilmelidir: konu = fikir başlığı + kanca (BR-01'e göre kırpılır); dil, ses, görsel stil, hedef süre ve platformlar kullanıcıdan alınır (FR-05). Projenin AI senaryo üretiminde (FR-06) fikrin kancası ve sahne taslağı ile kaynak videoların analizleri ek bağlam olarak kullanılmalıdır. (b) Kullanıcı bir fikri kendi serilerinden birinin konu kuyruğunun sonuna ekleyebilmelidir; BR-15 geçerlidir. (c) Fikir kaç kez kullanıldığını ve oluşturulan projelere/konulara bağlantıları göstermelidir. Bir fikir birden çok kez kullanılabilir. |
| Öncelik | Must |
| Doğrulama | T |
| İlgili kural | BR-01, BR-15 |
| Kaynak | CR-03; BO-01, BO-03 |

</div>

<div class="req" markdown="1">

| FR-25 | Çalışma modu göstergesi ve ilk kurulum rehberi (v2.0) |
|---|---|
| Açıklama | (a) DENEME modunda her ekranda kalıcı bir "Deneme modu" şeridi gösterilmeli ve şerit, üretilen içeriğin örnek olduğunu ve gerçek platformlara yayın yapılmadığını açıklamalıdır. GERÇEK modda şerit gösterilmez. (b) Marka profili olmayan veya hiç sosyal hesabı ya da projesi olmayan BUSINESS kullanıcının ana sayfasında 3 adımlı ilk kurulum rehberi (marka profilini doldur, hesabını bağla, ilk videonu oluştur) ve her adımın tamamlanma durumu gösterilmelidir; üç adım tamamlanınca rehber gizlenir. (c) Kullanıcı arayüzündeki terimler arayüz terimler sözlüğüne uymalıdır (NFR-11). |
| Öncelik | Should |
| Doğrulama | T, I |
| Kaynak | CR-03 (ürün sahibi: "hiç bilmeyen biri bu seçenekleri tam olarak anlamlandıramaz"); BO-01 |

</div>

## 4. Fonksiyonel olmayan gereksinimler

Her NFR, ISO/IEC 25010 kalite karakteristiği ile ilişkilendirilmiştir. Ölçümler Bölüm 2.6'daki referans test ortamında yapılır.

<div class="req" markdown="1">

| NFR-01 | API yanıt süresi — Performans verimliliği |
|---|---|
| Açıklama | 20 eş zamanlı sanal kullanıcı, 30 sn kademeli artış sonrası 5 dakika sabit yük altında; `GET /api/projects` (ilk sayfa) ve `GET /api/projects/{id}` isteklerinin %95'i 2 saniye içinde tamamlanmalı ve hata oranı %1'in altında olmalıdır. |
| Ölçüm | k6, JMeter veya Locust; p95 yanıt süresi ve hata oranı. Veri hacmi Bölüm 2.6. |
| Öncelik | Must |
| Doğrulama | T |
| Kaynak | BO-02 |

</div>

<div class="req" markdown="1">

| NFR-02 | Render süresi — Performans verimliliği |
|---|---|
| Açıklama | DENEME modunda (mock adaptörlerle) 6 sahneli, yaklaşık 60 saniyelik bir videonun render süresi (render işinin başlamasından proje RENDERED olana kadar) ardışık 10 ölçümün en az 9'unda 120 saniyeyi aşmamalıdır. |
| Ölçüm | Render işi başlangıç/bitiş zaman damgaları. |
| Öncelik | Should |
| Doğrulama | T |
| Kaynak | BO-01 |

</div>

<div class="req" markdown="1">

| NFR-03 | Hassas veri koruması — Güvenlik (gizlilik) |
|---|---|
| Açıklama | (a) Parolalar bcrypt (maliyet ≥ 10) veya Argon2id ile tuzlanarak saklanmalıdır. (b) Sosyal hesap belirteçleri AES-256-GCM veya eşdeğeri doğrulamalı şifreleme ile saklanmalı; anahtar ortam değişkeninden okunmalıdır. (c) Parola, parola özeti ve belirteçler hiçbir API yanıtında ve log kaydında yer almamalıdır. Kabul: veritabanında düz metin parola ve düz metin belirteç sayısı 0; test koşusu sonrası log dosyalarında belirteç/parola eşleşmesi 0. |
| Ölçüm | Otomatik test (yanıt gövdeleri), veritabanı ve log incelemesi. |
| Öncelik | Must |
| Doğrulama | T, I |
| Kaynak | BO-05 |

</div>

<div class="req" markdown="1">

| NFR-04 | Erişim kontrolü — Güvenlik (bütünlük, hesap verebilirlik) |
|---|---|
| Açıklama | Bölüm 6.2'deki korumalı uç noktaların **tamamı** için: (a) belirteçsiz, geçersiz, süresi dolmuş veya çıkış yapılmış belirteçle yapılan istek 401 almalıdır; (b) başka bir hesaba ait kaynak kimliğiyle yapılan istek, kaynağın varlığını açığa çıkarmamak için 404 almalıdır; (c) rol uyuşmazlığında (BUSINESS → yönetim, ADMIN → içerik) 403 dönmelidir. |
| Ölçüm | Uç nokta × senaryo matrisiyle otomatik erişim kontrol testleri; kapsanan uç nokta oranı %100. |
| Öncelik | Must |
| Doğrulama | T |
| Kaynak | BO-05 |

</div>

<div class="req" markdown="1">

| NFR-05 | Girdi doğrulama ve hata yönetimi — Güvenilirlik (hata toleransı), Güvenlik |
|---|---|
| Açıklama | (a) Tüm girdiler istemci doğrulamasından bağımsız olarak sunucu tarafında doğrulanmalı; hatalı girdide Bölüm 6.5'teki biçimde hata kodu ve alan bilgisi dönmelidir. (b) Metin alanlarına gönderilen en az 10 farklı SQL enjeksiyonu yükü veritabanı hatasına veya yetkisiz veri erişimine yol açmamalıdır. (c) Beklenmeyen hatalarda 500 `INTERNAL_ERROR` dönmeli; yanıt yığın izi, SQL ifadesi veya dosya yolu içermemelidir. (d) Her adaptör için zaman aşımı, 5xx ve geçersiz çıktı enjekte edildiğinde sistem tanımlı hata kodunu dönmeli ve sonraki isteklere yanıt vermeye devam etmelidir. |
| Ölçüm | Otomatik birim/entegrasyon testleri, hata enjeksiyonu. |
| Öncelik | Must |
| Doğrulama | T |
| Kaynak | BO-03, BO-05 |

</div>

<div class="req" markdown="1">

| NFR-06 | Kalıcılık ve yeniden başlatma dayanıklılığı — Güvenilirlik (kurtarılabilirlik) |
|---|---|
| Açıklama | (a) Hesap, marka profili, sosyal hesap, proje, senaryo, render işi, seri, konu, seri çalıştırması, planlı yayın, yayın denemesi ve bildirim verileri ilişkisel veritabanında saklanmalıdır. (b) Uygulama süreci zorla sonlandırılıp yeniden başlatıldığında tamamlanmış (commit edilmiş) işlemlerin %100'ü korunmalıdır. (c) Yeniden başlatmada RENDERING durumundaki projeler RENDER_FAILED (kotadan düşülmez); PUBLISHING durumundaki yayınlar, mükerrer yayını önlemek için FAILED (neden: INTERRUPTED) yapılmalı; devam eden seri çalıştırmaları SKIPPED (neden: INTERRUPTED) yapılmalı ve konusu kuyruğun başına dönmeli; her biri için bildirim oluşturulmalıdır. |
| Ölçüm | Yeniden başlatma testi: işlem öncesi/sonrası kayıt karşılaştırması. |
| Öncelik | Must |
| Doğrulama | T |
| Kaynak | BO-03 |

</div>

<div class="req" markdown="1">

| NFR-07 | Kullanılabilirlik — Etkileşim kapasitesi |
|---|---|
| Açıklama | Geliştirici ekipte yer almayan ve sistemi ilk kez kullanan en az 3 katılımcı şu görevleri yardım almadan yürütür: G1 kayıt olup marka profili oluşturma, G2 proje oluşturup senaryo üretme ve render başlatma, G3 seri oluşturup kuyruğa 3 konu ekleme ve seriyi aktifleştirme, **(v2.0)** G4 bir trend raporu başlatıp bir fikirden proje oluşturma. Görev kartlarında arayüzdeki terimler (NFR-11) kullanılır. Kabul: (a) tüm görev denemelerinin en az %80'i yardımsız tamamlanmalı; (b) G1+G2 toplam süresinin (render bekleme hariç) ortancası 7 dakikayı aşmamalıdır. Görev başına hata sayısı ve katılımcı geri bildirimi kaydedilir. |
| Ölçüm | Kullanılabilirlik testi gözlem formu, süre ölçümü. |
| Öncelik | Should |
| Doğrulama | T |
| Kaynak | BO-01 |

</div>

<div class="req" markdown="1">

| NFR-08 | Zamanlayıcı zamanlılığı — Performans verimliliği (zaman davranışı) |
|---|---|
| Açıklama | (a) En az 20 planlı yayından oluşan bir test kümesinde, her yayının ilk yükleme denemesi planlanan zamandan en geç 2 dakika sonra başlamalıdır (%100). (b) En az 10 slottan oluşan bir test kümesinde, her seri çalıştırması BR-16'daki üretim zamanından en geç 2 dakika sonra başlamalıdır (%100). |
| Ölçüm | İlk denemenin / çalıştırmanın başlangıç zamanı − hedef zaman. |
| Öncelik | Must |
| Doğrulama | T |
| Kaynak | BO-03 |

</div>

<div class="req" markdown="1">

| NFR-09 | Bakım yapılabilirlik — Bakım yapılabilirlik (test edilebilirlik, değiştirilebilirlik) |
|---|---|
| Açıklama | (a) Uygulama kaynak kodunda (test, migration ve üretilmiş kod hariç; dışlananlar gerekçelendirilir) statement coverage en az %80, branch coverage en az %70 olmalıdır. (b) Fonksiyon başına cyclomatic complexity 10'u aşmamalıdır; aşan fonksiyonlar statik analiz raporunda gerekçelendirilir. (c) Statik analizde kritik/blocker düzeyde açık bulgu kalmamalıdır. |
| Ölçüm | Kapsam aracı, statik analiz aracı (ör. coverage.py/JaCoCo/Istanbul; SonarQube/Radon/ESLint). |
| Öncelik | Should |
| Doğrulama | A |
| Kaynak | Ders kalite hedefleri |

</div>

<div class="req" markdown="1">

| NFR-10 | Gerçek mod maliyeti ve süresi (v2.0) — Performans verimliliği |
|---|---|
| Açıklama | GERÇEK modda 6 sahneli, yaklaşık 30 saniyelik ve varsayılan render planlı (açılış klibi dâhil) bir videoda: (a) gerçekleşen maliyet 5 ölçümün 5'inde 1,00 ABD dolarını aşmamalıdır; (b) gerçekleşen maliyet ile tahmin arasındaki fark tahminin %20'sini aşmamalıdır; (c) render süresi 5 ölçümün en az 4'ünde 6 dakikayı aşmamalıdır. Ayrıca bir trend raporunun süresi (başlangıçtan COMPLETED'a) 3 ölçümün 3'ünde 5 dakikayı aşmamalıdır. |
| Ölçüm | Render işi ve trend raporu zaman damgaları; RenderJob tahmini/gerçekleşen maliyet alanları; servis sağlayıcının faturalama paneliyle çapraz kontrol. |
| Öncelik | Must |
| Doğrulama | T |
| Kaynak | CR-03; BO-01, BO-04 |

</div>

<div class="req" markdown="1">

| NFR-11 | Arayüz anlaşılırlığı ve erişilebilirliği (v2.0) — Etkileşim kapasitesi |
|---|---|
| Açıklama | (a) Arayüzde kullanıcıya görünen her teknik kavram arayüz terimler sözlüğündeki sade karşılığıyla yazılmalı; durum adları (DRAFT, RENDERING…) ve hata kodları kullanıcıya ham hâliyle gösterilmemelidir. (b) Metin ile arka plan arasındaki kontrast oranı normal metinde en az 4,5:1 olmalıdır. (c) 375 px genişlikte hiçbir ekranda yatay kaydırma oluşmamalıdır. (d) Liste ve veri gösteren her ekranın boş, yükleniyor ve hata durumları için açıklayıcı bir görünümü olmalı; boş durum bir sonraki adımı göstermelidir. (e) Form alanlarının etiketi olmalı ve kurala bağlı her alanın yanında kuralı anlatan kısa bir açıklama bulunmalıdır. |
| Ölçüm | Arayüz testleri (metin ve durum görünümleri), ekran görüntüsü incelemesi (375 px ve 1440 px), kontrast ölçümü. |
| Öncelik | Should |
| Doğrulama | T, I |
| Kaynak | CR-03; BO-01 |

</div>

## 5. İş kuralları

### 5.1. Kurallar

<div class="wrap" markdown="1">

| ID | Kural | İhlal sonucu |
|---|---|---|
| BR-01 | Konu metni, baştaki ve sondaki boşluklar kırpıldıktan sonra en az 10, en fazla 500 karakter olmalıdır. | `VALIDATION_ERROR` |
| BR-02 | Hedef süre tamsayı saniyedir; 15 ≤ süre ≤ hedef platformların azami sürelerinin en küçüğü. Örnek: {YOUTUBE_SHORTS, TIKTOK} için 15–60 sn. | `VALIDATION_ERROR` |
| BR-03 | Aylık render kotası Free planda 10, Pro planda 100'dür. Kullanım = içinde bulunulan takvim ayında (Europe/Istanbul, ayın 1'i 00:00'dan itibaren) başlatılmış ve başarısız olmamış (kuyrukta, çalışıyor veya başarılı) render işi sayısı; elle ve seri tarafından başlatılan işler birlikte sayılır. Kullanım ≥ kota ise yeni render başlatılamaz. Başarısız render kotadan düşülmez. | `QUOTA_EXCEEDED` |
| BR-04 | Yayınlanacak videonun gerçek süresi, hedef sosyal hesabın platform profilindeki asgari ≤ süre ≤ azami aralığında olmalıdır. | `DURATION_OUT_OF_RANGE` |
| BR-05 | Yayın zamanı, sunucu zamanına göre en erken 15 dakika, en geç 30 gün (43.200 dakika) sonra olmalıdır. | `SCHEDULE_OUT_OF_WINDOW` |
| BR-06 | Aynı sosyal hesaptaki iki yayının planlanan zamanları arasında en az 60 dakika olmalıdır. Karşılaştırmaya PENDING_APPROVAL, SCHEDULED, RETRY_WAIT, PUBLISHING ve PUBLISHED yayınlar dâhil; CANCELLED, FAILED, REJECTED ve EXPIRED hariçtir. Tam 60 dakika fark kabul edilir. | `SCHEDULE_CONFLICT` |
| BR-07 | Açıklama en az 1 karakter olmalıdır. Hashtag sayısı 0–30; her hashtag `#` ile başlar, ardından 1–49 harf, rakam veya alt çizgi gelir; aynı hashtag (büyük/küçük harf duyarsız) tekrarlanamaz. Yayın metninin uzunluğu platform profilindeki azami uzunluğu aşamaz. | `CAPTION_INVALID` |
| BR-08 | Yalnızca SCHEDULED durumundaki yayın; sunucu zamanı ≤ planlanan zaman − 5 dakika olduğu sürece iptal edilebilir veya yeniden zamanlanabilir. | `POST_STATE_INVALID` / `CANCEL_WINDOW_CLOSED` |
| BR-09 | Geçici hata: 60 sn içinde yanıt alınamaması, HTTP 5xx veya HTTP 429. Kalıcı hata: 429 dışındaki 4xx (geçersiz/süresi dolmuş belirteç dâhil). Bir yayın için en fazla 4 deneme yapılır (1 ilk + 3 yeniden). 1., 2. ve 3. denemeler geçici hatayla sonuçlanırsa yayın RETRY_WAIT olur ve sırasıyla 1, 5 ve 15 dakika sonra yeniden denenir. Kalıcı hatada veya 4. deneme başarısız olduğunda yayın FAILED olur. | Durum geçişi |
| BR-10 | Var olan bir hesapta ardışık 5 başarısız girişte hesap, 5. başarısız denemeden itibaren 15 dakika kilitlenir. Kilit süresince doğru parola dâhil tüm denemeler reddedilir ve kilit süresi uzamaz. Başarılı giriş veya kilidin sona ermesi sayacı sıfırlar. | `ACCOUNT_LOCKED` |
| BR-11 | Parola 8–64 karakter olmalı; en az bir büyük harf, bir küçük harf ve bir rakam içermelidir. | `VALIDATION_ERROR` |
| BR-12 | Marka profili: işletme adı 2–80 karakter; hedef kitle 10–300 karakter; kapanış çağrısı 0–80 karakter; yasaklı kelime sayısı 0–50 ve her biri 2–30 karakter, boşluk içermez. Sektör ve ton listeden seçilir. | `VALIDATION_ERROR` |
| BR-13 | Senaryo başlığı, sahne anlatımları ve yayın metni, marka profilindeki yasaklı kelimelerden hiçbirini içeremez. Eşleşme büyük/küçük harf duyarsız ve **kelime başı** eşleşmesidir: metindeki bir kelime yasaklı kelimeyle başlıyorsa ihlal sayılır (Türkçe ekler nedeniyle; ör. yasaklı "ucuz" → "ucuza", "ucuzluk" ihlal; "en ucuz" ihlal; "kucuz" ihlal değil). Kontrol, içeriğin üretildiği veya kaydedildiği andaki marka profiliyle yapılır; önceden kaydedilmiş içerik yeniden denetlenmez. Kullanıcı girdisinde ihlal reddedilir. AI çıktısında ihlal varsa sistem aynı isteği en fazla 2 kez daha tekrarlar; hâlâ ihlal varsa çıktı geçersizdir. | Kullanıcı: `BRAND_WORD_VIOLATION`; AI: `AI_INVALID_OUTPUT` |
| BR-14 | Seri takvimi haftanın en az 1 gününü ve tek bir paylaşım saatini (SS:DD) içerir. Aynı anda ACTIVE olabilecek seri sayısı Free planda 1, Pro planda 5'tir. | `VALIDATION_ERROR` / `SERIES_LIMIT_EXCEEDED` |
| BR-15 | Konu metni BR-01'e uyar. Bir serinin kuyruğunda (QUEUED) en fazla 100 konu bulunabilir. Aynı seride durumu QUEUED veya IN_PROGRESS olan ya da son 30 gün içinde PUBLISHED olmuş bir konu (kırpılmış, büyük/küçük harf duyarsız eşitlik) tekrar eklenemez. Konu durumları Bölüm 5.6'dadır. | `VALIDATION_ERROR` / `QUEUE_FULL` / `TOPIC_DUPLICATE` |
| BR-16 | Bir slot için seri çalıştırması, slot zamanından 24 saat önce başlar (üretim zamanı). Seri, bir slotun üretim zamanı geçtikten sonra aktifleştirildiyse o slot için üretim yapılmaz; ilk üretim bir sonraki slot için yapılır. | Durum geçişi |
| BR-17 | PENDING_APPROVAL durumundaki yayın, en geç planlanan zamandan 60 dakika önceye kadar onaylanabilir veya reddedilebilir. Bu süre dolduğunda yayın EXPIRED olur. Konunun akıbeti Bölüm 5.6'dadır. | `APPROVAL_WINDOW_CLOSED` |
| BR-18 | Seçilen sesin dili (TR_*, EN_*) proje veya serinin diliyle aynı olmalıdır. | `VALIDATION_ERROR` |
| BR-19 **(v2.0)** | Video başı maliyet sınırı yapılandırmadır; varsayılan 1,00 ABD dolarıdır ve 0,10–5,00 aralığında olmalıdır (aralık dışı değerle uygulama başlamaz). Bir render planının maliyet tahmini sınıra **eşit** olabilir, aşamaz. Birim fiyatlar (görsel başına, klip saniyesi başına, seslendirme 1.000 karakter başına, metin çağrısı başına) yapılandırmadan okunur. Seri tarafından başlatılan renderlar da bu kurala tabidir; seri çalıştırmasında sınır aşılırsa çalıştırma SKIPPED olur (neden: COST_LIMIT_EXCEEDED) ve konu kuyruğun başına döner. | `COST_LIMIT_EXCEEDED` |
| BR-20 **(v2.0)** | Trend fikri: başlık 1–100, kanca 1–200 karakter; sahne taslağı 3–8 madde, her biri 1–200 karakter; en az 1 kaynak trend videosuna bağlı. Başlık, kanca ve sahne taslağı BR-13'e uymalı. Fikrin başlığı hiçbir kaynak videonun başlığıyla aynı olamaz (kırpılmış, büyük/küçük harf duyarsız) ve fikir başka bir markanın veya kanalın adını içeremez (kaynak kanal adları listesine göre). | Fikir geçersiz (FR-23(e)) |
| BR-21 **(v2.0)** | Bir kullanıcı bir takvim gününde (Europe/Istanbul) en fazla 3 trend raporu başlatabilir; FAILED olan raporlar sayılmaz. Aynı kullanıcının QUEUED veya RUNNING durumunda raporu varken yenisi başlatılamaz. | `TREND_LIMIT_EXCEEDED` / `TREND_REPORT_RUNNING` |
| BR-22 **(v2.0)** | Trend kaynağı olabilecek video: YouTube'da herkese açık; süresi 60 saniye veya daha kısa; yayın tarihi rapor başlangıcından en fazla 30 gün önce; bölge Türkiye ve dil marka profilinin diline uygun (TR projeler için Türkçe); en az 1.000 izlenme. Günlük ortalama izlenme = izlenme ÷ max(1, yayından bu yana geçen tam gün). | Kaynak olarak seçilmez |
| BR-23 **(v2.0)** | Platform erişim belirteci, son geçerlilik zamanından en az 10 dakika önce yenilenir. Yenilemede geçici hata (BR-09 tanımı) olursa 5 dakika sonra yeniden denenir; son geçerlilik zamanı geçene kadar denemeye devam edilir. Kalıcı hatada hesap EXPIRED olur. Yayın denemesi başlarken belirtecin süresi dolmuşsa önce yenileme denenir. | Durum geçişi |

</div>

### 5.2. Platform profilleri

Değerler sistem yapılandırmasıdır (C-05); gerçek platform limitleri zamanla değişebilir ve sistem bu tablodaki değerleri uygular.

| Platform | Asgari süre (sn) | Azami süre (sn) | Yayın metni azami uzunluğu (karakter) | Azami hashtag |
|---|---|---|---|---|
| YOUTUBE_SHORTS | 15 | 60 | 100 | 30 |
| TIKTOK | 15 | 180 | 2200 | 30 |
| INSTAGRAM_REELS | 15 | 90 | 2200 | 30 |

### 5.3. Elle yayın planlama karar tablosu (FR-10)

Proje ve sosyal hesabın isteği yapan kullanıcıya ait olması önkoşuldur (aksi hâlde 404, NFR-04). Koşullar yukarıdan aşağıya değerlendirilir; ilk sağlanmayan koşulun hata kodu döner.

<div class="dt" markdown="1">

| Koşul / Eylem | R1 | R2 | R3 | R4 | R5 | R6 | R7 | R8 |
|---|---|---|---|---|---|---|---|---|
| C1 Proje durumu RENDERED | H | E | E | E | E | E | E | E |
| C2 Sosyal hesap ACTIVE (belirteç süresi dolmamış) | – | H | E | E | E | E | E | E |
| C3 Hesabın platformu projenin hedef platformlarından biri | – | – | H | E | E | E | E | E |
| C4 Video süresi platform profiline uygun (BR-04) | – | – | – | H | E | E | E | E |
| C5 Yayın zamanı pencere içinde (BR-05) | – | – | – | – | H | E | E | E |
| C6 Aynı hesapta çakışma yok (BR-06) | – | – | – | – | – | H | E | E |
| C7 Yayın metni geçerli (BR-07, BR-13) | – | – | – | – | – | – | H | E |
| **Sonuç** | VIDEO_<wbr>NOT_<wbr>RENDERED | ACCOUNT_<wbr>NOT_<wbr>AVAILABLE | PLATFORM_<wbr>NOT_<wbr>TARGETED | DURATION_<wbr>OUT_<wbr>OF_<wbr>RANGE | SCHEDULE_<wbr>OUT_<wbr>OF_<wbr>WINDOW | SCHEDULE_<wbr>CONFLICT | CAPTION_<wbr>INVALID | **Kabul** →<br>SCHEDULED |

</div>

E = Evet, H = Hayır, – = Önemsiz (değerlendirilmez).

### 5.4. Durum diyagramları

<figure>
<img src="diagrams/project_states.svg" alt="Proje durum diyagramı">
<figcaption>Şekil 2 — Video projesi durumları (FR-05…FR-08, NFR-06)</figcaption>
</figure>

<figure>
<img src="diagrams/post_states.svg" alt="Planlı yayın durum diyagramı">
<figcaption>Şekil 3 — Planlı yayın durumları (FR-10…FR-12, FR-18, FR-19, FR-04, FR-14, NFR-06)</figcaption>
</figure>

<figure>
<img src="diagrams/series_states.svg" alt="Seri durum diyagramı">
<figcaption>Şekil 4 — İçerik serisi durumları (FR-16, FR-18, FR-04, FR-14)</figcaption>
</figure>

### 5.5. Seri çalıştırması karar tablosu (FR-18)

Zamanlayıcı, BR-16'daki üretim zamanında her ACTIVE seri için aşağıdaki koşulları sırayla değerlendirir.

<div class="dt" markdown="1">

| Koşul / Eylem | S1 | S2 | S3 | S4 | S5 |
|---|---|---|---|---|---|
| D1 Sosyal hesap ACTIVE | H | E | E | E | E |
| D2 Kuyrukta en az 1 konu var | – | H | E | E | E |
| D3 Kota uygun (BR-03) | – | – | H | E | E |
| D4 Slot zamanı hesapta çakışma yaratmıyor (BR-06) | – | – | – | H | E |
| **Çalıştırma** | SKIPPED | SKIPPED | SKIPPED | SKIPPED | Üretim başlar |
| **Seri** | PAUSED | PAUSED | PAUSED | ACTIVE kalır | ACTIVE kalır |
| **Neden / bildirim** | ACCOUNT_<wbr>NOT_<wbr>AVAILABLE | QUEUE_<wbr>EMPTY | QUOTA_<wbr>EXCEEDED | SCHEDULE_<wbr>CONFLICT | — |

</div>

Üretim başladıktan sonra senaryo, render, açıklama veya yayın oluşturma adımlarından biri başarısız olursa FR-18(d) uygulanır. **(v2.0)** Render adımında maliyet sınırı aşılırsa (BR-19, FR-21(c)) çalıştırma SKIPPED olur (neden: COST_LIMIT_EXCEEDED), konu kuyruğun başına döner, seri ACTIVE kalır ve bildirim oluşturulur; maliyet tahmini üretimden önce bilinemediği için (senaryo henüz yok) bu koşul tabloya eklenmemiştir.

### 5.6. Seri konusu yaşam döngüsü (FR-17, FR-18, FR-19)

<div class="wrap" markdown="1">

| Olay | Konunun yeni durumu |
|---|---|
| Kullanıcı konuyu ekler veya AI önerisini seçer | QUEUED (kuyruğun sonuna) |
| Seri çalıştırması konuyu alır | IN_PROGRESS |
| Seri çalıştırması SKIPPED olur | QUEUED (kuyruğun başına) |
| Konunun yayını PUBLISHED olur | PUBLISHED (yayın zamanı kaydedilir) |
| Konunun yayını EXPIRED, FAILED veya CANCELLED olur | QUEUED (kuyruğun başına) |
| Konunun yayını REJECTED olur | REMOVED |
| Kullanıcı QUEUED konuyu siler | REMOVED |

</div>

IN_PROGRESS durumundaki konu silinemez ve sırası değiştirilemez (`TOPIC_STATE_INVALID`). Seri durdurulduğunda iptal edilen yayınların konuları yukarıdaki tabloya göre QUEUED olur; bundan sonra durdurulan (STOPPED) serinin kuyruğu değiştirilemez (`SERIES_STATE_INVALID`).

## 6. Sistem arabirimleri

### 6.1. Kullanıcı arabirimi

Web arayüzü en az şu ekranları içerir: Kayıt / Giriş, Marka profili, Pano (projeler, seriler, onay bekleyen videolar, yaklaşan yayınlar, okunmamış bildirim sayısı), Proje oluşturma, Senaryo düzenleme / Kendi senaryomu gir, Video önizleme, Açıklama/hashtag düzenleme, Yayın planlama, Seriler (takvim, konu kuyruğu, çalıştırma geçmişi), Onay bekleyenler, Sosyal hesaplar, Bildirimler, Sistem yöneticisi – Hesaplar. Hata durumlarında ilgili alanın yanında, hata koduna karşılık gelen Türkçe mesaj gösterilir.

**(v2.0)** Ek ekranlar: Trend fikirleri (rapor başlatma, ilerleme, kaynak videolar, fikirler ve eylemleri), ilk kurulum rehberi (FR-25). Ekran ve menü adları, gezinme yapısı ve kullanıcıya görünen terimler arayüz terimler sözlüğünde (`03_Application/UI_GLOSSARY.md`) tanımlanır; bu dokümandaki teknik adlar (proje, render, seri…) arayüzde sözlükteki karşılıklarıyla gösterilir (NFR-11).

### 6.2. REST API

İstek ve yanıtlar JSON'dur; zamanlar ISO 8601 biçimindedir. Belirteç `Authorization: Bearer <token>` başlığıyla gönderilir. Aşağıdaki uç noktalar yol göstericidir; geliştirici ekip adlandırmayı değiştirebilir ancak işlevleri ve hata kodlarını korumalıdır. "Rol" sütunu dışındaki erişimler NFR-04'e göre reddedilir.

<div class="wrap" markdown="1">

| Metot | Yol | İşlev | Rol | FR |
|---|---|---|---|---|
| POST | /api/auth/register | Kayıt | Herkes | FR-01 |
| POST | /api/auth/login | Giriş | Herkes | FR-02 |
| POST | /api/auth/logout | Çıkış | BUSINESS, ADMIN | FR-02 |
| GET / PUT | /api/brand-profile | Marka profilini görüntüle / oluştur-güncelle | BUSINESS | FR-15 |
| GET | /api/social-accounts | Bağlı hesapları listele | BUSINESS | FR-04 |
| POST | /api/social-accounts/connect | Bağlamayı başlat (yetkilendirme URL'si döner) | BUSINESS | FR-04 |
| GET | /api/social-accounts/callback | OAuth geri dönüşü | BUSINESS | FR-04 |
| DELETE | /api/social-accounts/{id} | Hesap bağlantısını kaldır | BUSINESS | FR-04 |
| POST | /api/projects | Proje oluştur | BUSINESS | FR-05 |
| GET | /api/projects | Projeleri listele (filtreli) | BUSINESS | FR-13 |
| GET | /api/projects/{id} | Proje detayı | BUSINESS | FR-13 |
| POST | /api/projects/{id}/script | AI ile senaryo üret | BUSINESS | FR-06 |
| POST | /api/projects/{id}/script/manual | Kendi senaryosunu gir | BUSINESS | FR-06 |
| PUT | /api/projects/{id}/script | Senaryoyu güncelle | BUSINESS | FR-07 |
| POST | /api/projects/{id}/render | Render başlat | BUSINESS | FR-08 |
| GET | /api/projects/{id}/video | Videoyu indir/önizle | BUSINESS | FR-08 |
| POST | /api/projects/{id}/captions/generate | Açıklama/hashtag önerisi üret | BUSINESS | FR-09 |
| PUT | /api/projects/{id}/captions/{platform} | Açıklama/hashtag kaydet | BUSINESS | FR-09 |
| POST | /api/posts | Yayın planla | BUSINESS | FR-10 |
| GET | /api/posts | Yayınları listele (filtreli) | BUSINESS | FR-13 |
| PATCH | /api/posts/{id} | Yeniden zamanla | BUSINESS | FR-11 |
| POST | /api/posts/{id}/cancel | İptal et | BUSINESS | FR-11 |
| POST | /api/posts/{id}/approve | Onayla | BUSINESS | FR-19 |
| POST | /api/posts/{id}/reject | Reddet | BUSINESS | FR-19 |
| POST / GET | /api/series | Seri oluştur / listele | BUSINESS | FR-16 |
| GET / PATCH | /api/series/{id} | Seri detayı / ayarları güncelle | BUSINESS | FR-16 |
| POST | /api/series/{id}/activate, /pause, /stop | Durum değiştir | BUSINESS | FR-16 |
| GET / POST | /api/series/{id}/topics | Kuyruğu listele / konu ekle | BUSINESS | FR-17 |
| PATCH / DELETE | /api/series/{id}/topics/{topicId} | Sırasını değiştir / sil | BUSINESS | FR-17 |
| POST | /api/series/{id}/topics/suggest | AI konu önerisi | BUSINESS | FR-17 |
| GET | /api/series/{id}/runs | Çalıştırma geçmişi | BUSINESS | FR-18 |
| GET | /api/notifications | Bildirimler ve okunmamış sayısı | BUSINESS | FR-13 |
| POST | /api/notifications/{id}/read | Okundu işaretle | BUSINESS | FR-13 |
| GET | /api/me/quota | Bu ayki kota kullanımı | BUSINESS | FR-08 |
| GET | /api/admin/users | Hesapları listele | ADMIN | FR-14 |
| PATCH | /api/admin/users/{id} | Durum / plan değiştir | ADMIN | FR-14 |
| GET | /api/health | Sağlık kontrolü | Herkes | NFR-05 |
| GET | /api/system/info | Çalışma modu (GERÇEK/DENEME) ve sürüm | Herkes | FR-25 |
| GET | /api/projects/{id}/cost-estimate | Render planı ve maliyet tahmini | BUSINESS | FR-21 |
| POST / GET | /api/trends | Trend raporu başlat / raporları listele | BUSINESS | FR-23 |
| GET | /api/trends/{id} | Rapor detayı (kaynak videolar, fikirler) | BUSINESS | FR-23 |
| POST | /api/trends/ideas/{ideaId}/project | Fikirden proje oluştur | BUSINESS | FR-24 |
| POST | /api/trends/ideas/{ideaId}/series-topic | Fikri bir serinin kuyruğuna ekle | BUSINESS | FR-24 |
| POST | /api/test/series/{id}/run-next | Sonraki slotun çalıştırmasını hemen başlat (yalnızca test modu) | BUSINESS | C-07 |
| POST | /api/test/clock/advance | Uygulama saatini ileri al (yalnızca test modu) | ADMIN | C-07 |

</div>

### 6.3. Harici servis arabirimleri

<div class="wrap" markdown="1">

| Adaptör | İşlem | Girdi | Çıktı | Mock / sandbox davranışı |
|---|---|---|---|---|
| ScriptGenerator (LLM) | generate_script | konu, dil, hedef süre, marka profili | başlık, sahne listesi | Girdiye göre deterministik senaryo; zaman aşımı, hata, geçersiz çıktı ve yasaklı kelime içeren çıktı enjekte edilebilir. |
| CaptionGenerator (LLM) | generate_caption | senaryo, platform, marka profili | açıklama, hashtag listesi | Deterministik öneri; hata enjekte edilebilir. |
| TopicSuggester (LLM) | suggest_topics | marka profili, içerik başlığı, hariç tutulacak konular | 5 konu | Deterministik liste; hata enjekte edilebilir. |
| SpeechSynthesizer (TTS) | synthesize | metin, ses | ses dosyası, süre | Sessiz ses; süre kelime sayısıyla orantılı (Bölüm 2.7). |
| VisualProvider | get_visual | görsel tanımı, görsel stil, marka profili | 1080×1920 görsel | Metin içeren, stile göre renklendirilmiş düz görsel. |
| VideoClipProvider **(v2.0)** | generate_clip | görsel tanımı, görsel stil, süre (4–8 sn) | 9:16 video klibi | Deterministik hareketli düz renk klip; zaman aşımı, hata ve geçersiz çıktı enjekte edilebilir. |
| VideoSearch **(v2.0)** | search_short_videos | arama ifadesi, bölge, dil, yayın tarihi alt sınırı | video kimliği, başlık, kanal, süre, izlenme, yayın tarihi, küçük resim URL'si | Sabit örnek video listesi; boş sonuç ve hata enjekte edilebilir. |
| VideoAnalyzer **(v2.0)** | analyze_video | video URL'si, marka profili | konu, kanca, anlatım biçimi, görsel üslup, ilgi nedeni | Deterministik analiz; hata ve geçersiz çıktı enjekte edilebilir. |
| TrendIdeaGenerator **(v2.0)** | generate_ideas, suggest_queries | analizler / marka profili | trend fikirleri / arama ifadeleri | Deterministik fikirler; yasaklı kelime içeren ve kaynak başlığını kopyalayan çıktı enjekte edilebilir. |
| PlatformPublisher | authorize_url, exchange_code, refresh **(v2.0)**, upload | belirteç, video, yayın metni | hesap bilgisi + belirteç + son geçerlilik (+ yenileme belirteci, görünürlük kısıtı) / gönderi kimliği + URL | Başarı, geçici hata (5xx, 429, zaman aşımı) ve kalıcı hata (4xx) senaryoları yapılandırılabilir. |
| VideoComposer (FFmpeg) | compose | sahne sesleri, görselleri, altyazılar, CTA | MP4 dosyası, süre | Gerçek FFmpeg kullanılır. |

</div>

### 6.4. Kalıcı veri

| Varlık | Temel alanlar |
|---|---|
| User | id, email (benzersiz), password_hash, role, plan, status, failed_login_count, locked_until |
| BrandProfile | user_id (benzersiz), business_name, sector, audience, tone, cta, banned_words |
| SocialAccount | id, user_id, platform, platform_account_id, handle, token_encrypted, token_expires_at, **(v2.0)** refresh_token_encrypted, scopes, visibility_limit |
| VideoProject | id, user_id, series_run_id (isteğe bağlı), topic, target_platforms, language, voice, visual_style, target_duration, status, video_path, video_duration |
| Scene | id, project_id, order, narration, visual_description |
| RenderJob | id, project_id, status, started_at, finished_at, error, **(v2.0)** plan (sahne sayısı, klip saniyesi), estimated_cost, actual_cost, progress, step |
| Caption | project_id, platform, text, hashtags |
| Series | id, user_id, name, pillar, social_account_id, days, time, language, voice, visual_style, target_duration, approval_mode, status, pause_reason |
| SeriesTopic | id, series_id, text, position, status (QUEUED, IN_PROGRESS, PUBLISHED, REMOVED; Bölüm 5.6), published_at |
| SeriesRun | id, series_id, slot_at, topic_id, status (RUNNING, COMPLETED, SKIPPED), reason, project_id, post_id |
| ScheduledPost | id, project_id, social_account_id, scheduled_at, caption_text, status, attempt_count, next_attempt_at, platform_post_id, platform_url |
| PublishAttempt | id, post_id, attempt_no, started_at, result, error_code |
| Notification | id, user_id, type, related_id, created_at, read_at |
| TrendReport **(v2.0)** | id, user_id, status (QUEUED, RUNNING, COMPLETED, FAILED), step, reason, queries, started_at, finished_at |
| TrendVideo **(v2.0)** | id, report_id, platform_video_id, title, channel, duration, views, published_at, thumbnail_url, url, analysis |
| TrendIdea **(v2.0)** | id, report_id, title, hook, outline, source_video_ids, use_count |

### 6.5. Hata yanıt biçimi ve hata kodları

```json
{ "error": { "code": "SCHEDULE_CONFLICT",
             "message": "Bu hesapta 60 dakika içinde başka bir yayın var.",
             "fields": { "scheduled_at": "SCHEDULE_CONFLICT" } } }
```

<div class="wrap" markdown="1">

| Kod | HTTP | Kaynak |
|---|---|---|
| VALIDATION_ERROR | 400 | FR-01, FR-05, FR-06, FR-07, FR-10, FR-15, FR-16, FR-17; BR-01, BR-02, BR-11, BR-12, BR-14, BR-15, BR-18 |
| SCHEDULE_OUT_OF_WINDOW | 400 | BR-05 |
| CAPTION_INVALID | 400 | BR-07 |
| BRAND_WORD_VIOLATION | 400 | BR-13 |
| INVALID_CREDENTIALS | 401 | FR-02 |
| UNAUTHENTICATED | 401 | NFR-04 |
| ACCOUNT_SUSPENDED | 403 | FR-02, FR-14 |
| FORBIDDEN | 403 | NFR-04 |
| NOT_FOUND | 404 | NFR-04 |
| EMAIL_ALREADY_EXISTS | 409 | FR-01 |
| BRAND_PROFILE_REQUIRED | 409 | FR-15 |
| ACCOUNT_ALREADY_CONNECTED | 409 | FR-04 |
| PROJECT_STATE_INVALID | 409 | FR-06, FR-07, FR-08 |
| PROJECT_HAS_ACTIVE_POSTS | 409 | FR-07 |
| QUOTA_EXCEEDED | 409 | BR-03 |
| COST_LIMIT_EXCEEDED **(v2.0)** | 409 | FR-21, BR-19 |
| TREND_LIMIT_EXCEEDED, TREND_REPORT_RUNNING **(v2.0)** | 409 | BR-21 |
| VIDEO_NOT_RENDERED, ACCOUNT_NOT_AVAILABLE, PLATFORM_NOT_TARGETED, DURATION_OUT_OF_RANGE, SCHEDULE_CONFLICT | 409 | Bölüm 5.3, 5.5 |
| POST_STATE_INVALID, CANCEL_WINDOW_CLOSED | 409 | BR-08, FR-19 |
| APPROVAL_WINDOW_CLOSED | 409 | BR-17 |
| SERIES_STATE_INVALID, SERIES_LIMIT_EXCEEDED, QUEUE_EMPTY | 409 | FR-16, BR-14 (aktifleştirmedeki saat çakışması `SCHEDULE_CONFLICT` döner) |
| QUEUE_FULL, TOPIC_DUPLICATE, TOPIC_STATE_INVALID | 409 | BR-15, Bölüm 5.6 |
| CANNOT_SUSPEND_SELF | 409 | FR-14 |
| ACCOUNT_LOCKED | 423 | BR-10 |
| AI_INVALID_OUTPUT | 502 | FR-06, BR-13 |
| AI_SERVICE_UNAVAILABLE | 503 | FR-06, FR-09, FR-17 |
| INTERNAL_ERROR | 500 | NFR-05 |

</div>

## 7. Gereksinim özeti ve izlenebilirlik

<div class="wrap" markdown="1">

| ID | Ad | Öncelik | Doğrulama | İş hedefi | User Story | Use Case |
|---|---|---|---|---|---|---|
| FR-01 | Kullanıcı kaydı | Must | T | BO-05 | US-01 | — |
| FR-02 | Giriş, çıkış, kilitleme | Must | T | BO-05 | US-02 | — |
| FR-03 | Rol tabanlı yetkilendirme | Must | T | BO-05 | US-02, US-11 | UC-01…UC-04, UC-06, UC-07, UC-09 |
| FR-04 | Sosyal hesap bağlama/kaldırma | Must | T | BO-02, BO-05 | US-03 | UC-01 |
| FR-05 | Proje oluşturma | Must | T | BO-01 | US-04 | UC-02 |
| FR-06 | Senaryo üretimi / girişi | Must | T | BO-01, BO-06 | US-04, US-12 | UC-02, UC-08 |
| FR-07 | Senaryo düzenleme | Must | T | BO-01 | US-05 | UC-02 |
| FR-08 | Video render | Must | T | BO-01, BO-04, BO-06 | US-06, US-12 | UC-03, UC-08 |
| FR-09 | Açıklama ve hashtag | Should | T | BO-01, BO-03 | US-07 | UC-04, UC-08 |
| FR-10 | Elle yayın planlama | Must | T | BO-02, BO-03 | US-08 | UC-04 |
| FR-11 | İptal / yeniden zamanlama | Must | T | BO-02 | US-09 | — |
| FR-12 | Otomatik yayınlama | Must | T | BO-03 | US-10 | UC-05 |
| FR-13 | Durum takibi ve bildirim | Should | T | BO-02 | US-06, US-10, US-15, US-16 | UC-03, UC-05, UC-08, UC-09 |
| FR-14 | Sistem yöneticisi kullanıcı yönetimi | Must | T | BO-04, BO-05 | US-11 | UC-06 |
| FR-15 | Marka profili | Must | T | BO-06 | US-12 | UC-02 |
| FR-16 | Seri oluşturma ve yönetimi | Must | T | BO-03, BO-06 | US-13 | UC-07 |
| FR-17 | Konu kuyruğu ve AI konu önerisi | Must | T | BO-03, BO-06 | US-14 | UC-07 |
| FR-18 | Otomatik seri üretimi | Must | T | BO-01, BO-03 | US-15 | UC-08 |
| FR-19 | Video onayı | Must | T | BO-06 | US-16 | UC-09 |
| FR-20 | Gerçek yapay zekâ video hattı (v2.0) | Must | T | BO-01 | CR-03 | UC-03, UC-08 |
| FR-21 | Maliyet tahmini ve sınırı (v2.0) | Must | T | BO-04 | CR-03 | UC-03, UC-08 |
| FR-22 | Gerçek platform bağlantısı ve yayını (v2.0) | Must | T (D) | BO-02, BO-05 | US-03, US-10 | UC-01, UC-05 |
| FR-23 | Trend raporu (v2.0) | Must | T | BO-01, BO-06 | CR-03 | — |
| FR-24 | Trend fikrinden video/seri konusu (v2.0) | Must | T | BO-01, BO-03 | CR-03 | UC-02, UC-07 |
| FR-25 | Çalışma modu göstergesi ve ilk kurulum rehberi (v2.0) | Should | T, I | BO-01 | CR-03 | — |
| NFR-01 | API yanıt süresi | Must | T | BO-02 | N/A | — |
| NFR-02 | Render süresi | Should | T | BO-01 | US-06 | UC-03 |
| NFR-03 | Hassas veri koruması | Must | T, I | BO-05 | US-03 | UC-01, UC-05 |
| NFR-04 | Erişim kontrolü | Must | T | BO-05 | US-02, US-11 | UC-04, UC-06, UC-09 |
| NFR-05 | Girdi doğrulama ve hata yönetimi | Must | T | BO-03, BO-05 | N/A | — |
| NFR-06 | Kalıcılık ve yeniden başlatma | Must | T | BO-03 | N/A | UC-03, UC-05, UC-08 |
| NFR-07 | Kullanılabilirlik | Should | T | BO-01 | N/A | — |
| NFR-08 | Zamanlayıcı zamanlılığı | Must | T | BO-03 | US-10, US-15 | UC-05, UC-08 |
| NFR-09 | Bakım yapılabilirlik | Should | A | — | N/A | — |
| NFR-10 | Gerçek mod maliyeti ve süresi (v2.0) | Must | T | BO-01, BO-04 | CR-03 | UC-03 |
| NFR-11 | Arayüz anlaşılırlığı ve erişilebilirliği (v2.0) | Should | T, I | BO-01 | CR-03 | — |

</div>

Toplam: 25 fonksiyonel (22 Must, 3 Should), 11 fonksiyonel olmayan (7 Must, 4 Should) gereksinim, 23 iş kuralı.

## Ek A. Değişiklik özeti

### A.4. v1.1 → v2.0: CR-03 (gerçek servisler, trend fikirleri, yeni arayüz)

Gerekçe ve etki analizi: `07_Defect_Management/CR-03_v2_Gercek_Servisler_ve_Yeni_Arayuz.md`; kararlar `03_Application/DECISIONS.md` K-79…K-85.

<div class="wrap" markdown="1">

| Değişiklik | Etkilenen öğeler |
|---|---|
| GERÇEK / DENEME çalışma modu tanımlandı; gerçek servis hatası mock ile gizlenmez; anahtarlar yalnızca yapılandırmadan; yalnızca HTTPS. | 1.3, C-01 (değişti), C-08, C-09 (yeni), FR-25 |
| Gerçek video hattı: AI sahne görselleri, açılış klibi, hareket ve geçişler, render ilerlemesi. | FR-20 (yeni), FR-08 ile ilişki, 6.3 (VideoClipProvider), 6.4 (RenderJob) |
| Maliyet tahmini ve video başı sınır (varsayılan 1,00 $). | FR-21, BR-19, NFR-10 (yeni), 6.2, 6.5 (`COST_LIMIT_EXCEEDED`) |
| Gerçek OAuth, yenileme belirteci, gerçek yükleme, görünürlük kısıtı. | FR-22, BR-23 (yeni), 2.7, 6.3, 6.4 (SocialAccount) |
| YouTube tabanlı trend raporu ve fikirden proje/seri konusu. | FR-23, FR-24, BR-20…BR-22 (yeni), 6.2, 6.3, 6.4, 6.5 |
| Arayüz sade terimlerle yeniden tasarlandı; terimler sözlüğü, ilk kurulum rehberi, erişilebilirlik ölçütleri. | 6.1, FR-25, NFR-07 (G4 eklendi), NFR-11 (yeni) |
| NFR-02'nin DENEME modunda ölçüldüğü netleştirildi; gerçek mod için NFR-10. | NFR-02, 2.6 |

</div>

### A.1. v1.0 → v1.1-taslak: işletme odaklı yeniden konumlandırma

| Değişiklik | Etkilenen öğeler |
|---|---|
| Hedef kullanıcı KOBİ'ler olarak daraltıldı; rol adları BUSINESS ve ADMIN (Sistem Yöneticisi) oldu. | 1.2, 1.3, 2.3, FR-01, FR-03, FR-14, NFR-04 |
| Marka profili eklendi; ton projeden marka profiline taşındı; yasaklı kelime kuralı eklendi. | FR-15 (yeni), FR-05, FR-06, FR-07, FR-08, FR-09; BR-12, BR-13 (yeni) |
| Ses ve görsel stil seçimi, kendi senaryosunu girme eklendi. | FR-05, FR-06(e), FR-08; BR-18 (yeni) |
| İçerik serisi, konu kuyruğu, otomatik seri üretimi ve video onayı eklendi. | FR-16…FR-19 (yeni); BR-14…BR-17 (yeni); Bölüm 5.5; Şekil 3, Şekil 4 |
| "Aktif yayın" ve BR-06 kapsamına PENDING_APPROVAL eklendi. | 1.3, BR-06, FR-04, FR-14 |
| Kalıcılık, zamanlılık ve kullanılabilirlik gereksinimleri seri işlevlerini kapsayacak şekilde genişletildi. | NFR-06, NFR-07, NFR-08; C-06 (yeni) |

### A.2. v1.1-taslak → v1.1: inceleme turu 2 düzeltmeleri

Ayrıntılar Requirements Review Bölüm 8'dedir.

<div class="wrap" markdown="1">

| Bulgu | Değişiklik | Etkilenen bölüm |
|---|---|---|
| RR-25 | Seri üretim zamanı slottan 3 saat önce yerine 24 saat önce yapıldı; onay için yeterli süre kaldı. | BR-16 |
| RR-26 | Yasaklı kelime eşleşmesi "tam kelime" yerine Türkçe ekleri kapsayan "kelime başı" eşleşmesi olarak tanımlandı ve örneklendi. | BR-13 |
| RR-27 | Seri konusu yaşam döngüsü tablosu ve `TOPIC_STATE_INVALID` eklendi; "işlenmekte olan" ifadesi durum adlarıyla değiştirildi. | BR-15, BR-17, 5.6 (yeni), 6.4, 6.5 |
| RR-28 | FR-18'in Should öncelikli FR-09'a bağımlılığı kaldırıldı; açıklama üretimi başarısız olursa yedek yayın metni tanımlandı. | FR-18 |
| RR-29 | Plan düşürüldüğünde limit üstündeki ACTIVE serilerin davranışı tanımlandı. | FR-14(d) |
| RR-30 | Sistem tarafından duraklatılan serinin kendiliğinden devam etmeyeceği yazıldı. | FR-16(b), Şekil 4 |
| RR-31 | Yasaklı kelime kontrolünün hangi profil sürümüyle yapılacağı netleştirildi. | FR-15(d), BR-13 |
| RR-32 | Elle senaryo girişinin izin verilen durumları ve "boş satır" tanımı eklendi. | FR-06(e) |
| RR-33 | Aynı hesabı kullanan serilerin saat çakışması aktifleştirmede kontrol edilecek şekilde eklendi. | FR-16(b), 6.5, Şekil 4 |
| RR-34 | Onay süresi sınırında hata kodu önceliği ve EXPIRED işaretleme gecikmesi tanımlandı. | FR-19(b), (c) |
| RR-35 | UAT'nin zamana bağlı seri senaryolarını yürütebilmesi için yalnızca yapılandırmayla açılan test modu eklendi. | C-07 (yeni), 6.2 |

</div>

### A.3. v0.1 → v1.0: inceleme turu 1 düzeltmeleri

RR-01…RR-22; ayrıntılar Requirements Review Bölüm 4'te ve Review_Evidence/SRS_v1.0.pdf Ek A'dadır.
