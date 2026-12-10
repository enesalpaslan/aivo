# Use Case Specifications

<div class="subtitle">AIVO — Sosyal Medya Platformları İçin AI Video Otomasyonu (İşletme sürümü)</div>

<div class="meta" markdown="1">

| Alan | Değer |
|---|---|
| Doküman ID | AIVO-UC |
| Sürüm | 1.1 |
| Tarih | 06.12.2026 |
| Durum | Onaylandı |
| Hazırlayan | İşveren (Product Owner) ekibi — [Öğrenci 1], [Öğrenci 2] |
| Esas alınan doküman | SRS v1.1 (AIVO-SRS), User Stories v1.1 (AIVO-US) |

</div>

**Revizyon geçmişi**

| Sürüm | Tarih | Açıklama | Hazırlayan |
|---|---|---|---|
| 1.0 | 05.12.2026 | İlk yayın (SRS v1.0 ile uyumlu) | İşveren ekibi |
| 1.1 | 06.12.2026 | İşletme odaklı güncelleme; UC-07…UC-09 eklendi; UC-01…UC-04 ve UC-06 akışları SRS v1.1'e uyarlandı | İşveren ekibi |

[TOC]

## 1. Giriş

Bu doküman AIVO'nun temel kullanım senaryolarını aktör–sistem etkileşimi düzeyinde tanımlar. Her senaryo; aktörleri, tetikleyiciyi, ön/son koşulları, normal akışı, alternatif ve istisnai akışları ve ilgili gereksinimleri içerir. Akışlardaki hata kodları SRS Bölüm 6.5'te, iş kuralları SRS Bölüm 5'te tanımlıdır.

**Akış numaralandırma:** Normal akış adımları 1, 2, 3… biçimindedir. Alternatif akışlar `A<n>`, istisnai akışlar `E<n>` ile numaralandırılır ve ayrıldıkları adımı belirtir (ör. "4a").

## 2. Aktörler

| Aktör | Tür | Açıklama |
|---|---|---|
| İşletme Kullanıcısı | Birincil, insan | Bir işletmeyi temsil eden; marka profilini yöneten, proje ve seri oluşturan, videoları onaylayan kullanıcı (BUSINESS). |
| Sistem Yöneticisi | Birincil, insan | Kullanıcı ve plan yönetimini yapan kullanıcı (ADMIN). |
| Zamanlayıcı | Birincil, sistem | En fazla 60 sn'de bir çalışan; seri çalıştırmalarını, vadesi gelen yayınları ve onay süresi dolan yayınları işleyen iç bileşen. |
| AI Servisi | İkincil, harici sistem | Senaryo, açıklama, konu önerisi, seslendirme ve görsel üreten servisler (adaptör/mock). |
| Sosyal Medya Platform API | İkincil, harici sistem | Hesap yetkilendirme ve video yükleme servisleri (adaptör/sandbox). |

## 3. Use Case diyagramı

<figure>
<img src="diagrams/use_cases.svg" alt="UML Use Case diyagramı">
<figcaption>Şekil 1 — AIVO Use Case diyagramı. İşletme Kullanıcısı ve Sistem Yöneticisi senaryoları geçerli oturum gerektirir (ön koşul).</figcaption>
</figure>

| UC | Ad | Birincil aktör | İlgili gereksinimler | İlgili US |
|---|---|---|---|---|
| UC-01 | Sosyal medya hesabı bağla | İşletme Kullanıcısı | FR-04, NFR-03 | US-03 |
| UC-02 | Proje oluştur ve senaryo hazırla | İşletme Kullanıcısı | FR-05, FR-06, FR-07, FR-15 | US-04, US-05, US-12 |
| UC-03 | Video render et | İşletme Kullanıcısı | FR-08, FR-13, NFR-02, NFR-06 | US-06, US-12 |
| UC-04 | Elle yayın planla | İşletme Kullanıcısı | FR-09, FR-10 | US-07, US-08 |
| UC-05 | Planlı yayını otomatik yayınla | Zamanlayıcı | FR-12, FR-13, NFR-06, NFR-08 | US-10 |
| UC-06 | Hesabı askıya al | Sistem Yöneticisi | FR-14, FR-03 | US-11 |
| UC-07 | İçerik serisi kur ve aktifleştir | İşletme Kullanıcısı | FR-16, FR-17 | US-13, US-14 |
| UC-08 | Seri videosunu otomatik üret | Zamanlayıcı | FR-18, FR-06, FR-08, FR-13, NFR-06, NFR-08 | US-15 |
| UC-09 | Seri videosunu onayla veya reddet | İşletme Kullanıcısı | FR-19 | US-16 |

## 4. Kullanım senaryoları

### UC-01 — Sosyal medya hesabı bağla

| Alan | Açıklama |
|---|---|
| ID / Ad | UC-01 — Sosyal medya hesabı bağla |
| Birincil aktör | İşletme Kullanıcısı |
| İkincil aktör | Sosyal Medya Platform API |
| Amaç | Kullanıcının bir platform hesabını AIVO'nun onun adına yayın yapabileceği şekilde bağlaması. |
| Tetikleyici | Kullanıcı Sosyal Hesaplar ekranında "Hesap bağla" düğmesine basar. |
| Ön koşullar | P1: Kullanıcı BUSINESS rolüyle giriş yapmıştır. |
| Son koşullar (başarı) | S1: Platform hesabı kullanıcıya ACTIVE durumda bağlıdır. S2: Erişim belirteci şifreli ve son geçerlilik zamanıyla saklanmıştır. |
| Son koşullar (başarısızlık güvencesi) | Yeni sosyal hesap kaydı oluşmaz; mevcut kayıtlar değişmez. |
| İlgili gereksinimler | FR-04, NFR-03, NFR-05 |
| İlgili US / AC | US-03 / AC-03.1–AC-03.3 |

**Normal akış**

1. Kullanıcı platformu (YouTube Shorts, TikTok veya Instagram Reels) seçer ve "Hesap bağla"ya basar.
2. Sistem bir `state` değeri üretip saklar ve platform adaptöründen yetkilendirme URL'sini alır.
3. Sistem kullanıcıyı platformun yetkilendirme ekranına yönlendirir.
4. Kullanıcı platformda AIVO'ya izin verir.
5. Platform, kullanıcıyı yetkilendirme kodu ve `state` ile AIVO'ya geri yönlendirir.
6. Sistem `state` değerini doğrular.
7. Sistem yetkilendirme kodunu platform adaptörü aracılığıyla erişim belirteci, son geçerlilik zamanı ve hesap bilgisiyle değiştirir.
8. Sistem bu platform hesabının başka bir bağlantısı olmadığını doğrular.
9. Sistem belirteci şifreleyerek hesabı ACTIVE durumda kaydeder.
10. Sistem hesabı, belirteç göstermeden, Sosyal Hesaplar listesinde gösterir.

**Alternatif akışlar**

- **A1 — Hesap aynı kullanıcıya EXPIRED olarak bağlı (8a):** Sistem yeni kayıt oluşturmak yerine mevcut kaydın belirtecini ve son geçerlilik zamanını günceller ve durumunu ACTIVE yapar. Akış 10. adımla devam eder.

**İstisnai akışlar**

- **E1 — Kullanıcı izni reddeder (4a):** Platform hata koduyla geri döner. Sistem "Bağlantı iptal edildi" mesajı gösterir; kayıt oluşmaz.
- **E2 — `state` uyuşmazlığı (6a):** Sistem isteği reddeder (`VALIDATION_ERROR`), kayıt oluşturmaz ve olayı loglar (belirteç/kod loglanmaz).
- **E3 — Hesap zaten ACTIVE olarak bağlı (8b):** Sistem `ACCOUNT_ALREADY_CONNECTED` döner; kayıt oluşmaz.
- **E4 — Platform API hatası veya zaman aşımı (7a):** Sistem "Platforma şu an ulaşılamıyor" mesajı gösterir; kayıt oluşmaz.

**İlgili akış — hesap bağlantısını kaldırma (FR-04 d):** Kullanıcı bağlı hesabı kaldırdığında sistem hesaba ait PUBLISHING dışındaki aktif yayınları CANCELLED, hesabı kullanan serileri PAUSED yapar ve her biri için bildirim oluşturur.

### UC-02 — Proje oluştur ve senaryo hazırla

| Alan | Açıklama |
|---|---|
| ID / Ad | UC-02 — Proje oluştur ve senaryo hazırla |
| Birincil aktör | İşletme Kullanıcısı |
| İkincil aktör | AI Servisi (ScriptGenerator) |
| Amaç | Kullanıcının bir konudan, düzenlenebilir ve sahnelere bölünmüş bir video senaryosu elde etmesi. |
| Tetikleyici | Kullanıcı panoda "Yeni proje"ye basar. |
| Ön koşullar | P1: Kullanıcı BUSINESS rolüyle giriş yapmıştır. P2: Hesabın marka profili vardır. |
| Son koşullar (başarı) | S1: Proje SCRIPT_READY durumundadır. S2: Proje BR'lere uyan bir senaryo (başlık, 3–8 sahne) içerir. |
| Son koşullar (başarısızlık güvencesi) | Geçersiz girdide proje oluşmaz; AI hatasında proje DRAFT durumunda kalır ve kullanıcı daha sonra yeniden deneyebilir. |
| İş kuralları | BR-01, BR-02, BR-13, BR-18 |
| İlgili gereksinimler | FR-05, FR-06, FR-07, FR-15 |
| İlgili US / AC | US-04 / AC-04.1–AC-04.7; US-05 / AC-05.1–AC-05.2; US-12 / AC-12.2, AC-12.5, AC-12.6 |

**Normal akış**

1. Kullanıcı konu metnini, hedef platform(lar)ı, dili, sesi, görsel stili ve hedef süreyi girer.
2. Sistem marka profilinin varlığını ve girdileri BR-01, BR-02 ve BR-18'e göre doğrular.
3. Sistem projeyi DRAFT durumunda kaydeder ve proje sayfasını açar.
4. Kullanıcı "Senaryo üret"e basar.
5. Sistem konu, dil, hedef süre ve marka profilini (sektör, hedef kitle, ton) AI Servisine gönderir.
6. AI Servisi başlık ve sahne listesini döndürür.
7. Sistem yanıtı senaryo sınırlarına (başlık 1–100 karakter, 3–8 sahne, anlatım 1–300, görsel tanımı 1–200 karakter) ve yasaklı kelimelere (BR-13) göre doğrular.
8. Sistem senaryoyu kaydeder, projeyi SCRIPT_READY yapar ve sahneleri düzenlenebilir biçimde gösterir.
9. Kullanıcı isterse sahneleri düzenler, ekler veya siler ve "Kaydet"e basar.
10. Sistem senaryoyu aynı sınırlara göre doğrulayıp kaydeder.

**Alternatif akışlar**

- **A1 — Senaryoyu yeniden üretme (9a):** Kullanıcı SCRIPT_READY durumunda "Yeniden üret"e basar. Akış 5. adımdan devam eder; başarılı olursa yeni senaryo eskisinin yerine geçer.
- **A2 — Kullanıcı düzenleme yapmaz (9b):** Senaryo 8. adımdaki hâliyle kalır; kullanım senaryosu sona erer.
- **A3 — Kendi senaryosunu girme (4a):** Kullanıcı "Kendi senaryomu gir"i seçer, başlık ve boş satırlarla ayrılmış metin girer. Sistem metni paragraflara böler, her paragrafı bir sahne yapar ve 7. adımdaki kurallarla doğrular. Akış 8. adımla devam eder.
- **A4 — AI çıktısında yasaklı kelime (7b):** Sistem aynı isteği en fazla 2 kez daha AI Servisine gönderir. Geçerli çıktı alınırsa akış 8. adımla devam eder; alınamazsa E3 uygulanır.

**İstisnai akışlar**

- **E0 — Marka profili yok (2b):** Sistem `BRAND_PROFILE_REQUIRED` döner ve kullanıcıyı marka profili ekranına yönlendirir; proje oluşmaz.
- **E1 — Geçersiz girdi (2a):** Sistem `VALIDATION_ERROR` döner, hatalı alanları belirtir; proje oluşmaz. Kullanıcı 1. adıma döner.
- **E2 — AI Servisi 30 sn içinde yanıt vermez veya hata döner (6a):** Sistem `AI_SERVICE_UNAVAILABLE` mesajı gösterir; proje durumu ve varsa önceki senaryo değişmez.
- **E3 — AI yanıtı geçersiz (7a):** Sistem `AI_INVALID_OUTPUT` mesajı gösterir; senaryo kaydedilmez, proje durumu değişmez.
- **E4 — Düzenlenen veya girilen senaryo geçersiz (10a, A3):** Sistem `VALIDATION_ERROR` (ör. sahne sayısı 3'ün altında) veya yasaklı kelime içeriyorsa `BRAND_WORD_VIOLATION` döner; kayıtlı senaryo değişmez.
- **E5 — Projenin aktif yayını var (10b):** Sistem `PROJECT_HAS_ACTIVE_POSTS` döner; senaryo değişmez.

### UC-03 — Video render et

| Alan | Açıklama |
|---|---|
| ID / Ad | UC-03 — Video render et |
| Birincil aktör | İşletme Kullanıcısı |
| İkincil aktör | AI Servisi (SpeechSynthesizer, VisualProvider) |
| Amaç | Senaryodan seslendirme, görsel ve gömülü altyazı içeren dikey video üretmek. |
| Tetikleyici | Kullanıcı proje sayfasında "Video oluştur"a basar. |
| Ön koşullar | P1: Kullanıcı BUSINESS rolüyle giriş yapmıştır. P2: Proje SCRIPT_READY veya RENDER_FAILED durumundadır. |
| Son koşullar (başarı) | S1: Proje RENDERED durumundadır. S2: 1080×1920 MP4 video ve gerçek süresi kaydedilmiştir. S3: Kota kullanımı 1 artmıştır. S4: RENDER_SUCCEEDED bildirimi oluşmuştur. |
| Son koşullar (başarısızlık güvencesi) | Proje RENDER_FAILED durumundadır, hata nedeni kayıtlıdır, kota kullanımı artmamıştır, RENDER_FAILED bildirimi oluşmuştur. |
| İş kuralları | BR-03 |
| İlgili gereksinimler | FR-08, FR-13, NFR-02, NFR-06 |
| İlgili US / AC | US-06 / AC-06.1–AC-06.4; US-12 / AC-12.4 |

**Normal akış**

1. Kullanıcı "Video oluştur"a basar.
2. Sistem proje durumunu doğrular.
3. Sistem kullanıcının bu ayki render kullanımını planının kotasıyla karşılaştırır (BR-03).
4. Sistem bir render işi oluşturur, projeyi RENDERING yapar ve kullanıcıya "Video hazırlanıyor" durumunu gösterir.
5. Arka plan işi her sahne için AI Servisinden projenin sesiyle seslendirme ve görsel stiliyle görsel alır.
6. Arka plan işi her sahnenin anlatım metninden altyazı oluşturur; marka profilinde kapanış çağrısı varsa son sahneye ekran metni olarak ekler.
7. Arka plan işi sahneleri sırasıyla birleştirerek MP4 dosyasını üretir.
8. Sistem video dosyasını ve gerçek süresini kaydeder, projeyi RENDERED yapar.
9. Sistem RENDER_SUCCEEDED bildirimi oluşturur.
10. Kullanıcı videoyu önizler.

**Alternatif akışlar**

- **A1 — Proje RENDER_FAILED durumunda (2a):** Önceki başarısız render'dan sonra yeniden deneme olarak işlenir; akış 3. adımla devam eder.

**İstisnai akışlar**

- **E1 — Proje durumu uygun değil (2b):** Sistem `PROJECT_STATE_INVALID` döner; render başlamaz.
- **E2 — Kota dolu (3a):** Sistem `QUOTA_EXCEEDED` döner ve kalan kota/sıfırlanma tarihini gösterir; render başlamaz, proje durumu değişmez.
- **E3 — Seslendirme, görsel veya birleştirme hatası (5a, 7a):** Sistem projeyi RENDER_FAILED yapar, hata nedenini kaydeder ve RENDER_FAILED bildirimi oluşturur. Kota düşülmez.
- **E4 — Render 10 dakikada tamamlanmaz (5–7):** E3 ile aynı şekilde işlenir (neden: TIMEOUT).
- **E5 — Uygulama render sırasında yeniden başlatılır:** Yeniden başlatmada proje RENDER_FAILED yapılır (NFR-06); kota düşülmez.

### UC-04 — Elle yayın planla

| Alan | Açıklama |
|---|---|
| ID / Ad | UC-04 — Elle yayın planla |
| Birincil aktör | İşletme Kullanıcısı |
| İkincil aktör | AI Servisi (CaptionGenerator) — yalnızca A1'de |
| Amaç | Hazır bir videoyu, platform kurallarına uygun biçimde, bağlı bir hesapta belirli bir zamanda yayınlanmak üzere planlamak. |
| Tetikleyici | Kullanıcı RENDERED projenin sayfasında "Yayın planla"ya basar. |
| Ön koşullar | P1: Kullanıcı BUSINESS rolüyle giriş yapmıştır. P2: Kullanıcının en az bir bağlı sosyal hesabı vardır. |
| Son koşullar (başarı) | S1: SCHEDULED durumunda bir planlı yayın kaydı vardır. S2: Kayıt; hesap, zaman ve yayın metnini içerir. |
| Son koşullar (başarısızlık güvencesi) | Planlı yayın kaydı oluşmaz; mevcut yayınlar değişmez. |
| İş kuralları | BR-04, BR-05, BR-06, BR-07 ve SRS 5.3 karar tablosu |
| İlgili gereksinimler | FR-09, FR-10 |
| İlgili US / AC | US-07 / AC-07.1–AC-07.3; US-08 / AC-08.1–AC-08.7 |

**Normal akış**

1. Kullanıcı "Yayın planla"ya basar.
2. Sistem kullanıcının sosyal hesaplarını durumlarıyla birlikte listeler.
3. Kullanıcı bir hesap seçer.
4. Sistem, o platform için kayıtlı açıklama ve hashtag'leri varsa forma doldurur.
5. Kullanıcı yayın zamanını seçer ve gerekirse açıklama/hashtag'leri düzenler.
6. Kullanıcı "Planla"ya basar.
7. Sistem isteği karar tablosundaki C1–C7 koşullarına göre sırayla değerlendirir.
8. Sistem yayını SCHEDULED durumunda kaydeder.
9. Sistem yayını, planlanan zamanla birlikte yayın listesinde gösterir.

**Alternatif akışlar**

- **A1 — AI ile açıklama üretme (4a):** Kullanıcı "Açıklama öner"e basar; sistem AI Servisinden projenin her hedef platformu için açıklama ve hashtag önerisi alır ve forma doldurur. AI hatasında `AI_SERVICE_UNAVAILABLE` gösterilir ve form değişmez. Akış 5. adımla devam eder.
- **A2 — Kayıtlı açıklama yok (4b):** Form boş gelir; kullanıcı 5. adımda açıklamayı girer.

**İstisnai akışlar**

- **E1 — Karar tablosu koşulu sağlanmaz (7a):** Sistem ilk sağlanmayan koşulun hata kodunu döner: `VIDEO_NOT_RENDERED`, `ACCOUNT_NOT_AVAILABLE`, `PLATFORM_NOT_TARGETED`, `DURATION_OUT_OF_RANGE`, `SCHEDULE_OUT_OF_WINDOW`, `SCHEDULE_CONFLICT` veya `CAPTION_INVALID`. Kayıt oluşmaz; kullanıcı 3. veya 5. adıma dönerek düzeltme yapabilir.
- **E2 — Hesap veya proje başka kullanıcıya ait (7b):** Sistem 404 döner (NFR-04).
- **E3 — Hesap EXPIRED (2a):** Sistem hesabı "Süresi doldu" olarak gösterir ve yeniden bağlama (UC-01) önerir; hesap seçilirse E1 (`ACCOUNT_NOT_AVAILABLE`) uygulanır.

### UC-05 — Planlı yayını otomatik yayınla

| Alan | Açıklama |
|---|---|
| ID / Ad | UC-05 — Planlı yayını otomatik yayınla |
| Birincil aktör | Zamanlayıcı |
| İkincil aktör | Sosyal Medya Platform API |
| Amaç | Vadesi gelen yayını kullanıcı müdahalesi olmadan platforma yüklemek; geçici hatalarda yeniden denemek. |
| Tetikleyici | Zamanlayıcının periyodik çalışması (en fazla 60 sn aralıkla). |
| Ön koşullar | P1: Planlanan zamanı gelmiş SCHEDULED veya bekleme süresi dolmuş RETRY_WAIT durumunda en az bir yayın vardır. |
| Son koşullar (başarı) | S1: Yayın PUBLISHED durumundadır. S2: Platform gönderi kimliği ve URL'si kaydedilmiştir. S3: Deneme kaydı ve POST_PUBLISHED bildirimi oluşmuştur. |
| Son koşullar (başarısızlık güvencesi) | Yayın RETRY_WAIT (sonraki deneme zamanıyla) veya FAILED durumundadır; her deneme kayıtlıdır; FAILED durumunda POST_FAILED bildirimi oluşmuştur. Aynı yayın birden fazla kez yüklenmemiştir. |
| İş kuralları | BR-09 |
| İlgili gereksinimler | FR-12, FR-13, NFR-06, NFR-08 |
| İlgili US / AC | US-10 / AC-10.1–AC-10.4 |

**Normal akış**

1. Zamanlayıcı çalışır ve vadesi gelen yayınları bulur.
2. Sistem her yayını, başka bir işlemin aynı yayını almasını engelleyecek şekilde PUBLISHING yapar.
3. Sistem deneme numarası ve başlangıç zamanıyla bir deneme kaydı oluşturur.
4. Sistem hesabın belirtecini çözer ve videoyu yayın metniyle platform adaptörüne yükler.
5. Platform API gönderi kimliği ve URL döndürür.
6. Sistem yayını PUBLISHED yapar, gönderi kimliğini ve URL'yi kaydeder, deneme sonucunu "başarılı" olarak işaretler.
7. Sistem POST_PUBLISHED bildirimi oluşturur.

**Alternatif akışlar**

- **A1 — Geçici hata, deneme hakkı var (5a):** Platform 60 sn içinde yanıt vermez, 5xx veya 429 döner ve bu deneme 1., 2. veya 3. denemedir. Sistem deneme sonucunu kaydeder, yayını RETRY_WAIT yapar ve sonraki deneme zamanını sırasıyla 1, 5 veya 15 dakika sonrasına ayarlar. Zamanlayıcı bu süre dolduğunda akışı 1. adımdan başlatır.

**İstisnai akışlar**

- **E1 — Kalıcı hata (5b):** Platform 429 dışında bir 4xx döner (ör. 401 geçersiz belirteç). Sistem yeniden denemeden yayını FAILED yapar ve POST_FAILED bildirimi oluşturur.
- **E2 — 4. deneme de geçici hatayla sonuçlanır (5c):** Sistem yayını FAILED yapar ve POST_FAILED bildirimi oluşturur.
- **E3 — Yükleme sırasında uygulama yeniden başlatılır (4a):** Yeniden başlatmada PUBLISHING durumundaki yayın, mükerrer yayını önlemek için FAILED (neden: INTERRUPTED) yapılır ve bildirim oluşturulur (NFR-06).
- **E4 — Video dosyası bulunamaz (4b):** Sistem yayını FAILED yapar (kalıcı hata) ve bildirim oluşturur.

### UC-06 — Hesabı askıya al

| Alan | Açıklama |
|---|---|
| ID / Ad | UC-06 — Hesabı askıya al |
| Birincil aktör | Sistem Yöneticisi |
| İkincil aktör | — |
| Amaç | Kötüye kullanım durumunda bir kullanıcının sisteme erişimini ve planlı yayınlarını durdurmak. |
| Tetikleyici | Sistem Yöneticisi, Kullanıcılar ekranında bir kullanıcı için "Askıya al"a basar. |
| Ön koşullar | P1: Sistem Yöneticisi ADMIN rolüyle giriş yapmıştır. P2: Hedef kullanıcı ACTIVE durumdadır. |
| Son koşullar (başarı) | S1: Kullanıcı SUSPENDED durumundadır. S2: Kullanıcının PENDING_APPROVAL, SCHEDULED ve RETRY_WAIT yayınları CANCELLED'dır ve her biri için POST_CANCELLED_BY_SYSTEM bildirimi oluşmuştur. S3: ACTIVE serileri PAUSED'dur. S4: Kullanıcının mevcut belirteçleri reddedilir. |
| Son koşullar (başarısızlık güvencesi) | Kullanıcının durumu ve yayınları değişmez. |
| İlgili gereksinimler | FR-14, FR-03, NFR-04 |
| İlgili US / AC | US-11 / AC-11.1–AC-11.5 |

**Normal akış**

1. Sistem Yöneticisi Kullanıcılar ekranını açar.
2. Sistem kullanıcıları e-posta, rol, plan, durum ve bu ayki kota kullanımıyla listeler.
3. Sistem Yöneticisi bir kullanıcı seçip "Askıya al"a basar ve işlemi onaylar.
4. Sistem hedef kullanıcının yöneticinin kendisi olmadığını doğrular.
5. Sistem kullanıcının durumunu SUSPENDED yapar.
6. Sistem kullanıcının PENDING_APPROVAL, SCHEDULED ve RETRY_WAIT yayınlarını CANCELLED, ACTIVE serilerini PAUSED yapar ve bildirimlerini oluşturur.
7. Sistem güncel listeyi gösterir.

**Alternatif akışlar**

- **A1 — Yeniden aktifleştirme (3a):** Sistem Yöneticisi SUSPENDED bir kullanıcı için "Aktifleştir"e basar. Sistem durumu ACTIVE yapar; iptal edilen yayınlar geri gelmez. Akış 7. adımla devam eder.
- **A2 — Plan değiştirme (3b):** Sistem Yöneticisi kullanıcının planını Free/Pro olarak değiştirir. Sistem planı günceller; yeni kota bir sonraki render isteğinden itibaren uygulanır. Plan düşürüldüğünde ACTIVE seri sayısı yeni limiti aşıyorsa tüm ACTIVE seriler PAUSED olur ve bildirim oluşturulur. Akış 7. adımla devam eder.
- **A3 — Sistem Yöneticisi onayı iptal eder (3c):** Hiçbir değişiklik yapılmaz.

**İstisnai akışlar**

- **E1 — Sistem Yöneticisi kendini askıya almaya çalışır (4a):** Sistem `CANNOT_SUSPEND_SELF` döner; değişiklik yapılmaz.
- **E2 — BUSINESS rolündeki kullanıcı işlemi dener (1a):** Sistem 403 `FORBIDDEN` döner.
- **E3 — Hedef kullanıcı bulunamaz (4b):** Sistem 404 döner.

### UC-07 — İçerik serisi kur ve aktifleştir

| Alan | Açıklama |
|---|---|
| ID / Ad | UC-07 — İçerik serisi kur ve aktifleştir |
| Birincil aktör | İşletme Kullanıcısı |
| İkincil aktör | AI Servisi (TopicSuggester) — yalnızca A1'de |
| Amaç | İşletmenin belirli bir içerik başlığında, belirli bir hesapta ve haftalık takvimde otomatik video üretecek bir seri kurması. |
| Tetikleyici | Kullanıcı Seriler ekranında "Yeni seri"ye basar. |
| Ön koşullar | P1: Kullanıcı BUSINESS rolüyle giriş yapmıştır. P2: Hesabın marka profili vardır. P3: En az bir bağlı sosyal hesap vardır. |
| Son koşullar (başarı) | S1: Seri ACTIVE durumdadır. S2: Kuyrukta en az 1 QUEUED konu vardır. S3: Bir sonraki slot ve üretim zamanı gösterilir. |
| Son koşullar (başarısızlık güvencesi) | Seri oluşturulmuşsa PAUSED durumda kalır; geçersiz konu kuyruğa eklenmez. |
| İş kuralları | BR-01, BR-02, BR-14, BR-15, BR-16, BR-18 |
| İlgili gereksinimler | FR-16, FR-17 |
| İlgili US / AC | US-13 / AC-13.1–AC-13.5; US-14 / AC-14.1–AC-14.5 |

**Normal akış**

1. Kullanıcı seri adını, içerik başlığını, sosyal hesabı, paylaşım günlerini ve saatini, dili, sesi, görsel stili, hedef süreyi ve onay modunu girer.
2. Sistem girdileri doğrular (BR-02, BR-14, BR-18).
3. Sistem seriyi PAUSED durumunda kaydeder ve seri sayfasını açar.
4. Kullanıcı konu kuyruğuna bir veya daha fazla konu ekler.
5. Sistem her konuyu BR-15'e göre doğrular ve kuyruğun sonuna ekler.
6. Kullanıcı "Aktifleştir"e basar.
7. Sistem kuyruğun boş olmadığını, sosyal hesabın ACTIVE olduğunu, seri limitini ve aynı hesaptaki diğer ACTIVE serilerle saat çakışmasını kontrol eder.
8. Sistem seriyi ACTIVE yapar; bir sonraki slotu ve üretim zamanını (slot − 24 saat) gösterir.

**Alternatif akışlar**

- **A1 — AI konu önerisi (4a):** Kullanıcı "Konu öner"e basar. Sistem marka profili ve içerik başlığıyla AI Servisinden 5 öneri alır, kuyrukta bulunan veya tekrar sayılan konuları ayıklayarak gösterir. Kullanıcı seçtiği önerileri ekler; akış 5. adımla devam eder.
- **A2 — Kuyruğu düzenleme (4b):** Kullanıcı QUEUED bir konuyu siler veya sırasını değiştirir. Akış 6. adımla devam eder.
- **A3 — Seri sonra aktifleştirilir (6a):** Kullanıcı seriyi PAUSED bırakır; kullanım senaryosu sona erer.

**İstisnai akışlar**

- **E1 — Marka profili yok (2a):** Sistem `BRAND_PROFILE_REQUIRED` döner; seri oluşmaz.
- **E2 — Geçersiz seri girdisi (2b):** Sistem `VALIDATION_ERROR` döner; seri oluşmaz.
- **E3 — Konu kuralı ihlali (5a):** Sistem `VALIDATION_ERROR`, `TOPIC_DUPLICATE` veya `QUEUE_FULL` döner; konu eklenmez.
- **E4 — Aktifleştirme koşulu sağlanmaz (7a):** Sistem `QUEUE_EMPTY`, `ACCOUNT_NOT_AVAILABLE`, `SERIES_LIMIT_EXCEEDED` veya `SCHEDULE_CONFLICT` döner; seri PAUSED kalır.
- **E5 — AI önerisi alınamaz (A1):** Sistem `AI_SERVICE_UNAVAILABLE` gösterir; kuyruk değişmez.

### UC-08 — Seri videosunu otomatik üret

| Alan | Açıklama |
|---|---|
| ID / Ad | UC-08 — Seri videosunu otomatik üret |
| Birincil aktör | Zamanlayıcı |
| İkincil aktör | AI Servisi (ScriptGenerator, CaptionGenerator, SpeechSynthesizer, VisualProvider) |
| Amaç | Bir slot için kuyruktaki konudan, marka profiline uygun video ve yayın kaydını kullanıcı müdahalesi olmadan hazırlamak. |
| Tetikleyici | Bir ACTIVE serinin slotunun üretim zamanı (slot − 24 saat) gelir; test modunda "Sonraki slotu çalıştır" (SRS C-07). |
| Ön koşullar | P1: Seri ACTIVE'dir. P2: Bu seri ve slot için daha önce çalıştırma başlatılmamıştır. |
| Son koşullar (başarı) | S1: Seri çalıştırması COMPLETED'dir. S2: Konu IN_PROGRESS'tir. S3: RENDERED bir proje ve slot zamanı için PENDING_APPROVAL (veya AUTO_PUBLISH modunda SCHEDULED) bir yayın vardır. S4: Onay modunda APPROVAL_REQUIRED bildirimi oluşmuştur. |
| Son koşullar (başarısızlık güvencesi) | Çalıştırma SKIPPED'dir ve nedeni kayıtlıdır; konu kuyruğun başındadır; bildirim oluşmuştur; seri, karar tablosuna göre ACTIVE veya PAUSED'dur. Yarım kalan yayın kaydı yoktur. |
| İş kuralları | BR-03, BR-06, BR-07, BR-13, BR-16; SRS 5.5 karar tablosu |
| İlgili gereksinimler | FR-18, FR-06, FR-08, FR-13, NFR-06, NFR-08 |
| İlgili US / AC | US-15 / AC-15.1–AC-15.5 |

**Normal akış**

1. Zamanlayıcı üretim zamanı gelmiş slotları bulur ve her biri için bir seri çalıştırması (RUNNING) oluşturur.
2. Sistem SRS 5.5'teki D1–D4 koşullarını sırayla değerlendirir.
3. Sistem kuyruğun başındaki konuyu IN_PROGRESS yapar.
4. Sistem serinin ayarları ve marka profiliyle bir proje oluşturur.
5. Sistem AI Servisiyle senaryo üretir (UC-02 5–8. adımlar, A4 dâhil).
6. Sistem render işini yürütür (UC-03 3–9. adımlar).
7. Sistem AI Servisiyle açıklama ve hashtag üretir ve BR-07, BR-13'e göre doğrular.
8. Sistem slot zamanı için yayını, onay modu MANUAL_APPROVAL olduğundan PENDING_APPROVAL durumunda oluşturur.
9. Sistem APPROVAL_REQUIRED bildirimi oluşturur ve çalıştırmayı COMPLETED yapar.

**Alternatif akışlar**

- **A1 — Onay modu AUTO_PUBLISH (8a):** Yayın SCHEDULED durumunda oluşturulur; onay bildirimi oluşturulmaz. Yayın UC-05 ile yayınlanır.
- **A2 — Açıklama üretilemez veya geçersiz (7a):** Sistem yayın metni olarak hashtag'siz senaryo başlığını kullanır; akış 8. adımla devam eder.

**İstisnai akışlar**

- **E1 — D1–D3 sağlanmaz (2a):** Çalıştırma SKIPPED olur (ACCOUNT_NOT_AVAILABLE, QUEUE_EMPTY veya QUOTA_EXCEEDED); seri PAUSED olur; SERIES_RUN_SKIPPED ve SERIES_PAUSED_BY_SYSTEM bildirimleri oluşur.
- **E2 — D4 sağlanmaz (2b):** Çalıştırma SKIPPED olur (SCHEDULE_CONFLICT); seri ACTIVE kalır; bildirim oluşur.
- **E3 — Senaryo, render veya yayın oluşturma adımı başarısız (5a, 6a, 8b):** Çalıştırma SKIPPED olur ve neden kaydedilir; konu kuyruğun başına döner; seri ACTIVE kalır; bildirim oluşur.
- **E4 — Uygulama çalıştırma sırasında yeniden başlatılır:** Yeniden başlatmada çalıştırma SKIPPED (INTERRUPTED) olur, konu kuyruğun başına döner (NFR-06).

### UC-09 — Seri videosunu onayla veya reddet

| Alan | Açıklama |
|---|---|
| ID / Ad | UC-09 — Seri videosunu onayla veya reddet |
| Birincil aktör | İşletme Kullanıcısı |
| İkincil aktör | — |
| Amaç | Seri tarafından üretilen videonun, işletmenin izni olmadan yayınlanmaması. |
| Tetikleyici | Kullanıcı APPROVAL_REQUIRED bildirimine veya panodaki "Onay bekleyenler" listesine tıklar. |
| Ön koşullar | P1: Kullanıcı BUSINESS rolüyle giriş yapmıştır. P2: Kullanıcının PENDING_APPROVAL durumunda bir yayını vardır. |
| Son koşullar (başarı) | Onayda: yayın SCHEDULED'dır. Rette: yayın REJECTED'dır ve konu REMOVED'dur. |
| Son koşullar (başarısızlık güvencesi) | Onay süresi geçmişse yayın onaylanmaz; zamanlayıcı yayını EXPIRED yapar ve konu kuyruğun başına döner. |
| İş kuralları | BR-17; SRS 5.6 |
| İlgili gereksinimler | FR-19, FR-13 |
| İlgili US / AC | US-16 / AC-16.1–AC-16.5 |

**Normal akış**

1. Kullanıcı onay bekleyen yayını açar.
2. Sistem videoyu, senaryoyu, yayın metnini, hedef hesabı ve planlanan zamanı gösterir.
3. Kullanıcı videoyu izler ve "Onayla"ya basar.
4. Sistem yayının durumunu ve onay süresini kontrol eder (FR-19 b).
5. Sistem yayını SCHEDULED yapar.
6. Yayın planlanan zamanda UC-05 ile yayınlanır.

**Alternatif akışlar**

- **A1 — Reddetme (3a):** Kullanıcı "Reddet"e basar. Sistem 4. adımdaki kontrolleri yapar, yayını REJECTED ve konuyu REMOVED yapar. Kullanıcı konuyu isterse yeniden ekleyebilir (UC-07 4. adım).
- **A2 — Kullanıcı işlem yapmaz (3b):** Sunucu zamanı planlanan zaman − 60 dakikayı geçtiğinde zamanlayıcı yayını EXPIRED yapar, konuyu kuyruğun başına döndürür ve POST_EXPIRED bildirimi oluşturur.

**İstisnai akışlar**

- **E1 — Onay süresi geçmiş (4a):** Sistem `APPROVAL_WINDOW_CLOSED` döner; yayın onaylanmaz.
- **E2 — Yayın onay beklemiyor (4b):** Yayın iptal edilmiş veya başka bir durumdaysa sistem `POST_STATE_INVALID` döner.
- **E3 — Yayın başka kullanıcıya ait (4c):** Sistem 404 döner (NFR-04).

## 5. Gereksinim – Use Case eşleşmesi

<div class="wrap" markdown="1">

| Gereksinim | UC-01 | UC-02 | UC-03 | UC-04 | UC-05 | UC-06 | UC-07 | UC-08 | UC-09 |
|---|---|---|---|---|---|---|---|---|---|
| FR-03 | ✓ | ✓ | ✓ | ✓ | | ✓ | ✓ | | ✓ |
| FR-04 | ✓ | | | | | | | | |
| FR-05 | | ✓ | | | | | | | |
| FR-06 | | ✓ | | | | | | ✓ | |
| FR-07 | | ✓ | | | | | | | |
| FR-08 | | | ✓ | | | | | ✓ | |
| FR-09 | | | | ✓ | | | | ✓ | |
| FR-10 | | | | ✓ | | | | | |
| FR-12 | | | | | ✓ | | | | |
| FR-13 | | | ✓ | | ✓ | | | ✓ | ✓ |
| FR-14 | | | | | | ✓ | | | |
| FR-15 | | ✓ | | | | | | | |
| FR-16 | | | | | | | ✓ | | |
| FR-17 | | | | | | | ✓ | | |
| FR-18 | | | | | | | | ✓ | |
| FR-19 | | | | | | | | | ✓ |
| NFR-02 | | | ✓ | | | | | | |
| NFR-03 | ✓ | | | | ✓ | | | | |
| NFR-04 | | | | ✓ | | ✓ | | | ✓ |
| NFR-06 | | | ✓ | | ✓ | | | ✓ | |
| NFR-08 | | | | | ✓ | | | ✓ | |

</div>

FR-01, FR-02 ve FR-11 ayrı bir use case olarak modellenmemiştir; US-01, US-02 ve US-09 kabul kriterleriyle tanımlıdır. FR-15 (marka profili) basit bir form olduğu için UC-02 ön koşulu ve US-12 ile tanımlıdır.
