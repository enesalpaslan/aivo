# Project Vision Document

<div class="subtitle">AIVO — Sosyal Medya Platformları İçin AI Video Otomasyonu (İşletme sürümü)</div>

<div class="meta" markdown="1">

| Alan | Değer |
|---|---|
| Doküman ID | AIVO-VIS |
| Sürüm | 1.1 |
| Tarih | 06.12.2026 |
| Durum | Onaya sunuldu |
| Hazırlayan | İşveren (Product Owner) ekibi — [Öğrenci 1], [Öğrenci 2] |
| Ders | Yazılım Doğrulama ve Geçerleme, 2026–2027 Güz — Doç. Dr. Serap ERGÜN |
| İlgili dokümanlar | SRS (AIVO-SRS v1.1), User Stories (AIVO-US v1.1), Use Case Specs (AIVO-UC v1.1), Requirements Review (AIVO-RR v1.1) |

</div>

**Revizyon geçmişi**

| Sürüm | Tarih | Açıklama | Hazırlayan |
|---|---|---|---|
| 1.0 | 05.12.2026 | İlk yayın (hedef kullanıcı: bireysel içerik üreticileri ve KOBİ'ler) | İşveren ekibi |
| 1.1 | 06.12.2026 | Ürün KOBİ'lere özel konumlandırıldı; marka profili, içerik serisi ve onay akışı eklendi; BO-06 ve SC-08, SC-09 eklendi | İşveren ekibi |

[TOC]

## 1. Amaç

Bu doküman, AIVO ürününün neden geliştirildiğini, kimin için geliştirildiğini, hangi sınırlar içinde kalacağını ve başarısının nasıl ölçüleceğini tanımlar. Doküman, işveren (Product Owner) rolündeki ekibin geliştirici/QA ekibine ve bağımsız kabul ekibine verdiği üst düzey çerçevedir. Ayrıntılı ve test edilebilir gereksinimler SRS dokümanında yer alır; bu dokümandaki hedefler SRS'teki gereksinimlerle izlenebilir şekilde ilişkilendirilmiştir (Bölüm 8).

## 2. Problem tanımı

Kısa video formatı (YouTube Shorts, TikTok, Instagram Reels) küçük işletmelerin müşterilerine ulaşmasında en etkili kanallardan biri hâline gelmiştir. Ancak bir kafe, butik, güzellik salonu veya emlak ofisi gibi işletmelerin çoğunda ayrı bir pazarlama ekibi yoktur. Sosyal medya, işletme sahibinin veya bir çalışanın günlük işinin yanında yürüttüğü bir görevdir. Düzenli video paylaşmak için her hafta konu bulmak, senaryo yazmak, seslendirmek, kurgulamak ve her platforma ayrı ayrı yüklemek gerekir; bu da çoğu işletmede birkaç hafta sonra bırakılır.

| Unsur | Açıklama |
|---|---|
| Problem | KOBİ'ler düzenli, markalarına uygun kısa video üretip yayınlamak için gereken zamana, beceriye ve ekibe sahip değildir. |
| Etkilediği kişiler | Kendi sosyal medyasını yöneten KOBİ sahipleri ve çalışanları (ör. kafe, restoran, butik, güzellik salonu, spor salonu, emlak ofisi, kurs). |
| Etkisi | Düzensiz veya tamamen durmuş paylaşım takvimi; markayla uyumsuz, tutarsız içerik; ajans hizmeti almanın yüksek maliyeti. |
| Başarılı bir çözüm | İşletmenin markasını bir kez tanıttığı, ardından belirlediği takvimde konu kuyruğundan otomatik olarak markaya uygun video üretip onayından sonra yayınlayan bir sistem. |

## 3. Ürün konumlandırması

**AIVO**, ayrı bir pazarlama ekibi olmayan KOBİ'ler için; işletmenin marka profiline (sektör, hedef kitle, ton, kapanış çağrısı, yasaklı kelimeler) göre yapay zekâ ile kısa dikey videolar üreten ve bunları **içerik serileri** hâlinde, işletmenin belirlediği günlerde ve saatlerde YouTube Shorts, TikTok ve Instagram Reels hesaplarında **onay akışıyla** yayınlayan bir web uygulamasıdır.

Bireysel "yüzsüz kanal" araçlarından farkı, rastgele niş içerik değil işletmenin kendi ürün ve hizmetlerini anlatan, markaya bağlı içerik üretmesidir. Ajans hizmetinden farkı ise düşük maliyetli ve sürekli çalışan bir otomasyon olmasıdır.

## 4. Paydaşlar ve hedef kullanıcılar

### 4.1. Paydaşlar

| Paydaş | Rolü / ilgisi |
|---|---|
| İşveren (Product Owner) ekibi | Gereksinimleri tanımlar, önceliklendirir, kabul kriterlerini belirler. |
| Geliştirici ve QA ekibi | Uygulamayı geliştirir, test eder, kalite kanıtı üretir (aynı grup, Aşama 2). |
| Bağımsız kabul ekibi | Ders sorumlusunun eşleştirdiği başka grup; kabul kriterleri üzerinden UAT yapar. |
| Ders sorumlusu | Proje konusunu onaylar, teslimleri değerlendirir. |
| Harici servis sağlayıcılar | Yapay zekâ (metin üretimi, seslendirme, görsel) ve sosyal medya platform API'leri. |

### 4.2. Kullanıcı sınıfları

| Kullanıcı | Açıklama | Temel ihtiyaç |
|---|---|---|
| İşletme Kullanıcısı | Sistemin birincil kullanıcısı. Bir işletmeyi temsil eden hesap; genellikle işletme sahibi veya sosyal medyadan sorumlu bir çalışan. Teknik ve kurgu bilgisi sınırlı, zamanı kısıtlı. | Az eforla, markasına uygun ve düzenli kısa video yayınlamak; yayına çıkan içerik üzerinde son sözü söylemek. |
| Sistem Yöneticisi | AIVO'yu işleten kişi. | Hesapları ve kullanım planlarını yönetmek, kötüye kullanımı engellemek. |

**Örnek kullanıcı (persona):** *Elif, Kadıköy'de 2 şubeli bir kahve dükkânı işletiyor.* Instagram ve TikTok hesapları var ama son 2 ayda yalnızca 3 video paylaşabildi. Haftada 3 video paylaşmak istiyor: Salı ve Cuma "Kahve demleme ipuçları", Pazar "Menüden bir ürün". Videoların mağazanın samimi diliyle konuşmasını, sonunda "Siparişler için profildeki linke tıklayın" yazmasını ve "ucuz" kelimesinin hiç geçmemesini istiyor. Her videoyu paylaşılmadan önce telefonundan bir kez görmek istiyor.

Sistemle etkileşen insan dışı aktörler: **AI Servisi** (senaryo, açıklama, konu önerisi, seslendirme ve görsel üretimi), **Sosyal Medya Platformu API'si** (hesap bağlama ve video yükleme) ve **Zamanlayıcı** (seri üretimini ve vadesi gelen yayınları tetikleyen sistem bileşeni).

## 5. Ürünün sağlayacağı değer

| Değer | Açıklama |
|---|---|
| Düzenli yayın | İçerik serisi, işletmenin takvimine göre kullanıcı müdahalesi olmadan video üretir; konu kuyruğu bittiğinde haber verir. |
| Marka tutarlılığı | Tüm senaryo ve açıklamalar marka profiline göre üretilir; kapanış çağrısı her videoda yer alır; yasaklı kelimeler yayına çıkamaz. |
| Kontrol | Onay modu sayesinde hiçbir video işletmenin onayı olmadan yayınlanmaz (isteğe bağlı tam otomatik mod). |
| Zaman tasarrufu | Senaryo, seslendirme, altyazı ve kurgu otomatikleşir; işletme yalnızca konu verir ve onaylar. Hazır metni olan işletme kendi senaryosunu da girebilir. |
| Tek noktadan çok platformlu yayın | YouTube Shorts, TikTok ve Instagram Reels hesapları tek panelden yönetilir; platform kuralları yayın öncesi otomatik denetlenir. |
| Maliyet kontrolü | Plan bazlı aylık üretim kotası ve seri limiti, yapay zekâ servis maliyetlerini öngörülebilir kılar. |

## 6. İş hedefleri ve başarı ölçütleri

### 6.1. İş hedefleri

| ID | İş hedefi |
|---|---|
| BO-01 | Bir kısa videonun konu fikrinden yayına hazır hâle gelmesi için gereken kullanıcı eforunu azaltmak. |
| BO-02 | Birden fazla platformdaki yayınları tek bir uygulamadan planlamak ve izlemek. |
| BO-03 | Planlanan ve seri tarafından üretilen yayınların kullanıcı müdahalesi olmadan, zamanında ve platform kurallarına uygun gerçekleşmesini sağlamak. |
| BO-04 | Yapay zekâ servis kullanımını plan bazlı kota ve seri limitiyle sınırlayarak maliyeti kontrol altında tutmak. |
| BO-05 | Kullanıcı hesaplarını ve bağlı sosyal medya hesap yetkilerini güvenli biçimde korumak. |
| BO-06 | Üretilen tüm içeriğin işletmenin marka profiline uygun olmasını ve işletmenin yayın üzerinde kontrolü elinde tutmasını sağlamak. |

### 6.2. Başarı ölçütleri

Başarı ölçütleri ders kapsamındaki referans test ortamında (SRS Bölüm 2.6) ölçülür.

| ID | Ölçüt | Hedef | Ölçüm yöntemi | İlgili hedef |
|---|---|---|---|---|
| SC-01 | İlk kez kullanan bir kullanıcının kayıt olup marka profili oluşturması, proje oluşturması ve render başlatması için geçen süre (render bekleme süresi hariç) | Ortanca ≤ 7 dakika | Kullanılabilirlik testi, en az 3 katılımcı (NFR-07) | BO-01 |
| SC-02 | 60 saniyelik bir videonun render süresi | 10 ölçümün en az 9'unda ≤ 120 sn | Zaman ölçümü (NFR-02) | BO-01 |
| SC-03 | Planlanan yayınların ve seri çalıştırmalarının zamanında başlatılması | %100'ü hedef zamandan en geç 2 dk sonra başlar | Sistem testi, zaman damgası karşılaştırması (NFR-08) | BO-02, BO-03 |
| SC-04 | Platform kuralı ihlal eden yayın planlarının engellenmesi | Kural ihlali içeren planlama isteklerinin %100'ü reddedilir | Karar tablosu tabanlı sistem testleri (BR-04…BR-07) | BO-03 |
| SC-05 | Kota ve seri limitinin aşılmasının engellenmesi | Limit aşan render ve seri aktifleştirme isteklerinin %100'ü reddedilir | Sınır değer testleri (BR-03, BR-14) | BO-04 |
| SC-06 | Hassas veri koruması | Veritabanında düz metin parola ve düz metin platform token'ı sayısı = 0 | İnceleme + otomatik test (NFR-03) | BO-05 |
| SC-07 | Bağımsız kabul | UAT senaryolarının en az %80'i Pass ve açık kritik hata yok | Bağımsız UAT raporu | Tümü |
| SC-08 | Marka kuralına aykırı içeriğin engellenmesi | Yasaklı kelime içeren senaryo veya yayın metninin kaydedilme/yayına ulaşma sayısı = 0 | Sınıf ve sınır değer testleri (BR-13) | BO-06 |
| SC-09 | Seride sessiz kayıp olmaması | Test edilen seri slotlarının %100'ü ya yayınlanır ya da nedeni kayıtlı ve bildirimi yapılmış bir sonuçla (SKIPPED, EXPIRED, REJECTED, FAILED) biter | Sistem testi, seri çalıştırma kayıtları (FR-18, FR-19) | BO-03, BO-06 |

## 7. Kapsam

### 7.1. Kapsam dâhilindeki özellikler

| # | Özellik | Açıklama |
|---|---|---|
| F1 | Hesap yönetimi | Kayıt, giriş, çıkış, başarısız girişte geçici kilitleme, rol tabanlı yetkilendirme. |
| F2 | Marka profili | İşletme adı, sektör, hedef kitle, ton, kapanış çağrısı ve yasaklı kelimeler; tüm AI üretimlerinde bağlam olarak kullanılır. |
| F3 | Sosyal medya hesabı bağlama | YouTube, TikTok ve Instagram hesaplarının platform adaptörü üzerinden bağlanması ve kaldırılması; token'ların şifreli saklanması. |
| F4 | Video projesi ve senaryo | Konu, hedef platform, dil, ses, görsel stil ve süreyle proje; AI ile senaryo üretimi veya kendi senaryosunu girme; düzenleme. |
| F5 | Video üretimi (render) | Seslendirme, sahne görselleri, gömülü altyazı ve kapanış çağrısıyla 1080×1920 MP4 video; plan bazlı aylık kota. |
| F6 | Açıklama ve hashtag | Platforma özgü, markaya uygun açıklama ve hashtag önerisi, düzenleme ve kural denetimi. |
| F7 | Elle yayın planlama | Kurallara uygunluk denetimi ile zamanlanmış yayın; iptal ve yeniden zamanlama. |
| F8 | İçerik serisi | İçerik başlığı, hesap, haftalık takvim ve onay moduyla seri; konu kuyruğu ve AI konu önerisi; takvime göre otomatik video üretimi. |
| F9 | Onay akışı | Seri videolarının yayından önce önizlenip onaylanması veya reddedilmesi. |
| F10 | Otomatik yayınlama | Vadesi gelen yayınların otomatik yüklenmesi, geçici hatalarda yeniden deneme. |
| F11 | Durum takibi ve bildirim | Proje, seri ve yayın durumlarının listelenmesi; uygulama içi bildirimler. |
| F12 | Yönetim | Sistem yöneticisinin hesapları listelemesi, askıya alması/aktifleştirmesi, plan değiştirmesi. |

### 7.2. Kapsam dışı özellikler

| # | Kapsam dışı | Gerekçe |
|---|---|---|
| X1 | Zaman çizelgeli (timeline) manuel video düzenleme | Ürün odağı otomasyondur; profesyonel kurgu araçlarıyla rekabet hedeflenmez. |
| X2 | Ödeme / abonelik faturalandırma | Plan değişikliği sistem yöneticisi tarafından yapılır; ödeme entegrasyonu ders kapsamını aşar. |
| X3 | Yayın sonrası performans analitiği (izlenme, beğeni) | Platform analitik API'leri ayrı yetki ve onay süreçleri gerektirir. |
| X4 | Gerçek platform hesaplarına üretim ortamında yayın | Platformların içerik yayınlama API'leri uygulama onayı/denetimi gerektirebilir. Yayın, platform API sözleşmesini taklit eden **sandbox adaptör** üzerinden yapılır; gerçek adaptör isteğe bağlıdır. |
| X5 | Telifli müzik ekleme | Lisans yönetimi gerektirir. |
| X6 | Mobil (native) uygulama, canlı yayın | Web uygulaması yeterlidir; zaman kısıtı. |
| X7 | Türkçe ve İngilizce dışında dil desteği | İki dil yeterlidir. |
| X8 | İşletme hesabında birden fazla kullanıcı, ekip rolleri ve çok aşamalı onay zinciri | Her işletme hesabı tek kullanıcıyla kullanılır; onayı aynı kullanıcı verir. |
| X9 | Parola sıfırlama, iki aşamalı kimlik doğrulama | E-posta/SMS gönderim altyapısı gerektirir. |
| X10 | Anında (zamanlamasız) yayın | Tüm yayınlar zamanlanır (en erken 15 dk sonrası). |
| X11 | Bir hesapta birden fazla marka (ajans kullanımı) | Her hesap tek marka profiline sahiptir. |
| X12 | Logo, renk paleti, yazı tipi gibi görsel marka kiti | Görsel marka uyumu v1.x'te kapanış çağrısı ve görsel stil seçimiyle sınırlıdır. |
| X13 | URL, PDF veya uzun videodan otomatik kısa video çıkarma | İçerik ayrıştırma ve video analizi ayrı bir proje büyüklüğündedir. |

## 8. Hedeflerin gereksinimlerle ilişkisi

| İş hedefi | İlgili özellikler | İlgili SRS gereksinimleri |
|---|---|---|
| BO-01 | F4, F5, F6, F8 | FR-05, FR-06, FR-07, FR-08, FR-09, FR-18, NFR-02, NFR-07 |
| BO-02 | F3, F7, F11 | FR-04, FR-10, FR-11, FR-13, NFR-01 |
| BO-03 | F6, F7, F8, F10 | FR-09, FR-10, FR-12, FR-16, FR-17, FR-18, NFR-05, NFR-06, NFR-08 |
| BO-04 | F5, F12 | FR-08, FR-14 |
| BO-05 | F1, F3, F12 | FR-01, FR-02, FR-03, FR-04, FR-14, NFR-03, NFR-04, NFR-05 |
| BO-06 | F2, F5, F8, F9 | FR-06, FR-08, FR-15, FR-16, FR-17, FR-19 |

## 9. Varsayımlar, bağımlılıklar ve kısıtlar

### 9.1. Varsayımlar

- A1: Kullanıcıların güncel bir masaüstü web tarayıcısı (Chrome veya Firefox) ve internet erişimi vardır.
- A2: Harici yapay zekâ servisleri (metin, ses, görsel) bir adaptör arayüzü arkasında kullanılır; test ortamında deterministik **mock adaptörler** kullanılır.
- A3: Platform kuralları (süre, açıklama uzunluğu, hashtag sayısı) sistemde yapılandırılabilir **platform profilleri** olarak tutulur. Gerçek platform limitleri zamanla değişebilir; sistem kendi profil değerlerini uygular.
- A4: İlk sistem yöneticisi hesabı kurulum sırasında komut/seed verisi ile oluşturulur.
- A5: Bir işletme hesabı tek bir işletmeyi (markayı) temsil eder ve tek kişi tarafından kullanılır.

### 9.2. Bağımlılıklar

- D1: Video birleştirme için FFmpeg veya eşdeğeri bir video işleme aracı.
- D2: İsteğe bağlı gerçek entegrasyonlar için yapay zekâ servis ve sosyal medya platform API hesapları.

### 9.3. Kısıtlar

- K1: Ekip iki öğrenciden oluşur; final teslim tarihi 12.12.2026, sunum tarihi 17.12.2026'dır.
- K2: Depoda gerçek kişisel veri, parola, token veya API anahtarı bulunamaz; gizli bilgiler ortam değişkenleriyle verilir. Test verisindeki işletmeler kurgusaldır.
- K3: Uygulama test edilebilir olmalıdır: kalıcı veri, girdi doğrulama, hata ve istisna yönetimi zorunludur.
- K4: Teknoloji seçimi geliştirici ekibe bırakılmıştır; ancak harici servisler değiştirilebilir adaptörler arkasında olmalı ve zamana bağlı mantık enjekte edilebilir saat kullanmalıdır (test edilebilirlik).

## 10. Üst düzey riskler

| ID | Risk | Etki | Önlem |
|---|---|---|---|
| R-01 | Harici AI servislerinin maliyeti veya erişilemezliği | Geliştirme ve test durur | Mock adaptörler; gerçek servis isteğe bağlı. |
| R-02 | Platform API onay süreçleri | Gerçek yayın yapılamaz | Sandbox platform adaptörü (X4). |
| R-03 | Render süresinin uzun olması | Kullanıcı deneyimi ve test süresi | Arka plan iş kuyruğu, kısa video sınırları, performans hedefi (NFR-02). |
| R-04 | Kısa proje süresi; seri özelliğiyle artan kapsam | Kapsamın tamamlanamaması | MoSCoW önceliklendirmesi; seri, mevcut render/yayın altyapısını yeniden kullanır. |
| R-05 | Token sızıntısı | Kullanıcı hesaplarının ele geçirilmesi | Token şifreleme, log maskeleme (NFR-03). |
| R-06 | AI'ın markaya uygun olmayan içerik üretmesi | İşletmenin itibarı zarar görür | Marka profili bağlamı, yasaklı kelime kuralı (BR-13), varsayılan onay modu (FR-19). |
| R-07 | Zamana bağlı seri mantığının test edilmesinin zor olması | Hatalar geç fark edilir | Enjekte edilebilir saat (SRS C-06), karar tabloları (SRS 5.5). |

## 11. Sürüm planı

| Sürüm | İçerik |
|---|---|
| v1.0 | Bölüm 7.1'deki tüm "Must" önceliğine sahip gereksinimleri karşılayan ilk çalışan sürüm. |
| v1.1 | v1.0 testleri ve bağımsız UAT sonrasında onaylanan en az bir değişiklik talebi / hata düzeltmesi ve regresyon testi. |

Not: Uygulama sürümleri (v1.0, v1.1) doküman sürümlerinden bağımsızdır.

## 12. Onay

| Rol | Ad Soyad | Tarih | İmza |
|---|---|---|---|
| Product Owner | [Öğrenci 1] | | |
| Product Owner | [Öğrenci 2] | | |
