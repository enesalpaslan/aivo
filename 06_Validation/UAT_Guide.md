# AIVO v1.0 — Kullanıcı Kabul Testi (UAT) Kılavuzu

| Alan | Değer |
|---|---|
| Hedef kitle | Bağımsız kabul ekibi (geliştirici ekipte olmayan) |
| Ürün sürümü | AIVO v1.0 (SRS v1.1) |
| Kaynak | `01_Requirements/src/User_Stories.md` §5 (UAT senaryoları), kabul kriterleri (AC-xx.y) |
| Kabul ölçütü (Project Vision SC-07) | Yürütülen UAT senaryolarının **en az %80'i "Geçti"** ve **açık kritik hata yok**. En az **5 senaryo** yürütülür. |

Bu kılavuz, uygulamayı kendi bilgisayarınızda kurup çalıştırmanızı, test modunu kullanmanızı ve UAT-01…UAT-07 senaryolarını adım adım yürütüp sonucu kaydetmenizi sağlar. Hiçbir adım gerçek bir sosyal medya hesabı, gerçek parola veya ücretli servis gerektirmez: v1.0'da yapay zekâ, ses, görsel ve sosyal medya servisleri **mock/sandbox**tır.

## 1. Kurulum

Gerekenler: Node.js ≥ 20, FFmpeg, [uv](https://docs.astral.sh/uv/) (Python 3.12'yi kendisi indirir), git. Başlatma: macOS/Linux'ta `tools/dev.sh`, Windows'ta PowerShell ile `tools\dev.ps1` (sanal makine gerekmez; bkz. `Kurulum_ve_Test_Rehberi.md` §2).

```bash
git clone https://github.com/enesalpaslan/aivo.git && cd aivo
git checkout v1.0.0            # sürüm etiketi (yoksa main)
(cd 03_Application/backend && uv sync) && (cd 03_Application/frontend && npm ci)
cp .env.example .env
```

`.env` dosyasında iki anahtarı yeni değerlerle değiştirin (örnek değerlerle uygulama açılmaz):

```bash
python3 -c "import secrets; print('SECRET_KEY=' + secrets.token_urlsafe(48))"
python3 -c "import secrets,base64; print('ENCRYPTION_KEY=' + base64.b64encode(secrets.token_bytes(32)).decode())"
```

Çıktıdaki iki satırı `.env`'deki `SECRET_KEY=` ve `ENCRYPTION_KEY=` satırlarının yerine yazın. Ayrıntı: depo kökündeki `README.md`.

Demo hesapları kurun (yönetici ve örnek işletme; parolaları `.env`'deki `DEMO_*` değerleridir):

```bash
cd 03_Application/backend && uv run alembic upgrade head && uv run python ../../tools/seed_demo.py && cd ../..
```

## 2. Uygulamayı test modunda başlatma

Seri senaryoları (UAT-05…07) zamana bağlıdır; beklememek için uygulamayı **test modunda** başlatın (SRS C-07):

```bash
TEST_MODE=true tools/dev.sh
```

Tarayıcıda **http://localhost:5173** adresini açın. Kapatmak için terminalde Ctrl+C.

### 2.1. Test modu araçları

| Araç | Nerede | Ne yapar |
|---|---|---|
| **Uygulama saati** | Yönetici hesabıyla giriş → "Yönetim" sayfası → "Test modu — uygulama saati" kutusu | Uygulamanın saatini **ileri** alır (+15 dk, +1 saat, +1 gün veya dakika girerek); zamanı gelen işler (yayın, seri üretimi, onay süresi dolumu) hemen çalışır. |
| **Sonraki slotu şimdi üret** | İşletme hesabı → Seriler → seri sayfası (yalnızca seri Aktifken) | Serinin bir sonraki paylaşımının videosunu üretim zamanını beklemeden hemen üretir. |

Önemli notlar:
- Yönetici ve işletme hesaplarını **aynı anda** açık tutmak için ikisini farklı tarayıcılarda (ör. Chrome ve Firefox) veya biri normal, biri gizli pencerede kullanın.
- Oturumlar **60 dakika** geçerlidir ve uygulama saatine göre işler: saati 60 dakikadan fazla ileri aldığınızda iki hesap da yeniden giriş ister. Bu beklenen davranıştır.
- Uygulama saati yalnızca ileri gider; uygulama yeniden başlatılınca gerçek saate döner (kayıtlı veriler korunur).
- Test modu yalnızca bu bayrakla açılır; normal başlatmada bu araçlar görünmez.

## 3. Test verisi

Senaryolarda kabul kriterlerindeki kurgusal **Moda Kahve** işletmesi kullanılır:

| Alan | Değer |
|---|---|
| E-posta / parola (yeni kayıt) | `elif@modakahve.example` / `Kahve2026` |
| İşletme adı | Moda Kahve |
| Sektör | Yiyecek-İçecek |
| Hedef kitle | Kadıköy'de yaşayan ve çalışan 20–40 yaş kahve severler |
| Ton | Samimi |
| Kapanış çağrısı | Siparişler için profildeki linke tıklayın |
| Yasaklı kelime | ucuz |

Yönetici hesabı (planı Pro yapmak ve test saati için): `.env`'deki `DEMO_ADMIN_EMAIL` / `DEMO_ADMIN_PASSWORD`.

## 4. Senaryolar

Her senaryoyu sırayla yürütün; her adımda "Beklenen" ile ekranda gördüğünüzü karşılaştırın. Bir adım beklenenden farklıysa senaryo **Kaldı** olur; farkı 6. bölümdeki forma yazın ve sonraki senaryoya geçin. Senaryolar aynı hesapla, verilen sırayla yürütülecek şekilde yazılmıştır (UAT-01'de açılan hesap sonrakilerde kullanılır).

### UAT-01 — İşletme kaydı, marka profili ve sosyal hesap bağlama
Kabul kriterleri: AC-01.1, AC-12.2, AC-12.1, AC-03.1

| # | Adım | Beklenen |
|---|---|---|
| 1 | "Kayıt olun" → `elif@modakahve.example` / `Kahve2026` ile kayıt olun. | Hesap açılır ve **marka profili** ekranına yönlendirilirsiniz. (AC-01.1) |
| 2 | Profili kaydetmeden üst menüden **Projeler → Yeni proje**'ye gitmeyi deneyin. | Proje oluşturulamaz; marka profili ekranına yönlendirilirsiniz. (AC-12.2) |
| 3 | 3. bölümdeki Moda Kahve profilini girin; "ucuz" kelimesini yasaklı kelime olarak ekleyin; Kaydet. | "Marka profili kaydedildi." (AC-12.1) |
| 4 | **Sosyal hesaplar → Instagram Reels bağla** → açılan sandbox izin sayfasında **İzin ver**. | Hesap listede **Aktif** görünür; ekranda erişim belirteci (token) görünmez. (AC-03.1) |
| 5 | Aynı şekilde **YouTube Shorts** hesabını bağlayın (UAT-04 için). | YouTube Shorts hesabı **Aktif**. |

### UAT-02 — Tek seferlik kampanya videosu
Kabul kriterleri: AC-04.1, AC-05.1, AC-06.1, AC-12.4

| # | Adım | Beklenen |
|---|---|---|
| 1 | **Projeler → Yeni proje**: konu "Yeni kış menümüzdeki tarçınlı latte", platform **Instagram Reels**, dil Türkçe, ses Türkçe — kadın, görsel stil Minimal, süre 45 sn → oluştur → **Senaryo üret**. | Başlık ve 3–8 sahneli senaryo görünür; her sahnede anlatım ve görsel tanımı var; durum **Senaryo hazır**. (AC-04.1) — *Not: v1.0'da yapay zekâ mock'tur; metin içerik olarak anlamlı olmayabilir, biçim ve akış değerlendirilir.* |
| 2 | 2. sahnenin anlatımını değiştirip **Senaryoyu kaydet**; sayfayı yenileyin. | Yeni metin kalıcıdır. (AC-05.1) |
| 3 | **Videoyu oluştur**. Birkaç saniye bekleyin. | Durum **Video hazır**; dikey (1080×1920) video oynatılabilir, altyazılar ve süre görünür; "Bildirimler"de "Videonuz hazır." (AC-06.1) |
| 4 | Videoyu sonuna kadar izleyin. | Son sahne boyunca "Siparişler için profildeki linke tıklayın" yazısı görünür. (AC-12.4) |

### UAT-03 — Kendi senaryosuyla video ve yasaklı kelime denetimi
Kabul kriterleri: AC-04.6, AC-12.5

| # | Adım | Beklenen |
|---|---|---|
| 1 | Yeni proje oluşturun (herhangi bir konu, Instagram Reels) → **Kendi senaryomu gir**. Başlık girin; metne **boş satırla ayrılmış 2 paragraf** yazıp kaydedin. | Kayıt reddedilir (paragraf/sahne sayısı hatası). (AC-04.6) |
| 2 | Metni **boş satırlarla ayrılmış 4 paragraf** (toplam yaklaşık 400 karakter) yapıp kaydedin. | Senaryo **4 sahne** olarak kaydedilir; durum **Senaryo hazır**. (AC-04.6) |
| 3 | Bir sahnenin anlatımına "Kahvelerimiz artık daha ucuza" cümlesini ekleyip kaydedin. | Kayıt reddedilir; "ucuza" kelimesi yasaklı kelime olarak işaretlenir. (AC-12.5) |

### UAT-04 — Elle yayın planlama ve kural ihlalleri
Kabul kriterleri: AC-08.1, AC-08.4, AC-08.5, AC-09.1

| # | Adım | Beklenen |
|---|---|---|
| 1 | Yeni proje: platform **YouTube Shorts**, süre 45 sn → senaryo üret → **Videoyu oluştur** → "Video hazır". | Video hazır. |
| 2 | Proje sayfasında **Yayın planla**: YouTube hesabı, zaman **şimdiden 14 dakika sonrası**. | Reddedilir: yayın zamanı izin verilen aralıkta değil. (AC-08.4) |
| 3 | Zamanı **şimdiden 15 dakika sonrası** yapıp tekrar deneyin; ardından bu yayını **Yayınlar** sayfasından iptal edin. | 15 dk kabul edilir. (AC-08.4) |
| 4 | Yayını **yarın 20:00**'ye geçerli bir açıklamayla planlayın. | Yayın **Planlandı** olarak listede. (AC-08.1) |
| 5 | Aynı hesaba ve aynı projeye **yarın 20:59** için ikinci yayın planlamayı deneyin. | Reddedilir: aynı hesapta 60 dakikadan yakın yayın. (AC-08.5) |
| 6 | Zamanı **yarın 21:00** yapın. | Kabul edilir. (AC-08.5) |
| 7 | **Yayınlar** sayfasında 21:00 yayınını **İptal et**. | Durum **İptal edildi**; zamanı gelince yayınlanmaz. (AC-09.1) |

### UAT-05 — İçerik serisi kurma
Kabul kriterleri: AC-13.1, AC-13.2, AC-14.1, AC-14.4

| # | Adım | Beklenen |
|---|---|---|
| 1 | **Seriler → Yeni seri**: ad "Kahve demleme ipuçları", içerik başlığı "Kahve demleme ipuçları", Instagram hesabı, **Salı ve Cuma 18:00**, Türkçe, Türkçe — kadın, Minimal, 45 sn, onay modu **Onayımı bekle** → oluştur. | Seri **Duraklatıldı** olarak oluşturulur. (AC-13.1) |
| 2 | Kuyruk boşken **Aktifleştir**. | Reddedilir: "Serinin konu kuyruğu boş."; seri Duraklatıldı kalır. (AC-13.2) |
| 3 | Kuyruğa 2 konu ekleyin (ör. "Soğuk demleme nasıl yapılır", "Türk kahvesi köpüğü"); sonra "V60 ile filtre kahve nasıl demlenir" konusunu ekleyin. | Üçüncü konu kuyruğun **3. sırasında**. (AC-14.1) |
| 4 | **Konu öner** → önerilerden 2'sini **Kuyruğa ekle** ile seçin. | Öneriler listelenir (v1.0 mock en fazla 5 öneri üretir); hiçbiri kuyruktakiyle aynı değil; yalnızca seçilen 2 öneri kuyruğun sonuna eklenir. (AC-14.4) |
| 5 | **Aktifleştir**. | Seri **Aktif**. (AC-13.1) |

### UAT-06 — Seri videosunun üretilmesi, onaylanması ve yayınlanması
Kabul kriterleri: AC-15.1, AC-16.1, AC-10.1 · Test modu gerekir.

| # | Adım | Beklenen |
|---|---|---|
| 1 | Seri sayfasında **Sonraki slotu şimdi üret**. Birkaç saniye bekleyin. | "Çalıştırma geçmişi"nde yeni satır: kuyruğun ilk konusu, durum **Tamamlandı**, proje ve yayın bağlantısı; yayın **Onay bekliyor**; "Bildirimler"de "Onayınızı bekleyen yeni bir seri videosu var."; kuyrukta bir konu eksildi. (AC-15.1) |
| 2 | **Onay bekleyenler** → videoyu **İncele** → izleyin → **Onayla**. | Yayın **Planlandı**. (AC-16.1) |
| 3 | Yönetici hesabıyla test saatini yayının planlanan zamanının 1 dakika sonrasına ilerletin (gerekirse yeniden giriş yapın). | — |
| 4 | İşletme hesabıyla **Yayınlar** sayfasına bakın. | Yayın **Yayınlandı**; ayrıntıda platform bağlantısı görünür; "Bildirimler"de "Videonuz yayınlandı." (AC-10.1) |

### UAT-07 — Seri videosunun reddedilmesi
Kabul kriteri: AC-16.4 · Test modu gerekir.

| # | Adım | Beklenen |
|---|---|---|
| 1 | Seri sayfasında **Sonraki slotu şimdi üret** → yeni video **Onay bekliyor**. | Yeni onay bekleyen yayın. |
| 2 | **Onay bekleyenler** → **İncele** → **Reddet** → açılan pencerede tekrar **Reddet**. | Yayın **Reddedildi**; paylaşılmaz; konusu kuyruktan çıkarılır (seri sayfasında görünmez). (AC-16.4) |

## 5. Sonuç tablosu

| Senaryo | Yürüten | Tarih | Sonuç (Geçti / Kaldı / Engellendi) | Kalan adım(lar) ve not |
|---|---|---|---|---|
| UAT-01 | | | | |
| UAT-02 | | | | |
| UAT-03 | | | | |
| UAT-04 | | | | |
| UAT-05 | | | | |
| UAT-06 | | | | |
| UAT-07 | | | | |

**Geçme oranı** = Geçti ÷ yürütülen senaryo. **Kabul (SC-07):** oran ≥ %80 ve açık kritik hata yok.

## 6. Hata bildirimi

Bir adım beklenenden farklıysa aşağıdaki bilgilerle bildirin (ekip bunları `07_Defect_Management/Defect_Log.md`'ye işler):

| Alan | Örnek |
|---|---|
| Senaryo ve adım | UAT-04, adım 5 |
| Beklenen | Reddedilir (60 dk kuralı) |
| Gözlenen | Yayın planlandı |
| Ekran görüntüsü / tarayıcı | Ekte · Chrome 131 |
| Önem önerisi | Kritik (veri kaybı, güvenlik) · Yüksek (temel işlev çalışmıyor) · Orta · Düşük (metin/görünüm) |

Sorular ve hata bildirimleri için: GitHub depo sayfasında "Issues" bölümü veya ekiple anlaşılan kanal.
