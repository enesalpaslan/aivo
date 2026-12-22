# Platform kurulumu: YouTube, Instagram, TikTok

Bu belge, AIVO'nun gerçek hesaplara video paylaşabilmesi için **kullanıcının bir kez** yapacağı kurulumu anlatır. Ayrıntılı kararlar: `03_Application/DECISIONS.md` K-106. Adımlar Faz 25'te (T25.1 [KULLANICI]) son hâlini alır. O zamana kadar ekran adları değişebilir.

> Hiçbir anahtar, gizli değer veya belirteç repoya yazılmaz. Hepsi yalnızca kök dizindeki `.env` dosyasına girer (`.env.example`'da sahte değerler vardır).

## 0. Ortak hazırlık: herkese açık HTTPS adresi (Instagram ve TikTok için)

Instagram ve TikTok, giriş sonrası dönüş adresi olarak yalnızca `https://` kabul eder. Instagram ayrıca videoyu internetten indirebilmek ister. AIVO bilgisayarda çalıştığı için ücretsiz bir tünel kullanılır:

1. https://ngrok.com adresinde ücretsiz hesap aç.
2. Panelde **Domains** bölümünden ücretsiz **sabit alan adını** al (ör. `ornek-ad.ngrok-free.app`). Adres her açılışta aynı kalır; bu önemli, çünkü dönüş adresleri platformlara bir kez kaydedilir.
3. ngrok'u kur (`brew install ngrok`) ve panelde gösterilen komutla hesabını bağla.
4. `.env` dosyasına `PUBLIC_BASE_URL=https://ornek-ad.ngrok-free.app` yaz. AIVO, ngrok açıkken (`ngrok http --url=ornek-ad.ngrok-free.app 5173`) bu adresten erişilebilir olur.

YouTube için tünel gerekmez: Google, `http://localhost` dönüş adresini kabul eder.

## 1. YouTube (Google Cloud)

1. https://console.cloud.google.com adresinde yeni bir proje aç (ör. "AIVO").
2. **APIs & Services → Library**'den **YouTube Data API v3**'ü etkinleştir.
3. **OAuth consent screen**: kullanıcı türü **External**, uygulama adı "AIVO", destek e-postası. Kapsamlar: `youtube.upload` ve `youtube.readonly`. **Test users** bölümüne videoların yükleneceği Google hesabını ekle.
4. **Credentials → Create credentials → OAuth client ID** ekranında tür olarak **Web application** seç. Yetkili dönüş adresi: `http://localhost:5173/api/social/callback/YOUTUBE_SHORTS`.
5. `.env` dosyasına şunları yaz: `YOUTUBE_CLIENT_ID=…`, `YOUTUBE_CLIENT_SECRET=…`.
6. **Credentials → Create credentials → API key** ile bir anahtar oluştur; **Restrict key** ekranında yalnızca **YouTube Data API v3**'ü seç. `.env`'e `YOUTUBE_API_KEY=…` olarak yaz (Fikirler ekranındaki trend taraması bunu kullanır; K-114). Tarama başına ≈ 101 kota birimi harcar, günlük ücretsiz kota 10.000 birimdir.

Bilinmesi gerekenler:
- Uygulama "Testing" durumundayken Google, bağlantıyı **7 günde bir** düşürür. AIVO bunu "Yeniden bağlan" uyarısıyla gösterir; tek tıkla yenilenir.
- Günlük sınır: proje başına 100 yükleme.
- Google, denetlenmemiş projelerin videolarını uzun süre "gizli" tuttu. Bu kuralın Kasım 2026'da kalktığı bildiriliyor. AIVO, YouTube'un videoya gerçekte verdiği görünürlüğü okuyup gösterir.

## 2. Instagram (Meta for Developers, birleşik giriş — K-122)

Meta, yeni uygulamalarda eski "Instagram girişi" kurulumunu kapattı ("API setup with Instagram login is not available for newer apps"). AIVO **birleşik girişi** (Unified login / Facebook Login for Business) kullanır. Facebook sayfası gerekmez; Meta girişte bir işletme portföyü kendisi oluşturabilir.

Ön koşul: Instagram hesabı **İşletme** ya da **İçerik üreticisi** hesabı olmalı (Instagram'da Ayarlar → Hesap türü ve araçları; ücretsiz).

1. https://developers.facebook.com → **Create app**; kullanım alanı **Manage messaging & content on Instagram**. (Uygulamayı açan Facebook hesabının paylaşım yapılacak Instagram hesabıyla bağlı olması gerekmez.)
2. **Use cases → Customize → API setup with Unified login** → **Create new configuration**. Hazır şablon (General, sistem kullanıcısı belirteci, süresiz) olduğu gibi kalır; `instagram_basic` ve `instagram_content_publish` şablonda vardır.
3. Aynı sayfadaki **Redirect URL** alanına: `https://<PUBLIC_BASE_URL alanı>/api/social/callback/INSTAGRAM_REELS`.
4. **App roles → Roles → Instagram Testers** bölümüne paylaşım yapılacak Instagram kullanıcı adını ekle (Test users değil). Hesap sahibi daveti instagram.com → Ayarlar → Uygulamalar ve web siteleri → Tester davetleri'nden kabul eder.
5. `.env`: `INSTAGRAM_APP_ID` ve `INSTAGRAM_APP_SECRET` **App settings → Basic**'ten (Meta uygulama kimliği); `INSTAGRAM_CONFIG_ID` yapılandırma kimliği (gizli değil).

Bağlarken: Meta penceresinde **Instagram ile giriş** seçilir (AIVO adrese `prompt=login` ekler). Facebook hesabıyla girilirse ve o hesabın uygulamada rolü yoksa "Uygulama aktif değil" hatası çıkar. Ardından portföy ve Instagram hesabı seçilir; reklam hesabı isteğe bağlıdır. Bağlantının süresi dolmaz; hesap sahibi erişimi Meta'dan kaldırırsa yeniden bağlanır.

## 3. TikTok (TikTok for Developers) — gerçek modda kapsam dışı (K-121)

1. https://developers.tiktok.com adresinde **Manage apps → Connect an app** de.
2. Ürün olarak **Login Kit** ve **Content Posting API**'yi ekle; Content Posting'de **Direct Post**'u aç.
3. Kapsamlar: `user.info.basic` ve `video.publish`.
4. Login Kit → Redirect URI (Web) alanına şunu yaz: `https://<PUBLIC_BASE_URL alanı>/api/social/callback/TIKTOK`.
5. **Sandbox** ortamında **Target users** bölümüne paylaşım yapılacak TikTok hesabını ekle.
6. `.env` dosyasına şunları yaz: `TIKTOK_CLIENT_KEY=…`, `TIKTOK_CLIENT_SECRET=…`.

Bilinmesi gerekenler: TikTok denetiminden geçmemiş uygulamalar yalnızca **gizli** (yalnızca ben) paylaşım yapabilir ve paylaşım yapılan TikTok hesabının da gizli olması gerekir. AIVO, hesap kartında "Yalnızca gizli paylaşabilir" diye bunu açıkça gösterir. Herkese açık paylaşım için TikTok denetimi gerekir; bu, dersin kapsamı dışında kalır.

## 4. Kontrol

`.env` doldurulduktan sonra `ADAPTER_MODE=real tools/dev.sh` ile başlat. **Bağlı hesaplar** ekranından her platformu bağla. Ardından bir videoyu "Şimdi paylaş" ile paylaş ve platformda açılan bağlantıyı kontrol et.
