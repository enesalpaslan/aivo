# User Stories ve Acceptance Criteria

<div class="subtitle">AIVO — Sosyal Medya Platformları İçin AI Video Otomasyonu (İşletme sürümü)</div>

<div class="meta" markdown="1">

| Alan | Değer |
|---|---|
| Doküman ID | AIVO-US |
| Sürüm | 1.1 |
| Tarih | 06.12.2026 |
| Durum | Onaylandı |
| Hazırlayan | İşveren (Product Owner) ekibi — [Öğrenci 1], [Öğrenci 2] |
| Esas alınan doküman | SRS v1.1 (AIVO-SRS) |

</div>

**Revizyon geçmişi**

| Sürüm | Tarih | Açıklama | Hazırlayan |
|---|---|---|---|
| 1.0 | 05.12.2026 | İlk yayın (SRS v1.0 ile uyumlu) | İşveren ekibi |
| 1.1 | 06.12.2026 | İşletme odaklı yeniden yazım; US-12…US-16 eklendi; US-03, US-04, US-11 kabul kriterleri güncellendi (SRS v1.1 ile uyumlu) | İşveren ekibi |

[TOC]

## 1. Giriş

Bu doküman, AIVO'nun kullanıcı bakış açısından gereksinimlerini user story biçiminde ve her hikâye için Given–When–Then kabul kriterleriyle tanımlar. Kabul kriterleri; geliştirici/QA ekibinin sistem testlerine ve bağımsız kabul ekibinin UAT senaryolarına doğrudan girdi olacak şekilde somut test verisiyle yazılmıştır.

**Örnek işletme:** Kabul kriterlerinde kurgusal **"Moda Kahve"** (Kadıköy'de bir kahve dükkânı) kullanılır. Marka profili: sektör Yiyecek-İçecek; hedef kitle "Kadıköy'de yaşayan ve çalışan 20–40 yaş kahve severler"; ton FRIENDLY; kapanış çağrısı "Siparişler için profildeki linke tıklayın"; yasaklı kelime "ucuz".

**Yazım kuralları**

- Hikâye biçimi: *As a [rol], I want [amaç], so that [fayda]* (Türkçe karşılığıyla birlikte).
- Kabul kriteri ID'si `AC-<hikâye no>.<sıra>` biçimindedir (ör. AC-08.3). Tür: **Pozitif** (başarılı senaryo) veya **Negatif** (başarısız/hata senaryosu).
- Öncelik ilgili SRS gereksiniminin önceliğini izler (MoSCoW).
- Zaman ifadelerindeki "şimdi", isteğin sunucuda işlendiği andır (SRS 1.3). Hata kodları SRS Bölüm 6.5'tedir.
- Seri senaryolarında UAT sırasında beklememek için SRS C-07 test modu kullanılabilir.
- Kabul kriterleri SRS'in yerine geçmez; çelişki durumunda SRS esastır.

## 2. Hikâye özeti

| ID | Başlık | Rol | İlgili gereksinim | Öncelik | AC sayısı |
|---|---|---|---|---|---|
| US-01 | İşletme hesabı oluşturma | İşletme Kullanıcısı | FR-01, BR-11 | Must | 4 |
| US-02 | Güvenli giriş | İşletme Kullanıcısı | FR-02, FR-03, BR-10, NFR-04 | Must | 4 |
| US-03 | Sosyal hesap bağlama | İşletme Kullanıcısı | FR-04, NFR-03 | Must | 4 |
| US-04 | Video projesi ve senaryo | İşletme Kullanıcısı | FR-05, FR-06, BR-01, BR-02, BR-18 | Must | 7 |
| US-05 | Senaryoyu düzenleme | İşletme Kullanıcısı | FR-07 | Must | 4 |
| US-06 | Video oluşturma | İşletme Kullanıcısı | FR-08, BR-03 | Must | 4 |
| US-07 | Açıklama ve hashtag hazırlama | İşletme Kullanıcısı | FR-09, BR-07 | Should | 3 |
| US-08 | Elle yayın planlama | İşletme Kullanıcısı | FR-10, BR-04…BR-07 | Must | 7 |
| US-09 | Planlı yayını iptal etme / taşıma | İşletme Kullanıcısı | FR-11, BR-08 | Must | 4 |
| US-10 | Otomatik yayın ve takip | İşletme Kullanıcısı | FR-12, FR-13, BR-09, NFR-08 | Must | 4 |
| US-11 | Hesap yönetimi | Sistem Yöneticisi | FR-14, FR-03 | Must | 5 |
| US-12 | Marka profili | İşletme Kullanıcısı | FR-15, BR-12, BR-13 | Must | 6 |
| US-13 | İçerik serisi oluşturma | İşletme Kullanıcısı | FR-16, BR-14 | Must | 6 |
| US-14 | Konu kuyruğu | İşletme Kullanıcısı | FR-17, BR-15 | Must | 5 |
| US-15 | Otomatik seri üretimi | İşletme Kullanıcısı | FR-18, BR-16, NFR-08 | Must | 5 |
| US-16 | Video onayı | İşletme Kullanıcısı | FR-19, BR-17 | Must | 5 |

Toplam: 16 hikâye, 77 kabul kriteri.

## 3. Hikâyeler

### 3.1. Hesap ve marka

#### US-01 — İşletme hesabı oluşturma

> **As a** small business owner, **I want** to register my business with an e-mail and a password, **so that** my brand, videos and social accounts are kept in one place.
> *İşletme sahibi olarak, markamı, videolarımı ve sosyal hesaplarımı tek yerde tutmak için işletmemi e-posta ve parolayla kaydetmek istiyorum.*

İlgili: FR-01, BR-11 · Öncelik: Must

| AC | Tür | Given | When | Then |
|---|---|---|---|---|
| AC-01.1 | Pozitif | `elif@modakahve.example` ile kayıtlı hesap yoktur | Kullanıcı bu e-posta ve `Kahve2026` parolasıyla kayıt olur | Hesap oluşturulur; rol İşletme Kullanıcısı, plan Free, durum Aktif'tir; kullanıcı marka profili ekranına yönlendirilir. |
| AC-01.2 | Negatif | `elif@modakahve.example` ile kayıtlı bir hesap vardır | Kullanıcı `ELIF@modakahve.example` ile kayıt olmaya çalışır | Kayıt `EMAIL_ALREADY_EXISTS` ile reddedilir, yeni hesap oluşmaz. |
| AC-01.3 | Negatif | Kayıt formu açıktır | Kullanıcı parola olarak `kahve2026` (büyük harf yok) girer | Kayıt reddedilir; parola alanında parola kurallarını açıklayan mesaj gösterilir. |
| AC-01.4 | Negatif | Kayıt formu açıktır | Kullanıcı 7 karakterlik `Kahve26` parolasını girer | Kayıt reddedilir (asgari 8 karakter); 8 karakterlik `Kahve262` kabul edilir. |

#### US-02 — Güvenli giriş

> **As a** small business owner, **I want** to log in securely and have my account protected against password guessing, **so that** no one can publish on behalf of my business.
> *İşletme sahibi olarak, işletmem adına başkasının yayın yapamaması için güvenli giriş yapmak ve hesabımın parola denemelerine karşı korunmasını istiyorum.*

İlgili: FR-02, FR-03, BR-10, NFR-04 · Öncelik: Must

| AC | Tür | Given | When | Then |
|---|---|---|---|---|
| AC-02.1 | Pozitif | Aktif bir hesap vardır | Kullanıcı doğru e-posta ve parolayla giriş yapar | Panoya yönlendirilir; yalnızca kendi işletmesinin projelerini ve serilerini görür. |
| AC-02.2 | Negatif | Aktif bir hesapta 4 ardışık başarısız giriş vardır | Kullanıcı 5. kez yanlış parola girer | Hesap 15 dakika kilitlenir; bu süre içinde doğru parolayla yapılan giriş de `ACCOUNT_LOCKED` ile reddedilir. |
| AC-02.3 | Pozitif | Hesap 15 dakika önce kilitlenmiştir | Kullanıcı doğru parolayla giriş yapar | Giriş başarılı olur ve başarısız giriş sayacı sıfırlanır. |
| AC-02.4 | Negatif | Kullanıcı çıkış yapmıştır | Çıkış öncesindeki oturum belirteciyle bir proje sayfası istenir | İstek reddedilir (401) ve kullanıcı giriş ekranına yönlendirilir. |

#### US-12 — Marka profili

> **As a** small business owner, **I want** to describe my business, audience, tone, closing call-to-action and words to avoid once, **so that** every generated video sounds like my brand without repeating these instructions.
> *İşletme sahibi olarak, bu talimatları her seferinde tekrarlamadan her videonun markam gibi konuşması için işletmemi, hedef kitlemi, tonumu, kapanış çağrımı ve kullanılmaması gereken kelimeleri bir kez tanımlamak istiyorum.*

İlgili: FR-15, FR-06, FR-08, BR-12, BR-13 · Öncelik: Must

| AC | Tür | Given | When | Then |
|---|---|---|---|---|
| AC-12.1 | Pozitif | Yeni kayıt olmuş hesabın marka profili yoktur | Kullanıcı Moda Kahve profilini (Bölüm 1) girip kaydeder | Profil kaydedilir; kullanıcı proje ve seri oluşturabilir. |
| AC-12.2 | Negatif | Hesabın marka profili yoktur | Kullanıcı proje oluşturmaya çalışır | İşlem `BRAND_PROFILE_REQUIRED` ile reddedilir; kullanıcı marka profili ekranına yönlendirilir. |
| AC-12.3 | Negatif | Marka profili formu açıktır | Kullanıcı 1 karakterlik "M" işletme adını veya "taze kahve" (boşluk içeren) yasaklı kelimesini girer | Kayıt `VALIDATION_ERROR` ile reddedilir; hatalı alan belirtilir. (2 karakterlik "MK" kabul edilir.) |
| AC-12.4 | Pozitif | Profilde kapanış çağrısı "Siparişler için profildeki linke tıklayın" tanımlıdır | Kullanıcı bir projenin videosunu oluşturur | Videonun son sahnesi boyunca kapanış çağrısı ekranda görünür. |
| AC-12.5 | Negatif | Profilde yasaklı kelime "ucuz" tanımlıdır | Kullanıcı kendi senaryosunda "Kahvelerimiz artık daha ucuza" cümlesini kaydetmeye çalışır | Kayıt `BRAND_WORD_VIOLATION` ile reddedilir ve "ucuza" kelimesi işaretlenir. |
| AC-12.6 | Negatif | Mock AI servisi her denemede "ucuz" kelimesini içeren senaryo döndürecek şekilde ayarlıdır | Kullanıcı "Senaryo üret"e basar | Sistem 3 deneme yapar (1 + 2 tekrar); ardından `AI_INVALID_OUTPUT` gösterilir ve senaryo kaydedilmez. |

#### US-03 — Sosyal hesap bağlama

> **As a** small business owner, **I want** to connect my business's YouTube, TikTok and Instagram accounts, **so that** AIVO can publish videos to them for me.
> *İşletme sahibi olarak, AIVO'nun benim yerime video yayınlayabilmesi için işletmemin YouTube, TikTok ve Instagram hesaplarını bağlamak istiyorum.*

İlgili: FR-04, NFR-03 · Öncelik: Must

| AC | Tür | Given | When | Then |
|---|---|---|---|---|
| AC-03.1 | Pozitif | Kullanıcının bağlı Instagram hesabı yoktur | Kullanıcı Instagram'ı seçip platform (sandbox) yetkilendirme ekranında onay verir | Hesap "Aktif" durumuyla Sosyal Hesaplar listesinde görünür; ekranda ve API yanıtında erişim belirteci görünmez. |
| AC-03.2 | Negatif | `@modakahve` Instagram hesabı kullanıcıya Aktif olarak bağlıdır | Kullanıcı aynı hesabı yeniden bağlamaya çalışır | İşlem `ACCOUNT_ALREADY_CONNECTED` ile reddedilir. |
| AC-03.3 | Pozitif | Bağlı hesabın belirteç süresi dolmuştur (durum: Süresi doldu) | Kullanıcı aynı hesabı yeniden bağlar | Yeni kayıt oluşmaz; mevcut hesap Aktif olur. |
| AC-03.4 | Pozitif | Bağlı hesaba ait 2 planlı (SCHEDULED) yayın ve bu hesabı kullanan 1 aktif seri vardır | Kullanıcı hesap bağlantısını kaldırır | Hesap listeden kalkar; 2 yayın İptal edildi, seri Duraklatıldı durumuna geçer ve bildirimler oluşur. |

### 3.2. Video üretimi

#### US-04 — Video projesi ve senaryo

> **As a** small business owner, **I want** to create a one-off video from a topic, either with an AI-written script or with my own text, **so that** I can quickly announce things like a new product or a campaign.
> *İşletme sahibi olarak, yeni bir ürün veya kampanya gibi şeyleri hızlıca duyurabilmek için bir konudan, AI'ın yazdığı ya da kendi yazdığım metinle tek seferlik video oluşturmak istiyorum.*

İlgili: FR-05, FR-06, BR-01, BR-02, BR-13, BR-18 · Öncelik: Must

| AC | Tür | Given | When | Then |
|---|---|---|---|---|
| AC-04.1 | Pozitif | Moda Kahve marka profili tanımlıdır | Konu "Yeni kış menümüzdeki tarçınlı latte", platform Instagram Reels, dil TR, ses TR_FEMALE, görsel stil MINIMAL, süre 45 sn ile proje oluşturup "Senaryo üret"e basar | Başlık ve 3–8 sahneden oluşan, samimi tonda senaryo gösterilir; her sahnede anlatım ve görsel tanımı vardır; proje "Senaryo hazır" durumundadır. |
| AC-04.2 | Negatif | Proje oluşturma formu açıktır | Konu alanına baş ve sonunda boşluk bulunan "&nbsp; Yeni menü &nbsp;" girilir (kırpıldıktan sonra 9 karakter) | Proje oluşturulmaz; konunun 10–500 karakter olması gerektiği belirtilir. (10 karakterlik "Yeni menüm" kabul edilir.) |
| AC-04.3 | Negatif | Hedef platformlar YouTube Shorts ve TikTok seçilmiştir | Hedef süre 61 sn girilir | Proje oluşturulmaz; seçilen platformlar için azami sürenin 60 sn olduğu belirtilir. |
| AC-04.4 | Negatif | AI servisi yanıt vermemektedir (mock: zaman aşımı) | Kullanıcı Taslak durumundaki projede "Senaryo üret"e basar | En geç 30 sn sonra `AI_SERVICE_UNAVAILABLE` mesajı gösterilir; proje Taslak durumunda kalır. |
| AC-04.5 | Negatif | AI servisi 2 sahneli senaryo döndürmektedir (mock: geçersiz çıktı) | Kullanıcı "Senaryo üret"e basar | `AI_INVALID_OUTPUT` hatası gösterilir; geçersiz senaryo kaydedilmez. |
| AC-04.6 | Pozitif | Proje Taslak durumundadır | Kullanıcı "Kendi senaryomu gir"i seçer; başlık ve boş satırlarla ayrılmış 4 paragraflık (toplam 400 karakter) metin girer | Senaryo 4 sahne olarak kaydedilir; proje "Senaryo hazır" olur. (2 paragraflık metin `VALIDATION_ERROR` ile reddedilir.) |
| AC-04.7 | Negatif | Proje oluşturma formunda dil TR seçilmiştir | Kullanıcı ses olarak EN_MALE seçer | Proje oluşturulmaz; sesin proje diliyle uyumlu olması gerektiği belirtilir. |

#### US-05 — Senaryoyu düzenleme

> **As a** small business owner, **I want** to edit, add or remove scenes in the script, **so that** the video mentions my products exactly the way I want.
> *İşletme sahibi olarak, videonun ürünlerimden tam istediğim gibi bahsetmesi için senaryodaki sahneleri düzenlemek, eklemek ve silmek istiyorum.*

İlgili: FR-07 · Öncelik: Must

| AC | Tür | Given | When | Then |
|---|---|---|---|---|
| AC-05.1 | Pozitif | Proje "Senaryo hazır" durumunda ve 5 sahnelidir | Kullanıcı 2. sahnenin anlatımını değiştirip kaydeder | Değişiklik kalıcı olarak kaydedilir; sayfa yenilendiğinde yeni metin görünür. |
| AC-05.2 | Negatif | Proje 3 sahnelidir | Kullanıcı bir sahneyi silip kaydetmeye çalışır | Kayıt reddedilir; senaryonun en az 3 sahne içermesi gerektiği belirtilir, senaryo değişmez. |
| AC-05.3 | Pozitif | Proje "Video hazır" durumundadır ve aktif yayını yoktur | Kullanıcı bir sahneyi düzenleyip kaydeder | Proje "Senaryo hazır" durumuna döner; mevcut video geçersiz olur ve yeniden render gerekir. |
| AC-05.4 | Negatif | Projenin planlı (SCHEDULED) bir yayını vardır | Kullanıcı senaryoyu düzenleyip kaydetmeye çalışır | Kayıt `PROJECT_HAS_ACTIVE_POSTS` ile reddedilir; kullanıcıya önce yayını iptal etmesi gerektiği belirtilir. |

#### US-06 — Video oluşturma

> **As a** small business owner, **I want** the system to turn the script into a vertical video with voice-over, subtitles and my closing call-to-action, **so that** I get a ready-to-post video without editing software.
> *İşletme sahibi olarak, kurgu yazılımı kullanmadan paylaşıma hazır video elde etmek için sistemin senaryoyu seslendirmeli, altyazılı ve kapanış çağrılı dikey videoya dönüştürmesini istiyorum.*

İlgili: FR-08, BR-03, NFR-02 · Öncelik: Must

| AC | Tür | Given | When | Then |
|---|---|---|---|---|
| AC-06.1 | Pozitif | Free plandaki hesabın bu ay 9 render'ı vardır; proje "Senaryo hazır"dır | Kullanıcı "Video oluştur"a basar | Render başlar; tamamlandığında proje "Video hazır" olur, 1080×1920 MP4 video seçilen sesle önizlenebilir, altyazılar görünür, video süresi gösterilir ve "Video hazır" bildirimi oluşur. |
| AC-06.2 | Negatif | Free plandaki hesabın bu ay 10 render'ı vardır | Kullanıcı "Video oluştur"a basar | Render başlamaz; `QUOTA_EXCEEDED` mesajı gösterilir, proje durumu değişmez. |
| AC-06.3 | Negatif | Mock TTS servisi hata verecek şekilde ayarlanmıştır | Kullanıcı render başlatır | Proje "Render başarısız" durumuna geçer, hata nedeni ve "Render başarısız" bildirimi gösterilir; kota kullanımı artmaz. |
| AC-06.4 | Pozitif | Proje "Render başarısız" durumundadır, kota uygundur, servis düzelmiştir | Kullanıcı yeniden "Video oluştur"a basar | Render yeniden başlar ve başarıyla tamamlanır. |

#### US-07 — Açıklama ve hashtag hazırlama

> **As a** small business owner, **I want** AI-suggested captions and hashtags in my brand's tone for each platform that I can edit, **so that** my posts are discoverable and fit each platform's limits.
> *İşletme sahibi olarak, gönderilerimin bulunabilir olması ve platform limitlerine uyması için her platforma özel, markamın tonunda ve düzenleyebileceğim açıklama ve hashtag önerileri istiyorum.*

İlgili: FR-09, BR-07, BR-13 · Öncelik: Should

| AC | Tür | Given | When | Then |
|---|---|---|---|---|
| AC-07.1 | Pozitif | Projenin hedef platformları TikTok ve Instagram Reels'tir | Kullanıcı "Açıklama öner"e basar | Her iki platform için ayrı açıklama ve hashtag listesi gösterilir. |
| AC-07.2 | Negatif | YouTube Shorts açıklaması düzenlenmektedir | Kullanıcı hashtag'lerle birlikte 101 karakterlik bir yayın metni kaydetmeye çalışır | Kayıt reddedilir; YouTube Shorts için azami 100 karakter olduğu belirtilir. |
| AC-07.3 | Negatif | Açıklama düzenlenmektedir | Kullanıcı 31 hashtag veya `#kahve kahve` gibi boşluk içeren bir hashtag girer | Kayıt `CAPTION_INVALID` ile reddedilir; hatalı hashtag belirtilir. |

### 3.3. Yayın

#### US-08 — Elle yayın planlama

> **As a** small business owner, **I want** to schedule a finished video to one of my business accounts at a chosen time, **so that** announcements go out when my customers are online.
> *İşletme sahibi olarak, duyurularımın müşterilerim çevrimiçiyken yayınlanması için hazır videoyu işletme hesaplarımdan birine seçtiğim zamanda yayınlanmak üzere planlamak istiyorum.*

İlgili: FR-10, BR-04, BR-05, BR-06, BR-07 · Öncelik: Must

| AC | Tür | Given | When | Then |
|---|---|---|---|---|
| AC-08.1 | Pozitif | Hedef platformu YouTube Shorts olan projenin 45 sn'lik videosu hazırdır; YouTube Shorts hesabı Aktiftir; hesapta başka yayın yoktur | Kullanıcı yayını şimdiden 1 gün sonrasına, geçerli bir açıklamayla planlar | Yayın "Planlandı" durumuyla listede görünür. |
| AC-08.2 | Negatif | Proje henüz render edilmemiştir | Kullanıcı yayın planlamaya çalışır | İşlem `VIDEO_NOT_RENDERED` ile reddedilir. |
| AC-08.3 | Negatif | Hedef platformları TikTok ve Instagram Reels olan projenin render edilen videosu 92 sn'dir | Kullanıcı videoyu Instagram Reels hesabına planlamaya çalışır | İşlem `DURATION_OUT_OF_RANGE` ile reddedilir (azami 90 sn). Aynı video TikTok hesabına (azami 180 sn) planlanabilir. |
| AC-08.4 | Negatif | Planlama ekranı açıktır | Kullanıcı yayın zamanı olarak şimdiden 14 dakika sonrasını seçer | İşlem `SCHEDULE_OUT_OF_WINDOW` ile reddedilir; 15 dakika sonrası kabul edilir. |
| AC-08.5 | Negatif | Hesapta 20:00'ye planlı bir yayın vardır | Kullanıcı aynı hesaba 20:59 için yayın planlar | İşlem `SCHEDULE_CONFLICT` ile reddedilir; 21:00 kabul edilir. |
| AC-08.6 | Negatif | Hesabın belirteç süresi dolmuştur | Kullanıcı bu hesaba yayın planlamaya çalışır | İşlem `ACCOUNT_NOT_AVAILABLE` ile reddedilir; kullanıcıya hesabı yeniden bağlaması önerilir. |
| AC-08.7 | Negatif | Projenin tek hedef platformu TikTok'tur; kullanıcının Aktif bir Instagram hesabı vardır | Kullanıcı videoyu Instagram hesabına planlamaya çalışır | İşlem `PLATFORM_NOT_TARGETED` ile reddedilir. |

#### US-09 — Planlı yayını iptal etme veya taşıma

> **As a** small business owner, **I want** to cancel or reschedule a planned post, **so that** I can react when a campaign changes or the shop is closed.
> *İşletme sahibi olarak, bir kampanya değiştiğinde veya dükkân kapalı olduğunda uyum sağlamak için planlı bir yayını iptal etmek veya başka zamana taşımak istiyorum.*

İlgili: FR-11, BR-05, BR-06, BR-08 · Öncelik: Must

| AC | Tür | Given | When | Then |
|---|---|---|---|---|
| AC-09.1 | Pozitif | Yayın 2 saat sonrasına planlıdır | Kullanıcı yayını iptal eder | Yayın "İptal edildi" durumuna geçer ve zamanı geldiğinde yayınlanmaz. |
| AC-09.2 | Negatif | Yayının planlanan zamanına 4 dakika vardır | Kullanıcı yayını iptal etmeye çalışır | İşlem `CANCEL_WINDOW_CLOSED` ile reddedilir. (5 dakika kala yapılan iptal kabul edilir.) |
| AC-09.3 | Pozitif | Yayın yarın 10:00'a planlıdır; hesapta başka yayın yoktur | Kullanıcı yayını yarın 18:00'e taşır | Yayının planlanan zamanı 18:00 olarak güncellenir; durum "Planlandı" kalır. |
| AC-09.4 | Negatif | Yayın "Yayınlandı" durumundadır | Kullanıcı yayını iptal etmeye çalışır | İşlem `POST_STATE_INVALID` ile reddedilir. |

#### US-10 — Otomatik yayın ve takip

> **As a** small business owner, **I want** posts to be published automatically with retries on temporary errors and to be notified about the outcome, **so that** I can run my shop without watching the app.
> *İşletme sahibi olarak, uygulamayı izlemeden dükkânımı yönetebilmek için yayınların otomatik yapılmasını, geçici hatalarda yeniden denenmesini ve sonuçtan haberdar edilmeyi istiyorum.*

İlgili: FR-12, FR-13, BR-09, NFR-08 · Öncelik: Must

| AC | Tür | Given | When | Then |
|---|---|---|---|---|
| AC-10.1 | Pozitif | Sandbox platform başarı döndürecek şekilde ayarlıdır; yayın 10:00'a planlıdır | Saat 10:00 olur | En geç 10:02'de yükleme başlar; yayın "Yayınlandı" olur, gönderi bağlantısı görünür ve "Yayınlandı" bildirimi oluşur. |
| AC-10.2 | Pozitif | Sandbox platform ilk denemede HTTP 503, ikincide başarı döndürür | Yayının zamanı gelir | İlk deneme başarısız olur, yayın "Yeniden denenecek" durumuna geçer; yaklaşık 1 dk sonra ikinci denemede "Yayınlandı" olur; iki deneme de geçmişte görünür. |
| AC-10.3 | Negatif | Sandbox platform her denemede HTTP 503 döndürür | Yayının zamanı gelir | Toplam 4 deneme yapılır (1, 5 ve 15 dk aralıklarla); ardından yayın "Başarısız" olur ve "Yayın başarısız" bildirimi oluşur. |
| AC-10.4 | Negatif | Sandbox platform HTTP 401 (geçersiz belirteç) döndürür | Yayının zamanı gelir | Yeniden deneme yapılmaz; yayın hemen "Başarısız" olur ve bildirim oluşur. |

### 3.4. İçerik serisi ve onay

#### US-13 — İçerik serisi oluşturma

> **As a** small business owner, **I want** to define a content series with a theme, an account and a weekly schedule, **so that** my business posts regularly without me starting each video.
> *İşletme sahibi olarak, her videoyu tek tek başlatmadan işletmemin düzenli paylaşım yapması için bir içerik başlığı, hesap ve haftalık takvimden oluşan bir seri tanımlamak istiyorum.*

İlgili: FR-16, BR-02, BR-14, BR-18 · Öncelik: Must

| AC | Tür | Given | When | Then |
|---|---|---|---|---|
| AC-13.1 | Pozitif | Moda Kahve'nin Aktif Instagram hesabı vardır | Kullanıcı "Kahve demleme ipuçları" serisini Salı ve Cuma 18:00, TR, TR_FEMALE, MINIMAL, 45 sn, onay modu "Onayımı bekle" ile oluşturur, kuyruğa 1 konu ekler ve "Aktifleştir"e basar | Seri önce "Duraklatıldı" olarak oluşturulur; aktifleştirmeden sonra "Aktif" olur ve bir sonraki paylaşım zamanı gösterilir. |
| AC-13.2 | Negatif | Serinin konu kuyruğu boştur | Kullanıcı "Aktifleştir"e basar | İşlem `QUEUE_EMPTY` ile reddedilir; seri Duraklatıldı kalır. |
| AC-13.3 | Negatif | Free plandaki hesabın 1 Aktif serisi vardır | Kullanıcı ikinci bir seriyi aktifleştirmeye çalışır | İşlem `SERIES_LIMIT_EXCEEDED` ile reddedilir. |
| AC-13.4 | Negatif | Seri Aktif durumdadır | Kullanıcı paylaşım saatini değiştirmeye çalışır | İşlem `SERIES_STATE_INVALID` ile reddedilir; kullanıcıya önce seriyi duraklatması gerektiği belirtilir. |
| AC-13.5 | Negatif | Pro plandaki hesabın Instagram hesabını kullanan, Salı 18:00'de paylaşım yapan Aktif bir serisi vardır | Kullanıcı aynı hesabı kullanan ve Salı 18:30'da paylaşım yapan ikinci seriyi aktifleştirmeye çalışır | İşlem `SCHEDULE_CONFLICT` ile reddedilir; saat 19:00 yapıldığında aktifleştirme kabul edilir. |
| AC-13.6 | Pozitif | Serinin 1 onay bekleyen ve 1 planlı yayını vardır | Kullanıcı seriyi durdurur | Seri "Durduruldu" olur ve yeniden aktifleştirilemez; 2 yayın İptal edildi durumuna geçer. |

#### US-14 — Konu kuyruğu

> **As a** small business owner, **I want** to fill a series with my own topics or pick from AI suggestions based on my brand, **so that** the videos talk about my actual products and services.
> *İşletme sahibi olarak, videoların gerçekten benim ürün ve hizmetlerimden bahsetmesi için seriyi kendi konularımla doldurmak ya da markama göre AI'ın önerdiği konulardan seçmek istiyorum.*

İlgili: FR-17, BR-01, BR-15 · Öncelik: Must

| AC | Tür | Given | When | Then |
|---|---|---|---|---|
| AC-14.1 | Pozitif | Serinin kuyruğunda 2 konu vardır | Kullanıcı "V60 ile filtre kahve nasıl demlenir" konusunu ekler | Konu kuyruğun 3. sırasına eklenir. |
| AC-14.2 | Negatif | Kuyrukta "V60 ile filtre kahve nasıl demlenir" konusu bekliyor | Kullanıcı "v60 ile filtre kahve nasıl demlenir " konusunu eklemeye çalışır | İşlem `TOPIC_DUPLICATE` ile reddedilir. |
| AC-14.3 | Negatif | Kuyrukta 100 konu vardır | Kullanıcı yeni bir konu eklemeye çalışır | İşlem `QUEUE_FULL` ile reddedilir. (99 konu varken ekleme kabul edilir.) |
| AC-14.4 | Pozitif | Marka profili ve içerik başlığı tanımlıdır | Kullanıcı "Konu öner"e basar ve önerilerden 2'sini seçer | 5 öneri gösterilir; hiçbiri kuyruktaki bir konuyla aynı değildir; yalnızca seçilen 2 öneri kuyruğun sonuna eklenir. |
| AC-14.5 | Pozitif | Kuyrukta 3 konu vardır | Kullanıcı 3. konuyu 1. sıraya taşır | Kuyruk sırası güncellenir; bir sonraki üretimde bu konu kullanılır. |

#### US-15 — Otomatik seri üretimi

> **As a** small business owner, **I want** the series to produce the next video a day in advance from the queue, **so that** I only need to review it instead of creating it.
> *İşletme sahibi olarak, videoyu hazırlamak yerine yalnızca gözden geçirmem için serinin bir sonraki videoyu kuyruktan bir gün önceden üretmesini istiyorum.*

İlgili: FR-18, BR-03, BR-16, NFR-08 · Öncelik: Must

| AC | Tür | Given | When | Then |
|---|---|---|---|---|
| AC-15.1 | Pozitif | Seri Aktif, onay modu "Onayımı bekle", sonraki paylaşım Salı 18:00, kuyrukta 3 konu var | Saat Pazartesi 18:00 olur (veya test modunda "Sonraki slotu çalıştır" kullanılır) | En geç 18:02'de üretim başlar; kuyruğun ilk konusu için video ve açıklama üretilir; Salı 18:00 için "Onay bekliyor" durumunda yayın oluşur ve "Onay gerekiyor" bildirimi gelir; kuyrukta 2 konu kalır. |
| AC-15.2 | Pozitif | AC-15.1 ile aynı, ancak onay modu "Otomatik yayınla"dır | Üretim zamanı gelir | Yayın doğrudan "Planlandı" durumunda oluşur. |
| AC-15.3 | Negatif | Seri Aktif, ancak kuyruktaki son konu önceki slotta kullanılmıştır | Bir sonraki üretim zamanı gelir | Çalıştırma "Atlandı" (neden: kuyruk boş) olarak kaydedilir; seri "Duraklatıldı" olur ve bildirim gelir. Konu eklense bile seri kendiliğinden aktifleşmez. |
| AC-15.4 | Negatif | Free plandaki hesabın bu ay 10 render'ı vardır; seri Aktiftir | Üretim zamanı gelir | Çalıştırma `QUOTA_EXCEEDED` nedeniyle atlanır; seri Duraklatıldı olur ve bildirim gelir. |
| AC-15.5 | Negatif | Mock TTS servisi hata verecek şekilde ayarlıdır | Üretim zamanı gelir | Çalıştırma "Atlandı" (neden: render hatası) olur; konu kuyruğun başına döner; seri Aktif kalır ve bildirim gelir. |

#### US-16 — Video onayı

> **As a** small business owner, **I want** to preview each series video and approve or reject it before it is posted, **so that** nothing goes out under my brand without my consent.
> *İşletme sahibi olarak, markam adına iznim olmadan hiçbir şey paylaşılmaması için her seri videosunu paylaşılmadan önce izleyip onaylamak veya reddetmek istiyorum.*

İlgili: FR-19, BR-17 · Öncelik: Must

| AC | Tür | Given | When | Then |
|---|---|---|---|---|
| AC-16.1 | Pozitif | Salı 18:00 için onay bekleyen bir yayın vardır; saat Salı 12:00'dir | Kullanıcı videoyu izleyip "Onayla"ya basar | Yayın "Planlandı" olur ve 18:00'de otomatik yayınlanır. |
| AC-16.2 | Pozitif | Onay bekleyen yayın 18:00 içindir | Kullanıcı tam 17:00'de onaylar | Onay kabul edilir (sınır dâhil). |
| AC-16.3 | Negatif | Onay bekleyen yayın 18:00 içindir | Kullanıcı 17:01'de onaylamaya çalışır | İşlem `APPROVAL_WINDOW_CLOSED` ile reddedilir. |
| AC-16.4 | Pozitif | Onay bekleyen bir yayın vardır | Kullanıcı "Reddet"e basar | Yayın "Reddedildi" olur ve paylaşılmaz; konusu kuyruktan çıkarılır. |
| AC-16.5 | Negatif | Onay bekleyen yayın 18:00 içindir ve kullanıcı işlem yapmaz | Saat 17:00'yi geçer | En geç 17:01'de yayın "Süresi doldu" olur; konu kuyruğun başına döner ve "Onay süresi doldu" bildirimi gelir. |

### 3.5. Yönetim

#### US-11 — Hesap yönetimi

> **As a** system administrator, **I want** to suspend or reactivate business accounts and change their plan, **so that** I can prevent abuse and manage service capacity.
> *Sistem yöneticisi olarak, kötüye kullanımı önlemek ve servis kapasitesini yönetmek için işletme hesaplarını askıya almak, yeniden aktifleştirmek ve planlarını değiştirmek istiyorum.*

İlgili: FR-14, FR-03 · Öncelik: Must

| AC | Tür | Given | When | Then |
|---|---|---|---|---|
| AC-11.1 | Pozitif | Aktif bir hesabın 1 planlı yayını ve 1 aktif serisi vardır | Sistem yöneticisi hesabı askıya alır | Kullanıcı giriş yapamaz (`ACCOUNT_SUSPENDED`); açık oturumundaki sonraki istekler reddedilir; planlı yayın İptal edildi, seri Duraklatıldı olur. |
| AC-11.2 | Pozitif | Free plandaki hesabın bu ay 10 render'ı vardır | Sistem yöneticisi planı Pro yapar | Kullanıcı yeni render başlatabilir (kota 100). |
| AC-11.3 | Negatif | Sistem yöneticisi giriş yapmıştır | Sistem yöneticisi kendi hesabını askıya almaya çalışır | İşlem `CANNOT_SUSPEND_SELF` ile reddedilir. |
| AC-11.4 | Negatif | İşletme Kullanıcısı rolünde bir kullanıcı giriş yapmıştır | Kullanıcı yönetim ekranındaki hesap listesine erişmeye çalışır | Erişim reddedilir (403). |
| AC-11.5 | Pozitif | Pro plandaki hesabın 3 aktif serisi vardır | Sistem yöneticisi planı Free yapar | Hesabın 3 serisi de Duraklatıldı olur ve kullanıcıya bildirim gelir; kullanıcı yalnızca 1 seriyi yeniden aktifleştirebilir. |

## 4. Hikâye – gereksinim eşleşmesi

| Gereksinim | User Story / Acceptance Criteria |
|---|---|
| FR-01 | US-01 / AC-01.1–AC-01.4 |
| FR-02 | US-02 / AC-02.1–AC-02.4 |
| FR-03 | US-02 / AC-02.1, AC-02.4; US-11 / AC-11.4 |
| FR-04 | US-03 / AC-03.1–AC-03.4 |
| FR-05 | US-04 / AC-04.1–AC-04.3, AC-04.7 |
| FR-06 | US-04 / AC-04.1, AC-04.4–AC-04.6; US-12 / AC-12.5, AC-12.6 |
| FR-07 | US-05 / AC-05.1–AC-05.4 |
| FR-08 | US-06 / AC-06.1–AC-06.4; US-12 / AC-12.4 |
| FR-09 | US-07 / AC-07.1–AC-07.3 |
| FR-10 | US-08 / AC-08.1–AC-08.7 |
| FR-11 | US-09 / AC-09.1–AC-09.4 |
| FR-12 | US-10 / AC-10.1–AC-10.4 |
| FR-13 | US-10 / AC-10.1, AC-10.3; US-06 / AC-06.1, AC-06.3; US-15 / AC-15.1, AC-15.3; US-16 / AC-16.5 |
| FR-14 | US-11 / AC-11.1–AC-11.3, AC-11.5 |
| FR-15 | US-12 / AC-12.1–AC-12.3 |
| FR-16 | US-13 / AC-13.1–AC-13.6 |
| FR-17 | US-14 / AC-14.1–AC-14.5 |
| FR-18 | US-15 / AC-15.1–AC-15.5 |
| FR-19 | US-16 / AC-16.1–AC-16.5 |
| NFR-01, NFR-05, NFR-06, NFR-07, NFR-09 | N/A (user story ile doğrudan ilişkili değil; SRS'teki ölçüm yöntemiyle test edilir) |
| NFR-02 | US-06 (ilişkili; kabul kriteri SRS'te) |
| NFR-03 | US-03 / AC-03.1 |
| NFR-04 | US-02 / AC-02.4; US-11 / AC-11.4 |
| NFR-08 | US-10 / AC-10.1; US-15 / AC-15.1 |

## 5. UAT için önerilen senaryolar

Bağımsız kabul ekibinin en az 5 senaryoyu yürütmesi beklenir. Seri senaryolarında SRS C-07 test modu açık olmalıdır. İşveren ekibi aşağıdaki senaryoları önerir:

| UAT senaryosu | Kapsadığı kabul kriterleri |
|---|---|
| UAT-01 İşletme kaydı, marka profili ve sosyal hesap bağlama | AC-01.1, AC-12.1, AC-12.2, AC-03.1 |
| UAT-02 Tek seferlik kampanya videosu: proje, AI senaryo, düzenleme, render | AC-04.1, AC-05.1, AC-06.1, AC-12.4 |
| UAT-03 Kendi senaryosuyla video ve yasaklı kelime denetimi | AC-04.6, AC-12.5 |
| UAT-04 Elle yayın planlama ve kural ihlalleri | AC-08.1, AC-08.4, AC-08.5, AC-09.1 |
| UAT-05 İçerik serisi kurma: seri, konu kuyruğu, AI konu önerisi, aktifleştirme | AC-13.1, AC-13.2, AC-14.1, AC-14.4 |
| UAT-06 Seri videosunun üretilmesi, onaylanması ve yayınlanması | AC-15.1, AC-16.1, AC-10.1 |
| UAT-07 Seri videosunun reddedilmesi | AC-16.4 |
