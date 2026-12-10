# AIVO — Manuel Test Kapıları

Her 🧪 MT kapısında Claude durur ve kullanıcıdan bu adımları tarayıcıda denemesini ister (`CLAUDE.md` §5). Adımlar o fazın sonunda Claude tarafından gerekirse netleştirilir (ör. demo hesap bilgisi, tam adres).

**Genel hazırlık** (her MT için): Claude `tools/dev.sh` ile uygulamayı başlatır ve gerekiyorsa `tools/seed_demo.py` ile demo verisini kurar. Uygulama adresi: http://localhost:5173. Demo hesap bilgileri README'de yazılıdır.

**Sonuç kaydı:** Her MT'nin altındaki tabloya Claude yazar. Kaldı ise her sorun `07_Defect_Management/Defect_Log.md`'ye kaydedilir ve `GELISTIRME.md`'ye düzeltme görevi olarak eklenir ve test tekrarlanır (yeni satır).

---

## MT-01 — Uygulama iskeleti açılıyor mu?
1. Terminalde `tools/dev.sh` çalıştır (veya Claude çalıştırır).
2. http://localhost:5173 adresini aç → AIVO başlıklı boş bir ana sayfa görünür.
3. http://localhost:8000/api/health adresini aç → `{"status":"ok"}`.
4. GitHub'da repo sayfasında **Actions** sekmesi → son çalıştırma yeşil ✓.

| Tarih | Test eden | Sonuç | Not |
|---|---|---|---|
| 10.12.2026 | Malik Enes Alpaslan | Geçti | Ana sayfa, /api/health ve CI rozeti/Actions yeşil. |

## MT-02 — Kayıt, giriş, çıkış ve hesap kilitleme
1. Kayıt ekranında zayıf parola dene (ör. `abc`) → parola alanının yanında Türkçe hata.
2. Geçerli e-posta + parola (ör. `Kahve2026`) ile kayıt ol → giriş yapılmış olarak ana sayfaya yönlenir (marka profili ekranı Faz 3'te gelecek).
3. Çıkış yap, aynı e-postayı **büyük harflerle** yazıp tekrar kayıt olmayı dene → "Bu e-posta zaten kayıtlı".
4. Yanlış parolayla 5 kez giriş dene → 5. denemede "Hesap 15 dakika kilitlendi" mesajı; 6. denemede doğru parola da reddedilir.
5. Demo yönetici hesabıyla giriş yap → yönetim ekranına yönlenir, içerik menüleri görünmez.

| Tarih | Test eden | Sonuç | Not |
|---|---|---|---|

## MT-03 — Marka profili
1. Yeni hesapla giriş → marka profili ekranına yönlendirilirsin.
2. İşletme adını 1 karakter bırak, hedef kitleyi boş bırak, kaydet → iki alanda da hata.
3. "Elif'in Kahvecisi", Yiyecek-İçecek, Samimi (FRIENDLY), hedef kitle, CTA "Siparişler için profildeki linke tıklayın", yasaklı kelime "ucuz" → kaydet → başarılı.
4. Sayfayı yenile → bilgiler korunmuş.
5. Yasaklı kelimeye boşluklu bir ifade ("çok ucuz") eklemeyi dene → hata.

| Tarih | Test eden | Sonuç | Not |
|---|---|---|---|

## MT-04 — Proje, AI senaryo, elle senaryo ve düzenleme
1. Yeni proje: konu "Filtre kahve nasıl demlenir?", platform Instagram + TikTok, dil TR, ses TR_FEMALE, stil MINIMAL, süre 45 → proje "Taslak" durumunda.
2. Dil EN seçiliyken ses listesinde yalnızca EN sesler olmalı.
3. "AI ile senaryo üret" → başlık + 3–8 sahne görünür; durum "Senaryo hazır".
4. Bir sahnenin metnine "ucuz" yazıp kaydet → yasaklı kelime hatası, senaryo değişmez.
5. Sahne ekle / sil / sırasını değiştir → kaydet → sayfayı yenile, değişiklikler kalıcı.
6. İkinci bir projede "Kendi senaryomu gir": boş satırlarla ayrılmış 4 paragraf yapıştır → 4 sahne oluşur.
7. Proje listesinde durum filtresi çalışıyor.

| Tarih | Test eden | Sonuç | Not |
|---|---|---|---|

## MT-05 — Video üretimi ve oynatma
1. MT-04'teki projede "Videoyu oluştur" → durum "Oluşturuluyor", birkaç saniye/dakika sonra "Hazır".
2. Video oynatıcıda videoyu izle: dikey, sahneler sırayla renkli ekranlar, altta altyazı, son sahnede CTA metni. (Ses mock olduğu için sessizdir — bu beklenen durum.)
3. Kota göstergesi 1 artmış olmalı (ör. 1/10).
4. Videoyu indir ve bilgisayarda aç → oynuyor.
5. Senaryoyu düzenleyip kaydet → durum tekrar "Senaryo hazır", eski video artık gösterilmez.
6. (Claude kotayı demo veriyle 10/10'a getirir) Yeni render dene → "Bu ayki video kotanız doldu".

| Tarih | Test eden | Sonuç | Not |
|---|---|---|---|

## MT-06 — Açıklama ve hashtag
1. Videosu hazır projede "Öneri üret" → her platform sekmesinde açıklama + hashtag'ler.
2. YouTube Shorts hedefli bir projede metni 100 karakterin üstüne çıkar → sayaç kırmızı, kaydetme hatası.
3. Aynı hashtag'i iki kez (`#Kahve #kahve`) yaz → hata.
4. Açıklamaya "ucuz" yaz → yasaklı kelime hatası.
5. Geçerli metni kaydet, sayfayı yenile → kalıcı.

| Tarih | Test eden | Sonuç | Not |
|---|---|---|---|

## MT-07 — Sosyal hesap bağlama (sandbox)
1. Sosyal hesaplar → Instagram "Bağla" → sahte platform onay sayfası açılır → "İzin ver".
2. AIVO'ya dönülür; hesap listede ACTIVE olarak görünür.
3. Aynı hesabı tekrar bağlamayı dene → "Bu hesap zaten bağlı".
4. TikTok hesabı da bağla.
5. Onay sayfasında "Reddet" seçeneğini dene → hesap eklenmez, anlaşılır mesaj.
6. Bir hesabı kaldır (onay penceresiyle) → listeden kalkar.

| Tarih | Test eden | Sonuç | Not |
|---|---|---|---|

## MT-08 — Yayın planlama kuralları
1. Videosu hazır projeden "Yayın planla": Instagram hesabı, 1 saat sonrası → planlandı, "Yaklaşan yayınlar"da görünür.
2. 10 dakika sonrasına planla → "Yayın zamanı en erken 15 dakika sonra olabilir".
3. Aynı hesaba ilk yayından 30 dk sonrasına planla → çakışma hatası; tam 60 dk sonrası → kabul.
4. Projenin hedeflemediği bir platformun hesabı listede çıkmamalı (veya seçilince hata).
5. Yayını yeniden zamanla → yeni saat görünür. Sonra iptal et → durum "İptal edildi".
6. Aktif yayını olan projenin senaryosunu düzenlemeyi dene → "Bu projenin aktif yayını var".

| Tarih | Test eden | Sonuç | Not |
|---|---|---|---|

## MT-09 — Otomatik yayınlama ve yeniden deneme (test modu)
Hazırlık: Claude uygulamayı `TEST_MODE=true` ile başlatır.
1. Bir yayın planla (ör. 20 dk sonrası).
2. Yönetici hesabıyla "Saati ileri al" → 25 dk.
3. İşletme hesabında yayın ≤ 1 dk içinde "Yayınlandı"; detayda sahte platform bağlantısı ve 1 deneme kaydı; bildirim geldi.
4. Claude sandbox'ı "sonraki 2 yükleme 503 dönsün" olarak ayarlar → yeni yayın planla, saati ilerlet → "Yeniden denenecek" durumu, saat +1 dk, +5 dk ilerletildikçe denemeler artar, 3. denemede yayınlanır.
5. Kalıcı hata (403) senaryosu → yayın "Başarısız", bildirim geldi.

| Tarih | Test eden | Sonuç | Not |
|---|---|---|---|

## MT-10 — Seri, konu kuyruğu, AI önerisi
1. Seri oluştur: ad "Demleme ipuçları", içerik başlığı "Kahve demleme ipuçları", Instagram hesabı, Salı + Cuma 18:00, onay modu varsayılan (Onaylı) → seri "Duraklatıldı" olarak oluşur.
2. Kuyruk boşken "Aktifleştir" → "Konu kuyruğu boş".
3. 3 konu ekle; aynı konuyu farklı harf büyüklüğüyle tekrar ekle → "Bu konu zaten kuyrukta".
4. "Konu öner" → 5 öneri; 2'sini seç → kuyruğa eklenir, diğerleri eklenmez.
5. Konuların sırasını değiştir, birini sil.
6. Aktifleştir → "Aktif". (Free planda) ikinci bir seriyi aktifleştirmeyi dene → "Seri limitine ulaştınız".
7. Aktif seriyi düzenlemeyi dene → "Önce seriyi duraklatın".

| Tarih | Test eden | Sonuç | Not |
|---|---|---|---|

## MT-11 — Serinin kendi kendine video üretmesi (test modu)
1. MT-10'daki aktif seride "Sonraki slotu şimdi üret".
2. Çalıştırma geçmişinde yeni kayıt: konu = kuyruğun ilk konusu; birkaç saniye/dakika sonra "Tamamlandı", bağlantılı proje ve yayın.
3. Oluşan projeyi aç: senaryo marka tonunda, video hazır, CTA var.
4. Yayın "Onay bekliyor" durumunda; "Onay gerekli" bildirimi geldi; konu kuyrukta artık yok (işlemde).
5. Kuyruğu boşalt ve tekrar "Sonraki slotu şimdi üret" → çalıştırma "Atlandı (kuyruk boş)", seri "Duraklatıldı (sistem)", bildirim geldi.
6. Kuyruğa konu ekle → seri kendiliğinden aktifleşmez; elle aktifleştirilmesi gerekir.

| Tarih | Test eden | Sonuç | Not |
|---|---|---|---|

## MT-12 — Onaylama, reddetme, süre dolumu
1. "Onay bekleyenler" ekranında MT-11'deki videoyu aç: video, senaryo, yayın metni, kalan süre görünür.
2. Onayla → durum "Planlandı", yaklaşan yayınlarda görünür.
3. Yeni bir seri videosu üret → Reddet → konu kuyruktan kaldırılır.
4. Yeni bir seri videosu üret → saati slot − 59 dk'ya ilerlet → onay butonu "Onay süresi doldu" hatası verir; ≤ 1 dk içinde durum "Süresi doldu", bildirim geldi, konu kuyruğun başına döndü.

| Tarih | Test eden | Sonuç | Not |
|---|---|---|---|

## MT-13 — Bildirimler ve pano
1. Üst çubukta okunmamış bildirim sayısı görünür.
2. Bildirimler ekranında bir bildirime tıkla → ilgili proje/yayın açılır, sayı azalır.
3. Pano: projeler, seriler, onay bekleyenler, yaklaşan yayınlar ve kota kutuları doğru sayılarla dolu.

| Tarih | Test eden | Sonuç | Not |
|---|---|---|---|

## MT-14 — Yönetici işlemleri
1. Yönetici girişi → hesap listesi: e-posta, işletme adı, plan, durum, kota kullanımı, aktif seri sayısı.
2. Demo işletmeyi askıya al → (başka bir tarayıcı/gizli pencerede açık olan) işletme oturumu bir sonraki işlemde "Hesabınız askıya alındı"; planlı yayınları iptal, serileri duraklatılmış.
3. Yönetici kendi hesabını askıya almayı dener → hata.
4. Hesabı tekrar aktifleştir → giriş yapılabilir; iptal edilen yayınlar geri gelmez.
5. Pro planlı ve 2 aktif serisi olan hesabı Free'ye düşür → tüm serileri duraklatılır, bildirim alır.

| Tarih | Test eden | Sonuç | Not |
|---|---|---|---|

## MT-15 — Uçtan uca: "Elif'in Kahvecisi"nin bir haftası
1. Sıfırdan kayıt, marka profili (yasaklı "ucuz", CTA).
2. Instagram ve TikTok hesaplarını bağla.
3. Seri: Salı + Cuma 18:00 "Kahve demleme ipuçları" (onaylı); seri: Pazar 12:00 "Menüden bir ürün" (otomatik yayın). 3'er konu ekle, aktifleştir (Free'de limit → Claude hesabı Pro yapar).
4. Test modunda saati bir hafta boyunca adım adım ilerlet: onaylı videoları onayla, birini reddet.
5. Hafta sonunda: yayınlananlar "Yayınlandı", reddedilen konu kaldırılmış, çalıştırma geçmişinde sessiz kayıp yok (her slot yayınlandı ya da nedeniyle atlandı — SC-09).
6. Uygulamayı kapatıp yeniden başlat (Claude) → veriler yerinde.

| Tarih | Test eden | Sonuç | Not |
|---|---|---|---|

## MT-16 — v1.0 son kontrol: temiz kurulum
1. Repoyu **yeni bir klasöre** `git clone` et (ya da arkadaşının bilgisayarında).
2. README'deki kurulum adımlarını harfiyen uygula.
3. Uygulama açılıyor, demo veriyle MT-05 ve MT-11'in kısa hâli çalışıyor.
4. GitHub Actions yeşil, `v1.0.0` sürümü Releases sayfasında.

| Tarih | Test eden | Sonuç | Not |
|---|---|---|---|

## MT-17 — Kendi API anahtarıyla gerçek yapay zekâ (v1.1)
Not: Bu test, sağlayıcıya göre birkaç kuruşluk ücret doğurur. Anahtarı **yalnızca uygulamanın Ayarlar ekranına** gir; sohbete yazma.
1. Ayarlar → Yapay zekâ: geçersiz bir anahtar gir → "Anahtar doğrulanamadı", kaydedilmez.
2. Geçerli anahtarını gir → kaydedildi, yalnızca son 4 karakteri görünür; rozet "Yapay zekâ".
3. Yeni proje → AI senaryo → metin konuya özgü ve marka tonunda (mock kalıbı değil).
4. Anahtarı sil → rozet "Demo içerik", senaryo üretimi tekrar mock kalıbıyla.
5. Eski hiçbir özellik bozulmamış: MT-05 ve MT-08'in ana adımları çalışıyor.

| Tarih | Test eden | Sonuç | Not |
|---|---|---|---|
