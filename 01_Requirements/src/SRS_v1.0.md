# Software Requirements Specification (SRS)

<div class="subtitle">AIVO — Sosyal Medya Platformları İçin AI Video Otomasyonu</div>

<div class="meta" markdown="1">

| Alan | Değer |
|---|---|
| Doküman ID | AIVO-SRS |
| Sürüm | 1.0 (inceleme sonrası) |
| Tarih | 05.12.2026 |
| Durum | Onaylandı — geliştirmeye esas sürüm |
| Hazırlayan | İşveren (Product Owner) ekibi — [Öğrenci 1], [Öğrenci 2] |
| Esas alınan standart | ISO/IEC/IEEE 29148 (uyarlanmış), ürün kalitesi için ISO/IEC 25010 |
| İlgili dokümanlar | Project Vision v1.0, User Stories v1.0, Use Case Specs v1.0, Requirements Review v1.0 |

</div>

**Revizyon geçmişi**

| Sürüm | Tarih | Açıklama | Hazırlayan |
|---|---|---|---|
| 0.1 | 05.12.2026 | İlk taslak (Review_Evidence/SRS_v0.1.pdf olarak korunur) | İşveren ekibi |
| 1.0 | 05.12.2026 | Requirements Review bulguları RR-01…RR-22 doğrultusunda düzeltildi (Ek A) | İşveren ekibi |

[TOC]

## 1. Giriş

### 1.1. Amaç

Bu doküman AIVO sisteminin fonksiyonel ve fonksiyonel olmayan gereksinimlerini, iş kurallarını ve sistem arabirimlerini tanımlar. Hedef okuyucular geliştirici/QA ekibi, bağımsız kabul ekibi ve ders sorumlusudur. Her gereksinim benzersiz bir ID, öncelik, doğrulama yöntemi ve kaynak (iş hedefi / user story) taşır; test tasarımına doğrudan girdi olacak biçimde ölçülebilir ve tek anlamlı yazılmıştır.

### 1.2. Kapsam

AIVO; kullanıcının girdiği konu metninden yapay zekâ ile kısa video senaryosu üreten, bu senaryodan seslendirme, görsel ve gömülü altyazı içeren dikey video oluşturan ve videoyu bağlı YouTube Shorts, TikTok ve Instagram Reels hesaplarına zamanlanmış biçimde yayınlayan bir web uygulamasıdır.

Kapsam ve kapsam dışı özellikler Project Vision Bölüm 7'de verilmiştir. Ayrıca şunlar v1.0 kapsamı dışındadır: parola sıfırlama (e-posta gönderimi gerektirir), anında (zamanlamasız) yayın, iki aşamalı kimlik doğrulama.

### 1.3. Tanımlar ve kısaltmalar

| Terim | Tanım |
|---|---|
| Proje (Video Projesi) | Bir konu metninden üretilen senaryo, video ve açıklamaları bir arada tutan, tek bir kullanıcıya ait kayıt. |
| Senaryo | AI tarafından üretilen ve kullanıcı tarafından düzenlenebilen; başlık ve sahnelerden oluşan video metni. |
| Sahne | Senaryonun bir anlatım metni ve bir görsel tanımı içeren birimi. |
| Render / Render işi | Senaryodan seslendirme, görsel ve altyazı birleştirilerek video dosyasının üretilmesi; her başlatma bir RenderJob kaydıdır. |
| Sosyal hesap | Kullanıcının AIVO'ya bağladığı platform hesabı (durum: ACTIVE veya EXPIRED). |
| Planlı yayın | Bir projenin videosunun belirli bir sosyal hesaba belirli bir zamanda yayınlanması kaydı (ScheduledPost). |
| Aktif yayın | Durumu SCHEDULED, RETRY_WAIT veya PUBLISHING olan planlı yayın. |
| Yayın metni | Platforma gönderilen metin: açıklama + (varsa) bir boşluk + boşlukla ayrılmış hashtag'ler. |
| Platform profili | Bir platform için sistemde tanımlı süre, yayın metni uzunluğu ve hashtag sınırları (Bölüm 5.2). |
| Adaptör | Harici bir servise erişimi soyutlayan bileşen; gerçek ve mock/sandbox uygulamaları vardır. |
| Kota | Kullanıcının planına göre bir takvim ayında başlatabileceği render işi sayısı. |
| Sunucu zamanı | İsteğin sunucuda işlendiği andaki saat; tüm zaman kuralları buna göre değerlendirilir. |
| LLM / TTS | Büyük dil modeli / metinden konuşma sentezi. |
| MoSCoW | Must / Should / Could / Won't önceliklendirmesi. |

### 1.4. Referanslar

- AIVO Project Vision Document v1.0
- ISO/IEC/IEEE 29148:2018 — Requirements engineering
- ISO/IEC 25010:2023 — Product quality model
- VV Final Projesi Yönergesi, 2026–2027 Güz

### 1.5. Gereksinim yazım kuralları

- **ID:** `FR-xx` fonksiyonel, `NFR-xx` fonksiyonel olmayan gereksinim, `BR-xx` iş kuralı. ID'ler silinse bile yeniden kullanılmaz.
- **Öncelik:** Must (v1.0 için zorunlu), Should (v1.0'da beklenir; eksikliği kabul kararında gerekçelendirilir), Could (zaman kalırsa).
- **Doğrulama yöntemi:** T = Test, I = İnceleme (Inspection), A = Analiz, D = Gösterim (Demonstration).
- **Kaynak:** Gereksinimin dayandığı iş hedefi (BO, Project Vision 6.1) ve user story (US).
- Sayısal aralıklar aksi belirtilmedikçe **sınırlar dâhil** yorumlanır.

## 2. Genel tanım

### 2.1. Ürün perspektifi

AIVO bağımsız bir web uygulamasıdır. Harici yapay zekâ servisleri ve sosyal medya platform API'leri adaptörler arkasından kullanılır; uzun süren işler (render, yayın) arka plan iş kuyruğunda yürütülür.

<figure>
<img src="diagrams/v1.0/context.svg" alt="Sistem bağlam diyagramı">
<figcaption>Şekil 1 — AIVO sistem bağlam diyagramı</figcaption>
</figure>

### 2.2. Ürün işlevleri

1. Kullanıcı kaydı, girişi ve rol tabanlı yetkilendirme (FR-01…FR-03)
2. Sosyal medya hesabı bağlama (FR-04)
3. Video projesi oluşturma ve AI ile senaryo üretme/düzenleme (FR-05…FR-07)
4. Video render etme ve kota yönetimi (FR-08)
5. Açıklama ve hashtag üretimi (FR-09)
6. Yayın planlama, iptal ve yeniden zamanlama (FR-10, FR-11)
7. Otomatik yayınlama ve yeniden deneme (FR-12)
8. Durum takibi ve bildirimler (FR-13)
9. Yönetici kullanıcı yönetimi (FR-14)

### 2.3. Kullanıcı sınıfları

| Sınıf | Açıklama | Yetkiler |
|---|---|---|
| İçerik Üreticisi (CREATOR) | Kayıt olan her kullanıcı bu roldedir. Plan: Free (varsayılan) veya Pro. | Yalnızca kendi projeleri, sosyal hesapları, yayınları ve bildirimleri üzerinde işlem. Yönetim işlemlerine erişemez. |
| Yönetici (ADMIN) | Kurulumda seed/komut ile oluşturulur; kayıt ekranından oluşturulamaz. | Yalnızca yönetim işlemleri (FR-14). v1.0'da içerik üretim işlevlerini kullanmaz. |

### 2.4. Çalışma ortamı

Sunucu tarafı tek bir makinede çalışabilen bir web uygulaması, ilişkisel veritabanı ve dosya sistemi tabanlı medya deposundan oluşur. İstemci olarak Chrome ve Firefox'un güncel kararlı sürümleri desteklenir.

### 2.5. Tasarım ve uygulama kısıtları

- C-01: Harici servisler (LLM, TTS, görsel, platform) adaptör arayüzü arkasında olmalı ve yapılandırma ile mock/sandbox uygulamasına geçilebilmelidir. Mock/sandbox adaptörler hata ve zaman aşımı enjeksiyonunu desteklemelidir.
- C-02: Gizli bilgiler (API anahtarları, şifreleme anahtarı, oturum imza anahtarı) kaynak kodda veya depoda bulunmamalı; ortam değişkenleriyle verilmelidir.
- C-03: Kaynak kod ve testler GitHub'da tutulmalıdır.
- C-04: Zamanlar veritabanında UTC saklanır; arayüzde ve takvim ayı hesaplarında Europe/Istanbul saat dilimi kullanılır.
- C-05: Platform profili değerleri kod içine gömülmemeli, yapılandırmadan okunmalıdır.

### 2.6. Referans test ortamı

Performans ve zamanlama gereksinimleri şu ortamda ölçülür: tek makine (en az 4 çekirdek, 8 GB RAM), uygulama, veritabanı ve iş kuyruğu aynı makinede, tüm harici servisler mock/sandbox adaptörde (gecikme enjeksiyonu kapalı). Test verisi: 50 kullanıcı, 1.000 proje, 2.000 planlı yayın. Ölçüm aracı ve sürümü test raporunda belirtilir.

### 2.7. Varsayımlar ve bağımlılıklar

Project Vision Bölüm 9 geçerlidir. Ek olarak: Mock TTS adaptörü, sahne süresini anlatım metninin kelime sayısıyla orantılı ve deterministik üretir (öneri: kelime başına 0,4 sn); böylece video süresine bağlı kurallar tekrarlanabilir biçimde test edilebilir.

## 3. Fonksiyonel gereksinimler

<div class="req" markdown="1">

| FR-01 | Kullanıcı kaydı |
|---|---|
| Açıklama | Sistem; e-posta ve parola ile yeni kullanıcı kaydı oluşturmalıdır. (a) E-posta geçerli biçimde (`yerel@alan.uzantı`, en fazla 254 karakter) olmalı ve büyük/küçük harf duyarsız olarak sistemde benzersiz olmalıdır; aksi hâlde `VALIDATION_ERROR` veya `EMAIL_ALREADY_EXISTS` dönmelidir. (b) Parola BR-11'e uymalıdır. (c) Yeni kullanıcının rolü CREATOR, planı Free, durumu ACTIVE olmalıdır. (d) Hatalı girdide kayıt oluşturulmamalı, hatalı alanlar yanıtta `fields` içinde belirtilmelidir. |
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
| Açıklama | Sistem, kayıt ve giriş dışındaki tüm işlemlerde geçerli oturum belirteci istemelidir. CREATOR yalnızca kendi kaynakları üzerinde içerik işlemleri yapabilmeli, yönetim uç noktalarına erişememelidir. ADMIN yalnızca yönetim uç noktalarını kullanabilmelidir. Yanıt kodları NFR-04'te tanımlıdır. |
| Öncelik | Must |
| Doğrulama | T |
| Kaynak | BO-05; US-02, US-11 |

</div>

<div class="req" markdown="1">

| FR-04 | Sosyal medya hesabı bağlama ve kaldırma |
|---|---|
| Açıklama | (a) Sistem, CREATOR'ın YOUTUBE_SHORTS, TIKTOK veya INSTAGRAM_REELS platformundaki bir hesabı platform adaptörü üzerinden OAuth 2.0 yetkilendirme kodu akışıyla bağlamasına izin vermelidir; geri dönüşte `state` parametresi doğrulanmalı, uyuşmazlıkta bağlantı oluşturulmamalıdır. (b) Erişim belirteci şifreli (NFR-03), son geçerlilik zamanıyla birlikte saklanmalıdır. Son geçerlilik zamanı geçmiş hesabın durumu EXPIRED kabul edilmelidir. (c) Bir platform hesabı (platform + platform hesap kimliği) sistem genelinde yalnızca bir AIVO kullanıcısına bağlı olabilir: hesap ACTIVE olarak bağlıysa `ACCOUNT_ALREADY_CONNECTED` dönmeli; aynı kullanıcıya EXPIRED olarak bağlıysa yeniden bağlama belirteci güncellemeli ve hesabı ACTIVE yapmalıdır. (d) CREATOR bağlı hesabı kaldırabilmelidir; kaldırılan hesaba ait SCHEDULED ve RETRY_WAIT durumundaki yayınlar CANCELLED olmalı ve her biri için bildirim oluşturulmalıdır. |
| Öncelik | Must |
| Doğrulama | T |
| Kaynak | BO-02, BO-05; US-03 |

</div>

<div class="req" markdown="1">

| FR-05 | Video projesi oluşturma |
|---|---|
| Açıklama | Sistem, CREATOR'ın şu girdilerle proje oluşturmasına izin vermelidir: konu metni (BR-01); 1–3 farklı hedef platform (YOUTUBE_SHORTS, TIKTOK, INSTAGRAM_REELS); dil (TR, EN); ton (INFORMATIVE, ENTERTAINING, PERSUASIVE); hedef süre (BR-02). Geçerli istekte proje DRAFT durumunda kaydedilmeli, geçersiz istekte kayıt oluşturulmadan `VALIDATION_ERROR` dönmelidir. |
| Öncelik | Must |
| Doğrulama | T |
| İlgili kural | BR-01, BR-02 |
| Kaynak | BO-01; US-04 |

</div>

<div class="req" markdown="1">

| FR-06 | AI ile senaryo üretimi |
|---|---|
| Açıklama | (a) Sistem, DRAFT veya SCRIPT_READY durumundaki proje için LLM adaptörüne konu, dil, ton ve hedef süreyi göndererek senaryo üretmelidir; diğer durumlarda `PROJECT_STATE_INVALID` dönmelidir. (b) Geçerli senaryo: başlık 1–100 karakter; 3–8 sahne; her sahnede 1–300 karakter anlatım metni ve 1–200 karakter görsel tanımı. (c) Başarılı üretimde senaryo kaydedilmeli (SCRIPT_READY'de önceki senaryonun yerine geçer) ve proje SCRIPT_READY olmalıdır. (d) Adaptör 30 saniye içinde yanıt vermezse veya hata döndürürse `AI_SERVICE_UNAVAILABLE`; yanıt (b)'ye uymazsa `AI_INVALID_OUTPUT` dönmeli; her iki durumda proje durumu ve varsa önceki senaryo değişmemelidir. |
| Öncelik | Must |
| Doğrulama | T |
| Kaynak | BO-01; US-04 |

</div>

<div class="req" markdown="1">

| FR-07 | Senaryo düzenleme |
|---|---|
| Açıklama | (a) Sistem, SCRIPT_READY, RENDERED veya RENDER_FAILED durumundaki projede başlığın ve sahnelerin (anlatım metni, görsel tanımı) düzenlenmesine, sahne eklenmesine ve silinmesine izin vermelidir; DRAFT ve RENDERING durumlarında `PROJECT_STATE_INVALID` dönmelidir. (b) Kaydedilen senaryo FR-06(b)'deki sınırlara uymalıdır; aksi hâlde `VALIDATION_ERROR` dönmeli ve senaryo değişmemelidir. (c) RENDERED veya RENDER_FAILED durumundaki projede kaydedilen düzenleme projeyi SCRIPT_READY'ye döndürmeli; RENDERED projenin mevcut videosu geçersiz sayılmalıdır. (d) Aktif yayını olan projede düzenleme `PROJECT_HAS_ACTIVE_POSTS` ile reddedilmelidir. |
| Öncelik | Must |
| Doğrulama | T |
| Kaynak | BO-01; US-05 |

</div>

<div class="req" markdown="1">

| FR-08 | Video render |
|---|---|
| Açıklama | (a) Sistem, SCRIPT_READY veya RENDER_FAILED durumundaki proje için önce BR-03 kota kontrolünü yapmalı; kota uygunsa bir render işi oluşturup proje durumunu RENDERING yapmalı ve işi arka planda yürütmelidir. Diğer durumlarda `PROJECT_STATE_INVALID` dönmelidir. (b) Render; her sahne için TTS seslendirme ve görsel üretimini, sahne anlatımından videoya gömülü altyazıyı ve bunların sahne sırasıyla birleştirilmesini kapsar. Sahne süresi, o sahnenin seslendirme süresidir. (c) Çıktı: MP4 (H.264 video, AAC ses), 1080×1920, 30 fps. (d) Başarılı render sonunda proje RENDERED olmalı ve videonun gerçek süresi 0,1 sn hassasiyetle kaydedilmelidir. (e) Herhangi bir adımda hata oluşursa veya iş 10 dakikada tamamlanmazsa proje RENDER_FAILED olmalı ve hata nedeni kaydedilmelidir. |
| Öncelik | Must |
| Doğrulama | T |
| İlgili kural | BR-03 |
| Kaynak | BO-01, BO-04; US-06 |

</div>

<div class="req" markdown="1">

| FR-09 | Açıklama ve hashtag üretimi |
|---|---|
| Açıklama | (a) Sistem, SCRIPT_READY veya RENDERED durumundaki projenin her hedef platformu için AI ile açıklama ve hashtag önerisi üretmelidir; AI hatasında `AI_SERVICE_UNAVAILABLE` dönmeli ve mevcut açıklamalar değişmemelidir. (b) CREATOR önerileri düzenleyip platform bazında kaydedebilmelidir; kaydedilen açıklama ve hashtag'ler BR-07'ye uymalı, aksi hâlde `CAPTION_INVALID` dönmelidir. |
| Öncelik | Should |
| Doğrulama | T |
| İlgili kural | BR-07 |
| Kaynak | BO-01, BO-03; US-07 |

</div>

<div class="req" markdown="1">

| FR-10 | Yayın planlama |
|---|---|
| Açıklama | (a) Sistem, CREATOR'ın kendi projesinin videosunu kendi sosyal hesabına; proje, sosyal hesap, yayın zamanı (dakika hassasiyetinde, saniye bileşeni 0) ve isteğe bağlı açıklama/hashtag'lerle planlamasına izin vermelidir. (b) Açıklama/hashtag verilmezse FR-09'da o platform için kaydedilmiş olanlar kullanılmalıdır; hiçbiri yoksa açıklama boş kabul edilir. (c) İstek Bölüm 5.3'teki karar tablosuna göre değerlendirilmeli; kabul edilen istek SCHEDULED durumunda kaydedilmeli, reddedilen istek için ilgili hata kodu dönmeli ve kayıt oluşturulmamalıdır. |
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

<div class="req" markdown="1">

| FR-13 | Durum takibi ve bildirimler |
|---|---|
| Açıklama | (a) Sistem, CREATOR'ın projelerini durum, hedef platform ve oluşturulma tarihi aralığına; yayınlarını durum, platform ve planlanan zaman aralığına göre filtrelenebilir, en yeniden eskiye sıralı ve sayfa başına 20 kayıt olacak şekilde listelemelidir. (b) Şu olaylarda olaydan sonra en geç 1 dakika içinde uygulama içi bildirim oluşturulmalıdır: RENDER_SUCCEEDED, RENDER_FAILED, POST_PUBLISHED, POST_FAILED, POST_CANCELLED_BY_SYSTEM. (c) CREATOR okunmamış bildirim sayısını görebilmeli ve bildirimleri okundu olarak işaretleyebilmelidir. |
| Öncelik | Should |
| Doğrulama | T |
| Kaynak | BO-02; US-10 |

</div>

<div class="req" markdown="1">

| FR-14 | Yönetici kullanıcı yönetimi |
|---|---|
| Açıklama | (a) Sistem, ADMIN'in kullanıcıları (e-posta, rol, plan, durum, bu ayki kota kullanımı) durum filtresiyle listelemesine izin vermelidir. (b) ADMIN bir kullanıcıyı askıya alabilmeli (SUSPENDED) ve yeniden aktifleştirebilmelidir (ACTIVE). Askıya alınan kullanıcı giriş yapamamalı, mevcut belirteçleriyle yaptığı istekler `ACCOUNT_SUSPENDED` ile reddedilmeli; kullanıcının SCHEDULED ve RETRY_WAIT yayınları CANCELLED olmalıdır. Yeniden aktifleştirme iptal edilen yayınları geri getirmez. (c) ADMIN kendi hesabını askıya alamamalıdır (`CANNOT_SUSPEND_SELF`). (d) ADMIN kullanıcının planını Free/Pro olarak değiştirebilmeli; değişiklik bir sonraki kota kontrolünden itibaren geçerli olmalıdır. |
| Öncelik | Must |
| Doğrulama | T |
| Kaynak | BO-04, BO-05; US-11 |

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
| Açıklama | Mock adaptörlerle 6 sahneli, yaklaşık 60 saniyelik bir videonun render süresi (render işinin başlamasından proje RENDERED olana kadar) ardışık 10 ölçümün en az 9'unda 120 saniyeyi aşmamalıdır. |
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
| Açıklama | Bölüm 6.2'deki korumalı uç noktaların **tamamı** için: (a) belirteçsiz, geçersiz, süresi dolmuş veya çıkış yapılmış belirteçle yapılan istek 401 almalıdır; (b) başka bir kullanıcıya ait kaynak kimliğiyle yapılan istek, kaynağın varlığını açığa çıkarmamak için 404 almalıdır; (c) rol uyuşmazlığında (CREATOR → yönetim, ADMIN → içerik) 403 dönmelidir. |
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
| Açıklama | (a) Kullanıcı, sosyal hesap, proje, senaryo, render işi, planlı yayın, yayın denemesi ve bildirim verileri ilişkisel veritabanında saklanmalıdır. (b) Uygulama süreci zorla sonlandırılıp yeniden başlatıldığında tamamlanmış (commit edilmiş) işlemlerin %100'ü korunmalıdır. (c) Yeniden başlatmada RENDERING durumundaki projeler RENDER_FAILED (kotadan düşülmez); PUBLISHING durumundaki yayınlar, mükerrer yayını önlemek için FAILED (neden: INTERRUPTED) yapılmalı ve bildirim oluşturulmalıdır. |
| Ölçüm | Yeniden başlatma testi: işlem öncesi/sonrası kayıt karşılaştırması. |
| Öncelik | Must |
| Doğrulama | T |
| Kaynak | BO-03 |

</div>

<div class="req" markdown="1">

| NFR-07 | Kullanılabilirlik — Etkileşim kapasitesi |
|---|---|
| Açıklama | Geliştirici ekipte yer almayan ve sistemi ilk kez kullanan en az 3 katılımcı şu görevleri yardım almadan yürütür: G1 kayıt olup proje oluşturma, G2 senaryo üretip render başlatma, G3 yayın planlama. Kabul: (a) tüm görev denemelerinin en az %80'i yardımsız tamamlanmalı; (b) G1+G2 toplam süresinin (render bekleme hariç) ortancası 5 dakikayı aşmamalıdır. Görev başına hata sayısı ve katılımcı geri bildirimi kaydedilir. |
| Ölçüm | Kullanılabilirlik testi gözlem formu, süre ölçümü. |
| Öncelik | Should |
| Doğrulama | T |
| Kaynak | BO-01 |

</div>

<div class="req" markdown="1">

| NFR-08 | Zamanlayıcı zamanlılığı — Performans verimliliği (zaman davranışı) |
|---|---|
| Açıklama | En az 20 planlı yayından oluşan bir test kümesinde, her yayının ilk yükleme denemesi planlanan zamandan en geç 2 dakika sonra başlamalıdır (%100). |
| Ölçüm | İlk denemenin başlangıç zamanı − planlanan zaman. |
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

## 5. İş kuralları

### 5.1. Kurallar

<div class="wrap" markdown="1">

| ID | Kural | İhlal sonucu |
|---|---|---|
| BR-01 | Konu metni, baştaki ve sondaki boşluklar kırpıldıktan sonra en az 10, en fazla 500 karakter olmalıdır. | `VALIDATION_ERROR` |
| BR-02 | Hedef süre tamsayı saniyedir; 15 ≤ süre ≤ seçilen hedef platformların azami sürelerinin en küçüğü. Örnek: {YOUTUBE_SHORTS, TIKTOK} için 15–60 sn. | `VALIDATION_ERROR` |
| BR-03 | Aylık render kotası Free planda 10, Pro planda 100'dür. Kullanım = içinde bulunulan takvim ayında (Europe/Istanbul, ayın 1'i 00:00'dan itibaren) başlatılmış ve başarısız olmamış (kuyrukta, çalışıyor veya başarılı) render işi sayısı. Kullanım ≥ kota ise yeni render başlatılamaz. Başarısız render kotadan düşülmez. | `QUOTA_EXCEEDED` |
| BR-04 | Yayınlanacak videonun gerçek süresi, hedef sosyal hesabın platform profilindeki asgari ≤ süre ≤ azami aralığında olmalıdır. | `DURATION_OUT_OF_RANGE` |
| BR-05 | Yayın zamanı, sunucu zamanına göre en erken 15 dakika, en geç 30 gün (43.200 dakika) sonra olmalıdır. | `SCHEDULE_OUT_OF_WINDOW` |
| BR-06 | Aynı sosyal hesaptaki iki yayının planlanan zamanları arasında en az 60 dakika olmalıdır. Karşılaştırmaya SCHEDULED, RETRY_WAIT, PUBLISHING ve PUBLISHED yayınlar dâhil; CANCELLED ve FAILED hariçtir. Tam 60 dakika fark kabul edilir. | `SCHEDULE_CONFLICT` |
| BR-07 | Açıklama en az 1 karakter olmalıdır. Hashtag sayısı 0–30; her hashtag `#` ile başlar, ardından 1–49 harf, rakam veya alt çizgi gelir; aynı hashtag (büyük/küçük harf duyarsız) tekrarlanamaz. Yayın metninin uzunluğu platform profilindeki azami uzunluğu aşamaz. | `CAPTION_INVALID` |
| BR-08 | Yalnızca SCHEDULED durumundaki yayın; sunucu zamanı ≤ planlanan zaman − 5 dakika olduğu sürece iptal edilebilir veya yeniden zamanlanabilir. | `POST_STATE_INVALID` / `CANCEL_WINDOW_CLOSED` |
| BR-09 | Geçici hata: 60 sn içinde yanıt alınamaması, HTTP 5xx veya HTTP 429. Kalıcı hata: 429 dışındaki 4xx (geçersiz/süresi dolmuş belirteç dâhil). Bir yayın için en fazla 4 deneme yapılır (1 ilk + 3 yeniden). 1., 2. ve 3. denemeler geçici hatayla sonuçlanırsa yayın RETRY_WAIT olur ve sırasıyla 1, 5 ve 15 dakika sonra yeniden denenir. Kalıcı hatada veya 4. deneme başarısız olduğunda yayın FAILED olur. | Durum geçişi |
| BR-10 | Var olan bir hesapta ardışık 5 başarısız girişte hesap, 5. başarısız denemeden itibaren 15 dakika kilitlenir. Kilit süresince doğru parola dâhil tüm denemeler reddedilir ve kilit süresi uzamaz. Başarılı giriş veya kilidin sona ermesi sayacı sıfırlar. | `ACCOUNT_LOCKED` |
| BR-11 | Parola 8–64 karakter olmalı; en az bir büyük harf, bir küçük harf ve bir rakam içermelidir. | `VALIDATION_ERROR` |

</div>

### 5.2. Platform profilleri

Değerler sistem yapılandırmasıdır (C-05); gerçek platform limitleri zamanla değişebilir ve sistem bu tablodaki değerleri uygular.

| Platform | Asgari süre (sn) | Azami süre (sn) | Yayın metni azami uzunluğu (karakter) | Azami hashtag |
|---|---|---|---|---|
| YOUTUBE_SHORTS | 15 | 60 | 100 | 30 |
| TIKTOK | 15 | 180 | 2200 | 30 |
| INSTAGRAM_REELS | 15 | 90 | 2200 | 30 |

### 5.3. Yayın planlama karar tablosu (FR-10)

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
| C7 Yayın metni geçerli (BR-07) | – | – | – | – | – | – | H | E |
| **Sonuç** | VIDEO_<wbr>NOT_<wbr>RENDERED | ACCOUNT_<wbr>NOT_<wbr>AVAILABLE | PLATFORM_<wbr>NOT_<wbr>TARGETED | DURATION_<wbr>OUT_<wbr>OF_<wbr>RANGE | SCHEDULE_<wbr>OUT_<wbr>OF_<wbr>WINDOW | SCHEDULE_<wbr>CONFLICT | CAPTION_<wbr>INVALID | **Kabul** →<br>SCHEDULED |

</div>

E = Evet, H = Hayır, – = Önemsiz (değerlendirilmez).

### 5.4. Durum diyagramları

<figure>
<img src="diagrams/v1.0/project_states.svg" alt="Proje durum diyagramı">
<figcaption>Şekil 2 — Video projesi durumları (FR-05…FR-08, NFR-06)</figcaption>
</figure>

<figure>
<img src="diagrams/v1.0/post_states.svg" alt="Planlı yayın durum diyagramı">
<figcaption>Şekil 3 — Planlı yayın durumları (FR-10…FR-12, FR-04, FR-14, NFR-06)</figcaption>
</figure>

## 6. Sistem arabirimleri

### 6.1. Kullanıcı arabirimi

Web arayüzü en az şu ekranları içerir: Kayıt / Giriş, Pano (projeler ve yayınlar listesi, filtreler, okunmamış bildirim sayısı), Proje oluşturma, Senaryo düzenleme, Video önizleme, Açıklama/hashtag düzenleme, Yayın planlama, Sosyal hesaplar, Bildirimler, Yönetici – Kullanıcılar. Hata durumlarında ilgili alanın yanında, hata koduna karşılık gelen Türkçe mesaj gösterilir.

### 6.2. REST API

İstek ve yanıtlar JSON'dur; zamanlar ISO 8601 biçimindedir. Belirteç `Authorization: Bearer <token>` başlığıyla gönderilir. Aşağıdaki uç noktalar yol göstericidir; geliştirici ekip adlandırmayı değiştirebilir ancak işlevleri ve hata kodlarını korumalıdır. "Rol" sütunu dışındaki erişimler NFR-04'e göre reddedilir.

<div class="wrap" markdown="1">

| Metot | Yol | İşlev | Rol | FR |
|---|---|---|---|---|
| POST | /api/auth/register | Kayıt | Herkes | FR-01 |
| POST | /api/auth/login | Giriş | Herkes | FR-02 |
| POST | /api/auth/logout | Çıkış | CREATOR, ADMIN | FR-02 |
| GET | /api/social-accounts | Bağlı hesapları listele | CREATOR | FR-04 |
| POST | /api/social-accounts/connect | Bağlamayı başlat (yetkilendirme URL'si döner) | CREATOR | FR-04 |
| GET | /api/social-accounts/callback | OAuth geri dönüşü | CREATOR | FR-04 |
| DELETE | /api/social-accounts/{id} | Hesap bağlantısını kaldır | CREATOR | FR-04 |
| POST | /api/projects | Proje oluştur | CREATOR | FR-05 |
| GET | /api/projects | Projeleri listele (filtreli) | CREATOR | FR-13 |
| GET | /api/projects/{id} | Proje detayı (senaryo, video, açıklamalar) | CREATOR | FR-13 |
| POST | /api/projects/{id}/script | Senaryo üret | CREATOR | FR-06 |
| PUT | /api/projects/{id}/script | Senaryoyu güncelle | CREATOR | FR-07 |
| POST | /api/projects/{id}/render | Render başlat | CREATOR | FR-08 |
| GET | /api/projects/{id}/video | Videoyu indir/önizle | CREATOR | FR-08 |
| POST | /api/projects/{id}/captions/generate | Açıklama/hashtag önerisi üret | CREATOR | FR-09 |
| PUT | /api/projects/{id}/captions/{platform} | Açıklama/hashtag kaydet | CREATOR | FR-09 |
| POST | /api/posts | Yayın planla | CREATOR | FR-10 |
| GET | /api/posts | Yayınları listele (filtreli) | CREATOR | FR-13 |
| PATCH | /api/posts/{id} | Yeniden zamanla | CREATOR | FR-11 |
| POST | /api/posts/{id}/cancel | İptal et | CREATOR | FR-11 |
| GET | /api/notifications | Bildirimler ve okunmamış sayısı | CREATOR | FR-13 |
| POST | /api/notifications/{id}/read | Okundu işaretle | CREATOR | FR-13 |
| GET | /api/me/quota | Bu ayki kota kullanımı | CREATOR | FR-08 |
| GET | /api/admin/users | Kullanıcıları listele | ADMIN | FR-14 |
| PATCH | /api/admin/users/{id} | Durum / plan değiştir | ADMIN | FR-14 |
| GET | /api/health | Sağlık kontrolü | Herkes | NFR-05 |

</div>

### 6.3. Harici servis arabirimleri

<div class="wrap" markdown="1">

| Adaptör | İşlem | Girdi | Çıktı | Mock / sandbox davranışı |
|---|---|---|---|---|
| ScriptGenerator (LLM) | generate_script | konu, dil, ton, hedef süre | başlık, sahne listesi | Girdiye göre deterministik senaryo; zaman aşımı, hata ve geçersiz çıktı enjekte edilebilir. |
| CaptionGenerator (LLM) | generate_caption | senaryo, platform | açıklama, hashtag listesi | Deterministik öneri; hata enjekte edilebilir. |
| SpeechSynthesizer (TTS) | synthesize | metin, dil | ses dosyası, süre | Sessiz ses; süre kelime sayısıyla orantılı (Bölüm 2.7). |
| VisualProvider | get_visual | görsel tanımı | 1080×1920 görsel | Metin içeren düz renkli görsel. |
| PlatformPublisher | authorize_url, exchange_code, upload | belirteç, video, yayın metni | hesap bilgisi + belirteç + son geçerlilik / gönderi kimliği + URL | Başarı, geçici hata (5xx, 429, zaman aşımı) ve kalıcı hata (4xx) senaryoları yapılandırılabilir. |
| VideoComposer (FFmpeg) | compose | sahne sesleri, görselleri, altyazılar | MP4 dosyası, süre | Gerçek FFmpeg kullanılır. |

</div>

### 6.4. Kalıcı veri

| Varlık | Temel alanlar |
|---|---|
| User | id, email (benzersiz), password_hash, role, plan, status, failed_login_count, locked_until |
| SocialAccount | id, user_id, platform, platform_account_id, handle, token_encrypted, token_expires_at |
| VideoProject | id, user_id, topic, target_platforms, language, tone, target_duration, status, video_path, video_duration |
| Scene | id, project_id, order, narration, visual_description |
| RenderJob | id, project_id, status, started_at, finished_at, error |
| Caption | project_id, platform, text, hashtags |
| ScheduledPost | id, project_id, social_account_id, scheduled_at, caption_text, status, attempt_count, next_attempt_at, platform_post_id, platform_url |
| PublishAttempt | id, post_id, attempt_no, started_at, result, error_code |
| Notification | id, user_id, type, related_id, created_at, read_at |

### 6.5. Hata yanıt biçimi ve hata kodları

```json
{ "error": { "code": "SCHEDULE_CONFLICT",
             "message": "Bu hesapta 60 dakika içinde başka bir yayın var.",
             "fields": { "scheduled_at": "SCHEDULE_CONFLICT" } } }
```

<div class="wrap" markdown="1">

| Kod | HTTP | Kaynak |
|---|---|---|
| VALIDATION_ERROR | 400 | FR-01, FR-05, FR-07, FR-10; BR-01, BR-02, BR-11 |
| SCHEDULE_OUT_OF_WINDOW | 400 | BR-05 |
| CAPTION_INVALID | 400 | BR-07 |
| INVALID_CREDENTIALS | 401 | FR-02 |
| UNAUTHENTICATED | 401 | NFR-04 |
| ACCOUNT_SUSPENDED | 403 | FR-02, FR-14 |
| FORBIDDEN | 403 | NFR-04 |
| NOT_FOUND | 404 | NFR-04 |
| EMAIL_ALREADY_EXISTS | 409 | FR-01 |
| ACCOUNT_ALREADY_CONNECTED | 409 | FR-04 |
| PROJECT_STATE_INVALID | 409 | FR-06, FR-07, FR-08 |
| PROJECT_HAS_ACTIVE_POSTS | 409 | FR-07 |
| QUOTA_EXCEEDED | 409 | BR-03 |
| VIDEO_NOT_RENDERED, ACCOUNT_NOT_AVAILABLE, PLATFORM_NOT_TARGETED, DURATION_OUT_OF_RANGE, SCHEDULE_CONFLICT | 409 | Bölüm 5.3 |
| POST_STATE_INVALID, CANCEL_WINDOW_CLOSED | 409 | BR-08 |
| CANNOT_SUSPEND_SELF | 409 | FR-14 |
| ACCOUNT_LOCKED | 423 | BR-10 |
| AI_INVALID_OUTPUT | 502 | FR-06 |
| AI_SERVICE_UNAVAILABLE | 503 | FR-06, FR-09 |
| INTERNAL_ERROR | 500 | NFR-05 |

</div>

## 7. Gereksinim özeti ve izlenebilirlik

<div class="wrap" markdown="1">

| ID | Ad | Öncelik | Doğrulama | İş hedefi | User Story | Use Case |
|---|---|---|---|---|---|---|
| FR-01 | Kullanıcı kaydı | Must | T | BO-05 | US-01 | — |
| FR-02 | Giriş, çıkış, kilitleme | Must | T | BO-05 | US-02 | — |
| FR-03 | Rol tabanlı yetkilendirme | Must | T | BO-05 | US-02, US-11 | UC-01…UC-04, UC-06 |
| FR-04 | Sosyal hesap bağlama/kaldırma | Must | T | BO-02, BO-05 | US-03 | UC-01 |
| FR-05 | Proje oluşturma | Must | T | BO-01 | US-04 | UC-02 |
| FR-06 | AI senaryo üretimi | Must | T | BO-01 | US-04 | UC-02 |
| FR-07 | Senaryo düzenleme | Must | T | BO-01 | US-05 | UC-02 |
| FR-08 | Video render | Must | T | BO-01, BO-04 | US-06 | UC-03 |
| FR-09 | Açıklama ve hashtag | Should | T | BO-01, BO-03 | US-07 | UC-04 |
| FR-10 | Yayın planlama | Must | T | BO-02, BO-03 | US-08 | UC-04 |
| FR-11 | İptal / yeniden zamanlama | Must | T | BO-02 | US-09 | — |
| FR-12 | Otomatik yayınlama | Must | T | BO-03 | US-10 | UC-05 |
| FR-13 | Durum takibi ve bildirim | Should | T | BO-02 | US-06, US-10 | UC-03, UC-05 |
| FR-14 | Yönetici kullanıcı yönetimi | Must | T | BO-04, BO-05 | US-11 | UC-06 |
| NFR-01 | API yanıt süresi | Must | T | BO-02 | N/A | — |
| NFR-02 | Render süresi | Should | T | BO-01 | N/A | UC-03 |
| NFR-03 | Hassas veri koruması | Must | T, I | BO-05 | N/A | UC-01, UC-05 |
| NFR-04 | Erişim kontrolü | Must | T | BO-05 | N/A | UC-04, UC-06 |
| NFR-05 | Girdi doğrulama ve hata yönetimi | Must | T | BO-03, BO-05 | N/A | — |
| NFR-06 | Kalıcılık ve yeniden başlatma | Must | T | BO-03 | N/A | UC-03, UC-05 |
| NFR-07 | Kullanılabilirlik | Should | T | BO-01 | N/A | — |
| NFR-08 | Zamanlayıcı zamanlılığı | Must | T | BO-03 | N/A | UC-05 |
| NFR-09 | Bakım yapılabilirlik | Should | A | — | N/A | — |

</div>

Toplam: 14 fonksiyonel (12 Must, 2 Should), 9 fonksiyonel olmayan (6 Must, 3 Should) gereksinim, 11 iş kuralı.

## Ek A. v0.1 → v1.0 değişiklik özeti

Ayrıntılar ve gerekçeler Requirements Review dokümanındadır.

<div class="wrap" markdown="1">

| Bulgu | Değişiklik | Etkilenen bölüm |
|---|---|---|
| RR-01 | NFR-02'ye ölçülebilir hedef eklendi (10 ölçümün 9'unda ≤ 120 sn). | 4 |
| RR-02 | NFR-07'deki öznel ifade kaldırıldı; süre ölçütü (ortanca ≤ 5 dk) eklendi. | 4 |
| RR-03 | BR-03'e saat dilimi, sayım kuralı ve başarısız render davranışı eklendi. | 5.1 |
| RR-04 | BR-01 (kırpma), BR-02 ("en fazla" ifadesi, tamsayı), BR-05 (sunucu zamanı, sınırlar dâhil) netleştirildi. | 1.5, 5.1 |
| RR-05 | BR-06'ya karşılaştırmaya dâhil durumlar ve 60 dk sınırı eklendi. | 5.1 |
| RR-06 | BR-07'ye asgari açıklama uzunluğu, hashtag biçimi, tekrar kuralı ve yayın metni tanımı eklendi. | 1.3, 5.1 |
| RR-07 | BR-09'a zaman aşımı süresi (60 sn) ve toplam deneme sayısı eklendi. | 5.1 |
| RR-08 | BR-10'a kilit süresince davranış ve sayacın sıfırlanması eklendi. | 5.1 |
| RR-09 | FR-02'ye belirteç süresi (60 dk), hesap var/yok bilgisinin gizlenmesi ve askıya alınmış kullanıcı davranışı eklendi. | 3 |
| RR-10 | FR-03/NFR-04 yanıt kodları netleştirildi (401/404/403). | 3, 4 |
| RR-11 | FR-04'e EXPIRED durumu, yeniden bağlama, sistem genelinde benzersizlik ve `state` doğrulaması eklendi. | 3 |
| RR-12 | FR-06'ya zaman aşımı (30 sn), geçersiz AI çıktısı ve senaryo sınırları eklendi. | 3 |
| RR-13 | FR-07 izin verilen durumlar diyagramla uyumlu hâle getirildi; "aktif yayın" tanımlandı; görsel tanımı sınırı eklendi. | 1.3, 3 |
| RR-14 | FR-08'e video biçimi ayrıntısı, gömülü altyazı ve 10 dk zaman aşımı eklendi. | 3 |
| RR-15 | FR-10 açıklama kaynağı FR-09'dan bağımsız hâle getirildi (FR-09 Should olduğu için). | 3 |
| RR-16 | Karar tablosuna C3 (platform hedefte mi) eklendi; HTTP kodları ayrıştırıldı. | 5.3, 6.5 |
| RR-17 | FR-12'ye mükerrer yükleme yasağı ve deneme kaydı eklendi. | 3 |
| RR-18 | FR-14'e askıya alınan kullanıcının yayınları, mevcut belirteçleri, kendini askıya alma ve plan değişikliği eklendi. | 3, Şekil 3 |
| RR-19 | NFR-06'ya yeniden başlatmada yarım kalan işlerin davranışı eklendi. | 4, Şekil 2–3 |
| RR-20 | NFR-01'e yük profili ve hata oranı; NFR-05'e ölçülebilir hata enjeksiyonu ve SQL enjeksiyonu ölçütü eklendi. | 4 |
| RR-21 | Tüm gereksinimlere kaynak (BO/US) ve özet tabloya UC izlenebilirliği eklendi. | 3, 4, 7 |
| RR-22 | Parola sıfırlama, anında yayın ve 2FA açıkça kapsam dışı ilan edildi; ADMIN yetkileri netleştirildi. | 1.2, 2.3 |

</div>
