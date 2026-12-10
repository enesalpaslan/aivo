# Software Requirements Specification (SRS)

<div class="subtitle">AIVO — Sosyal Medya Platformları İçin AI Video Otomasyonu</div>

<div class="meta" markdown="1">

| Alan | Değer |
|---|---|
| Doküman ID | AIVO-SRS |
| Sürüm | 0.1 (inceleme öncesi taslak) |
| Tarih | 05.12.2026 |
| Durum | Requirements Review'a sunuldu |
| Hazırlayan | İşveren (Product Owner) ekibi — [Öğrenci 1], [Öğrenci 2] |
| Esas alınan standart | ISO/IEC/IEEE 29148 (uyarlanmış) |

</div>

**Revizyon geçmişi**

| Sürüm | Tarih | Açıklama | Hazırlayan |
|---|---|---|---|
| 0.1 | 05.12.2026 | İlk taslak | İşveren ekibi |

[TOC]

## 1. Giriş

### 1.1. Amaç

Bu doküman AIVO sisteminin fonksiyonel ve fonksiyonel olmayan gereksinimlerini, iş kurallarını ve sistem arabirimlerini tanımlar. Hedef okuyucular geliştirici/QA ekibi, bağımsız kabul ekibi ve ders sorumlusudur. Her gereksinim benzersiz bir ID, öncelik ve doğrulama yöntemi taşır ve test tasarımına girdi olacak biçimde ölçülebilir yazılmıştır.

### 1.2. Kapsam

AIVO; kullanıcının girdiği konu metninden yapay zekâ ile kısa video senaryosu üreten, bu senaryodan seslendirme, görsel ve altyazı içeren dikey video oluşturan ve videoyu bağlı YouTube Shorts, TikTok ve Instagram Reels hesaplarına zamanlanmış biçimde yayınlayan bir web uygulamasıdır. Kapsam ve kapsam dışı özellikler Project Vision dokümanının 7. bölümünde verilmiştir.

### 1.3. Tanımlar ve kısaltmalar

| Terim | Tanım |
|---|---|
| Proje (Video Projesi) | Bir konu metninden üretilen senaryo, video ve açıklamaları bir arada tutan kayıt. |
| Senaryo | AI tarafından üretilen, sahnelere bölünmüş video metni. |
| Sahne | Senaryonun anlatım metni ve görsel tanımı içeren birimi. |
| Render | Senaryodan seslendirme, görsel ve altyazı birleştirilerek video dosyasının üretilmesi. |
| Sosyal hesap | Kullanıcının AIVO'ya bağladığı platform hesabı. |
| Planlı yayın | Bir videonun belirli bir sosyal hesaba belirli bir zamanda yayınlanması kaydı. |
| Platform profili | Bir platform için sistemde tanımlı süre, açıklama uzunluğu ve hashtag sınırları. |
| Adaptör | Harici bir servise erişimi soyutlayan bileşen. Gerçek ve mock/sandbox uygulamaları vardır. |
| Kota | Kullanıcının planına göre bir ayda başlatabileceği render sayısı. |
| LLM / TTS | Büyük dil modeli / metinden konuşma sentezi. |
| MoSCoW | Must / Should / Could / Won't önceliklendirmesi. |

### 1.4. Referanslar

- AIVO Project Vision Document v1.0
- ISO/IEC/IEEE 29148:2018 — Requirements engineering
- ISO/IEC 25010:2023 — Product quality model
- VV Final Projesi Yönergesi, 2026–2027 Güz

### 1.5. Gereksinim yazım kuralları

- **ID:** `FR-xx` fonksiyonel, `NFR-xx` fonksiyonel olmayan gereksinim, `BR-xx` iş kuralı.
- **Öncelik:** Must (v1.0 için zorunlu), Should (v1.0'da beklenir), Could (zaman kalırsa).
- **Doğrulama yöntemi:** T = Test, I = İnceleme (Inspection), A = Analiz, D = Gösterim (Demonstration).

## 2. Genel tanım

### 2.1. Ürün perspektifi

AIVO bağımsız bir web uygulamasıdır. Harici yapay zekâ servisleri ve sosyal medya platform API'leri adaptörler arkasından kullanılır.

<figure>
<img src="diagrams/v0.1/context.svg" alt="Sistem bağlam diyagramı">
<figcaption>Şekil 1 — AIVO sistem bağlam diyagramı</figcaption>
</figure>

### 2.2. Ürün işlevleri

1. Kullanıcı kaydı, girişi ve rol tabanlı yetkilendirme
2. Sosyal medya hesabı bağlama
3. Video projesi oluşturma ve AI ile senaryo üretme/düzenleme
4. Video render etme ve kota yönetimi
5. Açıklama ve hashtag üretimi
6. Yayın planlama, iptal ve yeniden zamanlama
7. Otomatik yayınlama ve yeniden deneme
8. Durum takibi ve bildirimler
9. Yönetici kullanıcı yönetimi

### 2.3. Kullanıcı sınıfları

| Sınıf | Açıklama | Yetkiler |
|---|---|---|
| İçerik Üreticisi | Kayıt olan her kullanıcı varsayılan olarak bu roldedir. | Yalnızca kendi projeleri, sosyal hesapları, yayınları ve bildirimleri. |
| Yönetici | Kurulumda oluşturulur. | Kullanıcı yönetimi. |

### 2.4. Çalışma ortamı

Sunucu tarafı tek bir makinede çalışabilen bir web uygulaması, ilişkisel veritabanı ve dosya sistemi tabanlı medya deposundan oluşur. İstemci olarak güncel Chrome ve Firefox desteklenir.

### 2.5. Tasarım ve uygulama kısıtları

- C-01: Harici servisler (LLM, TTS, görsel, platform) adaptör arayüzü arkasında olmalı ve yapılandırma ile mock/sandbox uygulamasına geçilebilmelidir.
- C-02: Gizli bilgiler (API anahtarları, şifreleme anahtarı) kaynak kodda veya depoda bulunmamalı; ortam değişkenleriyle verilmelidir.
- C-03: Kaynak kod ve testler GitHub'da tutulmalıdır.
- C-04: Zamanlar veritabanında UTC saklanır, arayüzde Europe/Istanbul gösterilir.

### 2.6. Referans test ortamı

Performans ve zamanlama gereksinimleri şu ortamda ölçülür: tek makine (en az 4 çekirdek, 8 GB RAM), uygulama ve veritabanı aynı makinede, tüm harici servisler mock/sandbox adaptörde. Test verisi: 50 kullanıcı, 1.000 proje, 2.000 planlı yayın.

### 2.7. Varsayımlar ve bağımlılıklar

Project Vision Bölüm 9 geçerlidir.

## 3. Fonksiyonel gereksinimler

<div class="req" markdown="1">

| FR-01 | Kullanıcı kaydı |
|---|---|
| Açıklama | Sistem, e-posta ve parola ile yeni kullanıcı kaydı oluşturmalıdır. E-posta geçerli biçimde ve sistemde benzersiz olmalı, parola BR-11'e uymalıdır. Yeni kullanıcının rolü İçerik Üreticisi, planı Free olmalıdır. Hatalı girdide kayıt oluşturulmamalı ve alan bazlı hata mesajı dönmelidir. |
| Öncelik | Must |
| Doğrulama | T |
| İlgili | BR-11 |

</div>

<div class="req" markdown="1">

| FR-02 | Giriş, çıkış ve hesap kilitleme |
|---|---|
| Açıklama | Sistem, doğru e-posta/parola ile girişte oturum belirteci (token) üretmelidir. Ardışık başarısız girişlerde BR-10 uygulanmalıdır. Kullanıcı çıkış yaptığında belirteç geçersiz olmalıdır. |
| Öncelik | Must |
| Doğrulama | T |
| İlgili | BR-10 |

</div>

<div class="req" markdown="1">

| FR-03 | Rol tabanlı yetkilendirme |
|---|---|
| Açıklama | Sistem, korumalı tüm işlemlerde kimlik doğrulaması istemeli ve kullanıcının yalnızca kendi kaynaklarına erişmesine izin vermelidir. Yönetim işlemleri yalnızca Yönetici rolüne açık olmalıdır. |
| Öncelik | Must |
| Doğrulama | T |

</div>

<div class="req" markdown="1">

| FR-04 | Sosyal medya hesabı bağlama ve kaldırma |
|---|---|
| Açıklama | Sistem, kullanıcının YouTube, TikTok ve Instagram hesaplarını platform adaptörü üzerinden OAuth yetkilendirme akışıyla bağlamasına izin vermelidir. Erişim belirteci şifreli saklanmalı ve son geçerlilik zamanı tutulmalıdır. Aynı platform hesabı aynı kullanıcıya ikinci kez bağlanamamalıdır. Kullanıcı bağlı hesabı kaldırabilmelidir; kaldırılan hesaba ait planlı yayınlar iptal edilmelidir. |
| Öncelik | Must |
| Doğrulama | T |

</div>

<div class="req" markdown="1">

| FR-05 | Video projesi oluşturma |
|---|---|
| Açıklama | Sistem; konu metni (BR-01), en az bir hedef platform, dil (TR/EN), ton (Bilgilendirici / Eğlenceli / İkna edici) ve hedef süre (BR-02) girilerek video projesi oluşturulmasına izin vermelidir. Proje DRAFT durumunda kaydedilmelidir. |
| Öncelik | Must |
| Doğrulama | T |
| İlgili | BR-01, BR-02 |

</div>

<div class="req" markdown="1">

| FR-06 | AI ile senaryo üretimi |
|---|---|
| Açıklama | Sistem, DRAFT veya SCRIPT_READY durumundaki proje için LLM adaptörü aracılığıyla başlık ve 3–8 sahneden oluşan senaryo üretmelidir. Her sahne bir anlatım metni ve bir görsel tanımı içermelidir. Başarılı üretimde proje SCRIPT_READY olmalıdır. AI servisi hata verirse veya yanıt vermezse proje önceki durumunda kalmalı ve kullanıcıya hata mesajı gösterilmelidir. |
| Öncelik | Must |
| Doğrulama | T |

</div>

<div class="req" markdown="1">

| FR-07 | Senaryo düzenleme |
|---|---|
| Açıklama | Sistem, kullanıcının senaryodaki sahne metinlerini düzenlemesine, sahne eklemesine ve silmesine izin vermelidir. Sahne sayısı 3–8, sahne anlatım metni 1–300 karakter olmalıdır. RENDERED durumundaki bir projede düzenleme yapılırsa proje SCRIPT_READY durumuna dönmeli ve mevcut video geçersiz sayılmalıdır. Aktif planlı yayını olan projenin senaryosu düzenlenemez. |
| Öncelik | Must |
| Doğrulama | T |

</div>

<div class="req" markdown="1">

| FR-08 | Video render |
|---|---|
| Açıklama | Sistem, SCRIPT_READY veya RENDER_FAILED durumundaki proje için render işini kota kontrolünden (BR-03) sonra arka planda başlatmalıdır. Render; her sahne için TTS seslendirme ve görsel üretimi, sahne anlatımından altyazı ve bunların birleştirilmesini kapsar. Çıktı 1080×1920 çözünürlükte MP4 dosyası olmalıdır. Başarılı render sonunda proje RENDERED olmalı ve videonun gerçek süresi kaydedilmelidir; hata durumunda proje RENDER_FAILED olmalıdır. |
| Öncelik | Must |
| Doğrulama | T |
| İlgili | BR-03 |

</div>

<div class="req" markdown="1">

| FR-09 | Açıklama ve hashtag üretimi |
|---|---|
| Açıklama | Sistem, projenin hedef platformlarının her biri için AI ile açıklama ve hashtag önerisi üretmelidir. Kullanıcı önerileri düzenleyebilmeli; kaydedilen açıklama ve hashtag'ler BR-07'ye uymalıdır. |
| Öncelik | Should |
| Doğrulama | T |
| İlgili | BR-07 |

</div>

<div class="req" markdown="1">

| FR-10 | Yayın planlama |
|---|---|
| Açıklama | Sistem, kullanıcının RENDERED durumundaki bir projenin videosunu bağlı bir sosyal hesaba belirli bir tarih-saatte yayınlanmak üzere planlamasına izin vermelidir. Planlama isteği Bölüm 5.3'teki karar tablosuna göre değerlendirilmeli; kabul edilen istek SCHEDULED durumunda kaydedilmeli, reddedilen istek için ilgili hata kodu dönmelidir. |
| Öncelik | Must |
| Doğrulama | T |
| İlgili | BR-04, BR-05, BR-06, BR-07 |

</div>

<div class="req" markdown="1">

| FR-11 | Planlı yayın iptali ve yeniden zamanlama |
|---|---|
| Açıklama | Sistem, SCHEDULED durumundaki bir yayının BR-08 koşulu sağlandığında iptal edilmesine veya yeni bir zamana taşınmasına izin vermelidir. Yeni zaman BR-05 ve BR-06'ya uymalıdır. |
| Öncelik | Must |
| Doğrulama | T |
| İlgili | BR-05, BR-06, BR-08 |

</div>

<div class="req" markdown="1">

| FR-12 | Otomatik yayınlama ve yeniden deneme |
|---|---|
| Açıklama | Zamanlayıcı, zamanı gelen SCHEDULED yayınları platform adaptörü aracılığıyla yüklemelidir. Başarılı yüklemede yayın PUBLISHED olmalı ve platformun döndürdüğü gönderi kimliği/URL'si kaydedilmelidir. Hata durumunda BR-09 uygulanmalıdır. |
| Öncelik | Must |
| Doğrulama | T |
| İlgili | BR-09 |

</div>

<div class="req" markdown="1">

| FR-13 | Durum takibi ve bildirimler |
|---|---|
| Açıklama | Sistem, kullanıcının projelerini ve yayınlarını durum, platform ve tarih aralığına göre filtrelenebilir biçimde listelemelidir. Render tamamlandığında/başarısız olduğunda ve yayın başarılı/başarısız olduğunda kullanıcıya uygulama içi bildirim oluşturulmalıdır. Kullanıcı bildirimleri okundu olarak işaretleyebilmelidir. |
| Öncelik | Should |
| Doğrulama | T |

</div>

<div class="req" markdown="1">

| FR-14 | Yönetici kullanıcı yönetimi |
|---|---|
| Açıklama | Sistem, Yöneticinin kullanıcıları listelemesine, bir kullanıcıyı askıya almasına veya yeniden aktifleştirmesine ve kullanıcının planını (Free/Pro) değiştirmesine izin vermelidir. Askıya alınan kullanıcı giriş yapamamalıdır. |
| Öncelik | Must |
| Doğrulama | T |

</div>

## 4. Fonksiyonel olmayan gereksinimler

<div class="req" markdown="1">

| NFR-01 | API yanıt süresi (Performans verimliliği) |
|---|---|
| Açıklama | Referans test ortamında 20 eş zamanlı sanal kullanıcı altında, proje listeleme ve proje detay isteklerinin %95'i 2 saniye içinde tamamlanmalıdır. |
| Ölçüm | k6 / Locust ile yük testi; p95 yanıt süresi. |
| Öncelik | Must |
| Doğrulama | T |

</div>

<div class="req" markdown="1">

| NFR-02 | Render süresi (Performans verimliliği) |
|---|---|
| Açıklama | Referans test ortamında mock adaptörlerle 60 saniyelik bir videonun render süresi hızlı olmalıdır. |
| Öncelik | Should |
| Doğrulama | T |

</div>

<div class="req" markdown="1">

| NFR-03 | Hassas veri koruması (Güvenlik) |
|---|---|
| Açıklama | Parolalar tek yönlü, tuzlu bir algoritma (bcrypt veya Argon2) ile saklanmalıdır. Sosyal hesap erişim belirteçleri AES-256-GCM veya eşdeğeri ile şifreli saklanmalıdır. Parola ve belirteçler API yanıtlarında ve log kayıtlarında yer almamalıdır. |
| Öncelik | Must |
| Doğrulama | T, I |

</div>

<div class="req" markdown="1">

| NFR-04 | Erişim kontrolü (Güvenlik) |
|---|---|
| Açıklama | Kimlik doğrulaması olmayan istekler korumalı uç noktalarda 401, yetkisiz istekler 403 ile reddedilmelidir. Bir kullanıcı başka bir kullanıcının kaynağına erişememelidir. |
| Öncelik | Must |
| Doğrulama | T |

</div>

<div class="req" markdown="1">

| NFR-05 | Girdi doğrulama ve hata yönetimi (Güvenilirlik) |
|---|---|
| Açıklama | Tüm girdiler sunucu tarafında doğrulanmalıdır. Hatalı girdide 400 ve Bölüm 6.5'teki biçimde hata yanıtı dönmelidir. Beklenmeyen hatalarda 500 yanıtı yığın izi (stack trace) içermemelidir. Harici servis hataları uygulamanın çökmesine yol açmamalıdır. |
| Öncelik | Must |
| Doğrulama | T |

</div>

<div class="req" markdown="1">

| NFR-06 | Kalıcılık (Güvenilirlik) |
|---|---|
| Açıklama | Kullanıcı, proje, sosyal hesap, planlı yayın ve bildirim verileri ilişkisel veritabanında saklanmalı; uygulama yeniden başlatıldığında kaybolmamalıdır. |
| Öncelik | Must |
| Doğrulama | T |

</div>

<div class="req" markdown="1">

| NFR-07 | Kullanılabilirlik |
|---|---|
| Açıklama | Sistemi ilk kez kullanan en az 3 katılımcının, (1) kayıt olup proje oluşturma, (2) senaryo üretip render başlatma, (3) yayın planlama görevlerinin en az %80'ini yardım almadan tamamlaması gerekir. Kullanıcı arayüzü kolay anlaşılır olmalıdır. |
| Ölçüm | Görev tamamlama oranı, görev süresi, hata sayısı, katılımcı geri bildirimi. |
| Öncelik | Should |
| Doğrulama | T |

</div>

<div class="req" markdown="1">

| NFR-08 | Zamanlayıcı zamanlılığı (Güvenilirlik) |
|---|---|
| Açıklama | Planlı bir yayının ilk yükleme denemesi, planlanan zamandan en geç 2 dakika sonra başlamalıdır. |
| Öncelik | Must |
| Doğrulama | T |

</div>

<div class="req" markdown="1">

| NFR-09 | Bakım yapılabilirlik |
|---|---|
| Açıklama | Uygulama kodunda statement coverage en az %80, branch coverage en az %70 olmalıdır. Statik analizde fonksiyon başına cyclomatic complexity 10'u aşmamalıdır. |
| Öncelik | Should |
| Doğrulama | A |

</div>

## 5. İş kuralları

### 5.1. Kurallar

| ID | Kural |
|---|---|
| BR-01 | Konu metni 10–500 karakter olmalıdır. |
| BR-02 | Hedef süre en az 15 saniye ve seçilen hedef platformların azami sürelerinin en küçüğü kadar olmalıdır. |
| BR-03 | Aylık render kotası Free planda 10, Pro planda 100'dür. Kota her ayın başında sıfırlanır. Kotası dolan kullanıcının render isteği reddedilir. |
| BR-04 | Render edilen videonun gerçek süresi, yayınlanacağı platformun profilindeki asgari–azami süre aralığında olmalıdır. |
| BR-05 | Yayın zamanı en erken şimdiki zamandan 15 dakika sonra, en geç 30 gün sonra olabilir. |
| BR-06 | Aynı sosyal hesaptaki iki yayın arasında en az 60 dakika olmalıdır. |
| BR-07 | Yayın metni (açıklama + hashtag'ler) platform profilindeki azami uzunluğu aşamaz; en fazla 30 hashtag olabilir. |
| BR-08 | Planlı yayın, planlanan zamandan en az 5 dakika öncesine kadar iptal edilebilir veya yeniden zamanlanabilir. |
| BR-09 | Geçici hatalarda (zaman aşımı, 5xx, 429) en fazla 3 yeniden deneme yapılır; denemeler arası 1, 5 ve 15 dakika beklenir. Kalıcı hatalarda (diğer 4xx, geçersiz belirteç) yeniden deneme yapılmaz ve yayın FAILED olur. |
| BR-10 | Ardışık 5 başarısız girişte hesap 15 dakika kilitlenir. Başarılı giriş sayacı sıfırlar. |
| BR-11 | Parola 8–64 karakter olmalı; en az bir büyük harf, bir küçük harf ve bir rakam içermelidir. |

### 5.2. Platform profilleri

Değerler sistem yapılandırmasıdır; gerçek platform limitleri değişebilir.

| Platform | Asgari süre (sn) | Azami süre (sn) | Yayın metni azami uzunluğu | Azami hashtag |
|---|---|---|---|---|
| YOUTUBE_SHORTS | 15 | 60 | 100 | 30 |
| TIKTOK | 15 | 180 | 2200 | 30 |
| INSTAGRAM_REELS | 15 | 90 | 2200 | 30 |

### 5.3. Yayın planlama karar tablosu (FR-10)

Koşullar yukarıdan aşağıya değerlendirilir; ilk sağlanmayan koşulun hata kodu döner.

<div class="dt" markdown="1">

| Koşul / Eylem | R1 | R2 | R3 | R4 | R5 | R6 | R7 |
|---|---|---|---|---|---|---|---|
| C1 Proje RENDERED | H | E | E | E | E | E | E |
| C2 Sosyal hesap bağlı ve belirteci geçerli | – | H | E | E | E | E | E |
| C3 Video süresi platform profiline uygun (BR-04) | – | – | H | E | E | E | E |
| C4 Yayın zamanı pencere içinde (BR-05) | – | – | – | H | E | E | E |
| C5 Aynı hesapta çakışma yok (BR-06) | – | – | – | – | H | E | E |
| C6 Yayın metni geçerli (BR-07) | – | – | – | – | – | H | E |
| **Sonuç** | VIDEO_<wbr>NOT_<wbr>RENDERED | ACCOUNT_<wbr>NOT_<wbr>AVAILABLE | DURATION_<wbr>OUT_<wbr>OF_<wbr>RANGE | SCHEDULE_<wbr>OUT_<wbr>OF_<wbr>WINDOW | SCHEDULE_<wbr>CONFLICT | CAPTION_<wbr>INVALID | **Kabul → SCHEDULED** |

</div>

E = Evet, H = Hayır, – = Önemsiz.

### 5.4. Durum diyagramları

<figure>
<img src="diagrams/v0.1/project_states.svg" alt="Proje durum diyagramı">
<figcaption>Şekil 2 — Video projesi durumları</figcaption>
</figure>

<figure>
<img src="diagrams/v0.1/post_states.svg" alt="Planlı yayın durum diyagramı">
<figcaption>Şekil 3 — Planlı yayın durumları</figcaption>
</figure>

## 6. Sistem arabirimleri

### 6.1. Kullanıcı arabirimi

Web arayüzü en az şu ekranları içerir: Kayıt / Giriş, Pano (projeler ve yayınlar listesi), Proje oluşturma, Senaryo düzenleme, Video önizleme, Yayın planlama, Sosyal hesaplar, Bildirimler, Yönetici – Kullanıcılar.

### 6.2. REST API

İstek ve yanıtlar JSON'dur. Belirteç `Authorization: Bearer <token>` başlığıyla gönderilir. Aşağıdaki uç noktalar yol göstericidir; geliştirici ekip adlandırmayı değiştirebilir ancak işlevleri korumalıdır.

| Metot | Yol | İşlev | FR |
|---|---|---|---|
| POST | /api/auth/register | Kayıt | FR-01 |
| POST | /api/auth/login | Giriş | FR-02 |
| POST | /api/auth/logout | Çıkış | FR-02 |
| GET / POST | /api/social-accounts | Bağlı hesapları listele / bağlamayı başlat | FR-04 |
| DELETE | /api/social-accounts/{id} | Hesap bağlantısını kaldır | FR-04 |
| POST / GET | /api/projects | Proje oluştur / listele | FR-05, FR-13 |
| GET | /api/projects/{id} | Proje detayı | FR-13 |
| POST | /api/projects/{id}/script | Senaryo üret | FR-06 |
| PUT | /api/projects/{id}/script | Senaryoyu güncelle | FR-07 |
| POST | /api/projects/{id}/render | Render başlat | FR-08 |
| POST / PUT | /api/projects/{id}/captions | Açıklama üret / güncelle | FR-09 |
| POST / GET | /api/posts | Yayın planla / listele | FR-10, FR-13 |
| PATCH | /api/posts/{id} | Yeniden zamanla | FR-11 |
| POST | /api/posts/{id}/cancel | İptal et | FR-11 |
| GET | /api/notifications | Bildirimleri listele | FR-13 |
| GET / PATCH | /api/admin/users[/{id}] | Kullanıcı listele / durum-plan değiştir | FR-14 |

### 6.3. Harici servis arabirimleri

| Adaptör | İşlem | Girdi | Çıktı | Test uygulaması |
|---|---|---|---|---|
| ScriptGenerator (LLM) | generate_script | konu, dil, ton, hedef süre | başlık, sahne listesi | Mock: deterministik senaryo; hata/zaman aşımı enjekte edilebilir |
| CaptionGenerator (LLM) | generate_caption | senaryo, platform | açıklama, hashtag listesi | Mock |
| SpeechSynthesizer (TTS) | synthesize | metin, dil | ses dosyası, süre | Mock: sessiz ses, metin uzunluğuna bağlı süre |
| VisualProvider | get_visual | görsel tanımı | görsel dosyası | Mock: düz renkli görsel |
| PlatformPublisher | connect, upload | belirteç, video, metin | gönderi kimliği/URL | Sandbox: başarı, geçici hata, kalıcı hata enjekte edilebilir |

### 6.4. Kalıcı veri

Ana varlıklar: User, SocialAccount, VideoProject, Scene, RenderJob, Caption, ScheduledPost, PublishAttempt, Notification.

### 6.5. Hata yanıt biçimi

```json
{ "error": { "code": "SCHEDULE_CONFLICT", "message": "Bu hesapta 60 dakika içinde başka bir yayın var.", "fields": {} } }
```

| Kod | HTTP | Kaynak |
|---|---|---|
| VALIDATION_ERROR | 400 | Biçim/aralık hataları |
| UNAUTHENTICATED | 401 | FR-03 |
| FORBIDDEN | 403 | FR-03 |
| NOT_FOUND | 404 | — |
| ACCOUNT_LOCKED | 423 | BR-10 |
| QUOTA_EXCEEDED | 409 | BR-03 |
| VIDEO_NOT_RENDERED, ACCOUNT_NOT_AVAILABLE, DURATION_OUT_OF_RANGE, SCHEDULE_OUT_OF_WINDOW, SCHEDULE_CONFLICT, CAPTION_INVALID | 409 / 400 | Bölüm 5.3 |
| AI_SERVICE_UNAVAILABLE | 503 | FR-06 |

## 7. Gereksinim özeti

| ID | Ad | Öncelik | Doğrulama |
|---|---|---|---|
| FR-01 | Kullanıcı kaydı | Must | T |
| FR-02 | Giriş, çıkış, kilitleme | Must | T |
| FR-03 | Rol tabanlı yetkilendirme | Must | T |
| FR-04 | Sosyal hesap bağlama | Must | T |
| FR-05 | Proje oluşturma | Must | T |
| FR-06 | AI senaryo üretimi | Must | T |
| FR-07 | Senaryo düzenleme | Must | T |
| FR-08 | Video render | Must | T |
| FR-09 | Açıklama ve hashtag | Should | T |
| FR-10 | Yayın planlama | Must | T |
| FR-11 | İptal / yeniden zamanlama | Must | T |
| FR-12 | Otomatik yayınlama | Must | T |
| FR-13 | Durum takibi ve bildirim | Should | T |
| FR-14 | Yönetici kullanıcı yönetimi | Must | T |
| NFR-01 | API yanıt süresi | Must | T |
| NFR-02 | Render süresi | Should | T |
| NFR-03 | Hassas veri koruması | Must | T, I |
| NFR-04 | Erişim kontrolü | Must | T |
| NFR-05 | Girdi doğrulama ve hata yönetimi | Must | T |
| NFR-06 | Kalıcılık | Must | T |
| NFR-07 | Kullanılabilirlik | Should | T |
| NFR-08 | Zamanlayıcı zamanlılığı | Must | T |
| NFR-09 | Bakım yapılabilirlik | Should | A |
