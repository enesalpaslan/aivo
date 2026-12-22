# AIVO — Tarayıcı Kabul Testleri (🧪 MT)

Kritik bir bileşen web sitesinde kullanılabilir hâle geldiğinde, bir kullanıcının yapacağı işlemler **gerçek bir tarayıcıda** uçtan uca denenir. Bu testleri **Claude kendisi yürütür**: Claude in Chrome eklentisiyle (yoksa yerleşik tarayıcıyla) sayfaları açar, formları doldurur, butonlara basar ve her adımın sonucunu beklenenle karşılaştırır. Yürütme kuralları `CLAUDE.md` §5'tedir.

İstisna: `[KULLANICI]` etiketli testler (MT-17: gerçek API anahtarı gerektirir) yalnızca kullanıcı tarafından yapılır.

**Hazırlık (her MT):** Claude `tools/dev.sh`'ı arka planda başlatır (test modu gereken MT'lerde `TEST_MODE=true`), gerekiyorsa `tools/seed_demo.py` ile demo veriyi kurar. Adres: http://localhost:5173. Demo hesaplar: `.env`'deki `DEMO_*` değerleri.

**Doğrulama:** Her adımda sayfa metni/erişilebilirlik ağacı okunur, beklenen metin ve durum aranır; tarayıcı konsolunda hata olmamalıdır. "Beklenen"de veri durumu varsa (ör. kota, yayın durumu) API ile ayrıca doğrulanır.

**Kanıt:** Mümkünse testin GIF kaydı `06_Validation/evidence/MT-xx_<ad>.gif`; her durumda sonuç tablosunda her adımın gözlenen sonucu kısa olarak yazılır.

**Sonuç kaydı:** Her MT'nin altındaki tabloya yeni satır eklenir (`Test eden`: `Claude (Chrome)` / `Claude (yerleşik tarayıcı)` / kişi adı). Kaldı ise her sorun `07_Defect_Management/Defect_Log.md`'ye kaydedilir, `GELISTIRME.md`'ye düzeltme görevi eklenir, düzeltmeden sonra test baştan tekrarlanır (yeni satır).

---

## MT-01 — Uygulama iskeleti açılıyor mu?
1. `tools/dev.sh` ile uygulamayı başlat.
2. http://localhost:5173 adresini aç → AIVO başlıklı boş bir ana sayfa görünür.
3. http://localhost:8000/api/health adresini aç → `{"status":"ok"}`.
4. GitHub Actions'ta son çalıştırma yeşil ✓ (Claude: `api.github.com/repos/enesalpaslan/aivo/actions/runs` ile doğrular).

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
| 10.12.2026 | Claude (Chrome) | Kaldı | Hazırlıkta: tarayıcıda önceki denemeden kalan geçersiz belirteçle `/kayit` açılınca `/giris`'e yönlendi → D-001. Adımlara geçilmedi; düzeltme T2.F1. |
| 10.12.2026 | Claude (Chrome) | Geçti | D-001 koşulu (geçersiz belirteçle /kayit) artık açık kalıyor. 1: alan yanında Türkçe parola hatası · 2: kayıt → Pano, giriş yapılmış · 3: büyük harfli e-posta → "…zaten var" · 4: 5. denemede "Hesap 15 dakika kilitlendi", 6. denemede doğru parola reddedildi (API 423, DB kilitli) · 5: demo yönetici → /yonetim, yalnızca "Hesaplar" menüsü; /projeler → /yonetim. Konsol hatasız. Kanıt: `evidence/MT-02_kayit-giris.md` |

## MT-03 — Marka profili
1. Yeni hesapla giriş → marka profili ekranına yönlendirilirsin.
2. İşletme adını 1 karakter bırak, hedef kitleyi boş bırak, kaydet → iki alanda da hata.
3. "Elif'in Kahvecisi", Yiyecek-İçecek, Samimi (FRIENDLY), hedef kitle, CTA "Siparişler için profildeki linke tıklayın", yasaklı kelime "ucuz" → kaydet → başarılı.
4. Sayfayı yenile → bilgiler korunmuş.
5. Yasaklı kelimeye boşluklu bir ifade ("çok ucuz") eklemeyi dene → hata.

| Tarih | Test eden | Sonuç | Not |
|---|---|---|---|
| 10.12.2026 | Claude (Chrome) | Geçti | 1: yeni hesap → /marka-profili, karşılama notu · 2: ad ve hedef kitle (ayrıca boş sektör/ton) alan yanında hata, istek gitmedi · 3: geçerli profil → "Marka profili kaydedildi." · 4: yenilemede tüm alanlar ve "ucuz" etiketi korunmuş · 5: "çok ucuz" → "boşluk içeremez" hatası, eklenmedi. Konsol hatasız. Kanıt: `evidence/MT-03_marka-profili.md` |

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
| 11.12.2026 | Claude (yerleşik tarayıcı) | Geçti | 1: proje Taslak, süre ipucu 15–90 · 2: EN'de yalnızca EN sesler · 3: başlık + 4 sahne, Senaryo hazır · 4: "ucuz" → yasaklı kelime hatası ve kelime işaretlendi, senaryo değişmedi · 5: taşı/sil/ekle kaydedildi, yenilemede kalıcı · 6: 4 paragraf → 4 sahne · 7: durum filtresi 2/1 sonuç. Konsol: yalnızca beklenen 400. Kanıt: `evidence/MT-04_proje-senaryo.md` |

## MT-05 — Video üretimi ve oynatma
1. MT-04'teki projede "Videoyu oluştur" → durum "Oluşturuluyor", birkaç saniye/dakika sonra "Hazır".
2. Video oynatıcıda videoyu izle: dikey, sahneler sırayla renkli ekranlar, altta altyazı, son sahnede CTA metni. (Ses mock olduğu için sessizdir — bu beklenen durum.)
3. Kota göstergesi 1 artmış olmalı (ör. 1/10).
4. Videoyu indir ve bilgisayarda aç → oynuyor.
5. Senaryoyu düzenleyip kaydet → durum tekrar "Senaryo hazır", eski video artık gösterilmez.
6. (Claude kotayı demo veriyle 10/10'a getirir) Yeni render dene → "Bu ayki video kotanız doldu".

| Tarih | Test eden | Sonuç | Not |
|---|---|---|---|
| 11.12.2026 | Claude (yerleşik tarayıcı) | Geçti | 1: hazırlanıyor → ~9 sn'de Video hazır, 45,2 sn · 2: 1080×1920, altyazı, son sahnede CTA · 3: kota 0/10 → 1/10 · 4: indirme bağlantısı + API dosyası aynı (455.830 bayt), FFmpeg hatasız çözdü (tarayıcı indirmesi izin gerektirdiği için) · 5: düzenleme → Senaryo hazır, video kalktı · 6: 10/10 → "kotanız doldu", buton pasif, 409. Kanıt: `evidence/MT-05_video-uretimi.md` |

## MT-06 — Açıklama ve hashtag
1. Videosu hazır projede "Öneri üret" → her platform sekmesinde açıklama + hashtag'ler.
2. YouTube Shorts hedefli bir projede metni 100 karakterin üstüne çıkar → sayaç kırmızı, kaydetme hatası.
3. Aynı hashtag'i iki kez (`#Kahve #kahve`) yaz → hata.
4. Açıklamaya "ucuz" yaz → yasaklı kelime hatası.
5. Geçerli metni kaydet, sayfayı yenile → kalıcı.

| Tarih | Test eden | Sonuç | Not |
|---|---|---|---|
| 11.12.2026 | Claude (yerleşik tarayıcı) | Kaldı | 1–4 geçti; 5: kayıt kalıcı ama "Açıklama kaydedildi." mesajı görünmedi → D-002, düzeltme `ad216db` |
| 11.12.2026 | Claude (yerleşik tarayıcı) | Geçti | 2. deneme (yeni proje): 1: iki sekmede öneri (68/100, 68/2200) · 2: 112/100 kırmızı, kayıt hatası · 3: `#Kahve #kahve` tekrar hatası · 4: "Ucuza" yasaklı kelime işaretlendi · 5: "Açıklama kaydedildi." + yenilemede kalıcı (D-002 doğrulandı). Kanıt: `evidence/MT-06_aciklama-hashtag.md` |

## MT-07 — Sosyal hesap bağlama (sandbox)
1. Sosyal hesaplar → Instagram "Bağla" → sahte platform onay sayfası açılır → "İzin ver".
2. AIVO'ya dönülür; hesap listede ACTIVE olarak görünür.
3. Aynı hesabı tekrar bağlamayı dene → "Bu hesap zaten bağlı".
4. TikTok hesabı da bağla.
5. Onay sayfasında "Reddet" seçeneğini dene → hesap eklenmez, anlaşılır mesaj.
6. Bir hesabı kaldır (onay penceresiyle) → listeden kalkar.

| Tarih | Test eden | Sonuç | Not |
|---|---|---|---|
| 11.12.2026 | Claude (yerleşik tarayıcı) | Kaldı | Ekran adımları 1–6 geçti; NFR-03 incelemesinde erişim logunda OAuth `code`/`state` açık → D-003, düzeltme `f7e9991` |
| 11.12.2026 | Claude (yerleşik tarayıcı) | Geçti | 2. deneme: 1–2 Instagram izin → @modakahve Aktif · 3 tekrar → "Bu sosyal medya hesabı zaten bağlı." · 4 TikTok @modakahve_tt Aktif · 5 Reddet → "Bağlantı iptal edildi.", kayıt yok · 6 onay penceresiyle kaldırma → listeden kalktı. API'de/DB'de/logda belirteç ve kod yok (D-003 doğrulandı). Kanıt: `evidence/MT-07_sosyal-hesap.md` |

## MT-08 — Yayın planlama kuralları
1. Videosu hazır projeden "Yayın planla": Instagram hesabı, 1 saat sonrası → planlandı, "Yaklaşan yayınlar"da görünür.
2. 10 dakika sonrasına planla → "Yayın zamanı en erken 15 dakika sonra olabilir".
3. Aynı hesaba ilk yayından 30 dk sonrasına planla → çakışma hatası; tam 60 dk sonrası → kabul.
4. Projenin hedeflemediği bir platformun hesabı listede çıkmamalı (veya seçilince hata).
5. Yayını yeniden zamanla → yeni saat görünür. Sonra iptal et → durum "İptal edildi".
6. Aktif yayını olan projenin senaryosunu düzenlemeyi dene → "Bu projenin aktif yayını var".

| Tarih | Test eden | Sonuç | Not |
|---|---|---|---|
| 11.12.2026 | Claude (yerleşik tarayıcı) | Geçti | 1 06:38 planlandı, açıklama ön dolu, listede · 2 +10 dk → pencere hatası alanda · 3 +30 dk çakışma, +60 dk kabul · 4 YouTube hesabı listede yok · 5 09:38'e taşındı, onay pencereli iptal → "İptal edildi" · 6 düzenleme → "Projenin planlı veya süren yayınları var.", proje değişmedi. Ek bulgu D-004 (AC-05.4 yönlendirme) düzeltildi. Kanıt: `evidence/MT-08_yayin-planlama.md` |

## MT-09 — Otomatik yayınlama ve yeniden deneme (test modu)
Hazırlık: Claude uygulamayı `TEST_MODE=true` ile başlatır.
1. Bir yayın planla (ör. 20 dk sonrası).
2. Yönetici hesabıyla "Saati ileri al" → 25 dk.
3. İşletme hesabında yayın ≤ 1 dk içinde "Yayınlandı"; detayda sahte platform bağlantısı ve 1 deneme kaydı; bildirim geldi.
4. Claude sandbox'ı "sonraki 2 yükleme 503 dönsün" olarak ayarlar → yeni yayın planla, saati ilerlet → "Yeniden denenecek" durumu, saat +1 dk, +5 dk ilerletildikçe denemeler artar, 3. denemede yayınlanır.
5. Kalıcı hata (403) senaryosu → yayın "Başarısız", bildirim geldi.

| Tarih | Test eden | Sonuç | Not |
|---|---|---|---|
| 11.12.2026 | Claude (yerleşik tarayıcı) | Geçti | 1: 06:34'e planlandı · 2: saat 06:14→06:39 · 3: Yayınlandı, sbx-000001 bağlantısı, 1 deneme, POST_PUBLISHED (DB; bildirim ekranı T14.2) · 4: 2×5xx → Yeniden denenecek 07:41, 07:46 → 3. denemede Yayınlandı (sayfa kendiliğinden yenilendi) · 5: 4xx → Başarısız + POST_FAILED. D-004 de doğrulandı. Kanıt: `evidence/MT-09_otomatik-yayinlama.md` |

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
| 11.12.2026 | Claude (yerleşik tarayıcı) | Geçti | 1: seri Duraklatıldı, Sal-Cum 18:00, Onayımı bekle · 2: "Serinin konu kuyruğu boş." · 3: 3 konu; büyük harfli tekrar → "Bu konu seride zaten var." · 4: 5 öneri, 2'si eklendi, diğerleri eklenmedi · 5: taşıma + silme, API'de aynı sıra · 6: Aktif; Free'de 2. seri → aktif seri sınırı · 7: düzenleme yok, "önce seriyi duraklatın" (doğrudan URL iyileştirildi) | [kanıt](evidence/MT-10_seri-konu-kuyrugu.md) |

## MT-11 — Serinin kendi kendine video üretmesi (test modu)
1. MT-10'daki aktif seride "Sonraki slotu şimdi üret".
2. Çalıştırma geçmişinde yeni kayıt: konu = kuyruğun ilk konusu; birkaç saniye/dakika sonra "Tamamlandı", bağlantılı proje ve yayın.
3. Oluşan projeyi aç: senaryo marka tonunda, video hazır, CTA var.
4. Yayın "Onay bekliyor" durumunda; "Onay gerekli" bildirimi geldi; konu kuyrukta artık yok (işlemde).
5. Kuyruğu boşalt ve tekrar "Sonraki slotu şimdi üret" → çalıştırma "Atlandı (kuyruk boş)", seri "Duraklatıldı (sistem)", bildirim geldi.
6. Kuyruğa konu ekle → seri kendiliğinden aktifleşmez; elle aktifleştirilmesi gerekir.

| Tarih | Test eden | Sonuç | Not |
|---|---|---|---|
| 11.12.2026 | Claude (yerleşik tarayıcı) | Geçti | 1: üretim başladı · 2: ilk konu, ~18 sn'de Tamamlandı + proje/yayın bağlantıları · 3: Video hazır 30 sn, son karede CTA (senaryo mock) · 4: PENDING_APPROVAL, APPROVAL_REQUIRED (DB), konu Üretimde · 5: Atlandı (kuyruk boş), seri sistemce duraklatıldı + bildirim (DB) · 6: konu ekleyince aktifleşmedi, elle aktifleşti. Kanıt: `evidence/MT-11_seri-otomatik-uretim.md` |

## MT-12 — Onaylama, reddetme, süre dolumu
1. "Onay bekleyenler" ekranında MT-11'deki videoyu aç: video, senaryo, yayın metni, kalan süre görünür.
2. Onayla → durum "Planlandı", yaklaşan yayınlarda görünür.
3. Yeni bir seri videosu üret → Reddet → konu kuyruktan kaldırılır.
4. Yeni bir seri videosu üret → saati slot − 59 dk'ya ilerlet → onay butonu "Onay süresi doldu" hatası verir; ≤ 1 dk içinde durum "Süresi doldu", bildirim geldi, konu kuyruğun başına döndü.

| Tarih | Test eden | Sonuç | Not |
|---|---|---|---|
| 11.12.2026 | Claude (yerleşik tarayıcı) | Geçti | 1: video 1080×1920, senaryo, metin, kalan süre · 2: Planlandı, Yayınlar'da görünüyor (pano T14.2) · 3: ret penceresi → Reddedildi, konu kuyruktan kalktı · 4: slot − 59 dk'da Onayla → "Bu videonun onay süresi doldu.", ~30 sn'de Süresi doldu, POST_EXPIRED (DB), konu kuyruğun başında. Ek: onaylanan yayın yayınlandı, konu PUBLISHED. Kanıt: `evidence/MT-12_onay-ret-sure-dolumu.md` |

## MT-13 — Bildirimler ve pano
1. Üst çubukta okunmamış bildirim sayısı görünür.
2. Bildirimler ekranında bir bildirime tıkla → ilgili proje/yayın açılır, sayı azalır.
3. Pano: projeler, seriler, onay bekleyenler, yaklaşan yayınlar ve kota kutuları doğru sayılarla dolu.

| Tarih | Test eden | Sonuç | Not |
|---|---|---|---|
| 11.12.2026 | Claude (yerleşik tarayıcı) | Geçti | 1: rozet 10 · 2: "Videonuz hazır" → proje 5, rozet 9; "Onayınızı bekleyen…" → onay sayfası, rozet 8 · 3: kota 5/10, onay bekleyen 1 (kalan süreyle), yaklaşan 1, 5 proje, 1 aktif seri — API ile aynı. Kanıt: `evidence/MT-13_bildirimler-pano.md` |

## MT-14 — Yönetici işlemleri
1. Yönetici girişi → hesap listesi: e-posta, işletme adı, plan, durum, kota kullanımı, aktif seri sayısı.
2. Demo işletmeyi askıya al → (ikinci tarayıcıda — Claude: işletme oturumu yerleşik tarayıcıda, yönetici Chrome'da — açık olan) işletme oturumu bir sonraki işlemde "Hesabınız askıya alındı"; planlı yayınları iptal, serileri duraklatılmış.
3. Yönetici kendi hesabını askıya almayı dener → hata.
4. Hesabı tekrar aktifleştir → giriş yapılabilir; iptal edilen yayınlar geri gelmez.
5. Pro planlı ve 2 aktif serisi olan hesabı Free'ye düşür → tüm serileri duraklatılır, bildirim alır.

| Tarih | Test eden | Sonuç | Not |
|---|---|---|---|
| 11.12.2026 | Claude (yerleşik tarayıcı, iki köken) | Geçti | 1: tüm sütunlar · 2: işletme sekmesi "Hesabınız askıya alındı.", yayınlar CANCELLED, seri PAUSED · 3: kendi satırında düğme yok; API 409 CANNOT_SUSPEND_SELF · 4: giriş 200, iptaller geri gelmedi · 5: Pro + 2 aktif seri → Free: iki seri "Plan düşürüldü", 2 bildirim. Kanıt: `evidence/MT-14_yonetici-islemleri.md` |

## MT-15 — Uçtan uca: "Elif'in Kahvecisi"nin bir haftası
1. Sıfırdan kayıt, marka profili (yasaklı "ucuz", CTA).
2. Instagram ve TikTok hesaplarını bağla.
3. Seri: Salı + Cuma 18:00 "Kahve demleme ipuçları" (onaylı); seri: Pazar 12:00 "Menüden bir ürün" (otomatik yayın). 3'er konu ekle, aktifleştir (Free'de limit → Claude hesabı Pro yapar).
4. Test modunda saati bir hafta boyunca adım adım ilerlet: onaylı videoları onayla, birini reddet.
5. Hafta sonunda: yayınlananlar "Yayınlandı", reddedilen konu kaldırılmış, çalıştırma geçmişinde sessiz kayıp yok (her slot yayınlandı ya da nedeniyle atlandı — SC-09).
6. Uygulamayı kapatıp yeniden başlat (Claude) → veriler yerinde.

| Tarih | Test eden | Sonuç | Not |
|---|---|---|---|
| 11.12.2026 | Claude (yerleşik tarayıcı, iki köken) | Geçti | 1: kayıt + profil (ucuz, CTA) · 2: IG + TikTok Aktif · 3: iki seri, 3'er konu; Free sınırı → yönetici Pro yaptı → ikisi aktif · 4: Paz otomatik yayınlandı, Sal onaylandı → yayınlandı, Cum reddedildi · 5: 2 Yayınlandı + 1 Reddedildi, reddedilen konu REMOVED, 3 slotun hepsi kayıtlı (SC-09) · 6: yeniden başlatma sonrası 16 tablo aynı. Kanıt: `evidence/MT-15_uctan-uca-hafta.md` |

## MT-16 — v1.0 son kontrol: temiz kurulum
1. Repoyu **geçici yeni bir klasöre** `git clone` et (Claude: scratchpad klasörüne; test sonunda siler).
2. README'deki kurulum adımlarını harfiyen uygula.
3. Uygulama açılıyor, demo veriyle MT-05 ve MT-11'in kısa hâli çalışıyor.
4. GitHub Actions yeşil, güncel sürüm (`v1.2.0`, K-85) Releases sayfasında.

| Tarih | Test eden | Sonuç | Not |
|---|---|---|---|
| 21.12.2026 | Claude (yerleşik tarayıcı) | Kaldı | 1–2: klon + README kurulumu ✓ · 3: MT-05 kısa ✓; MT-11 kısa ✗ — `TEST_MODE=true tools/dev.sh` test modunu açmadı (D-010) · 4: — |
| 21.12.2026 | Claude (yerleşik tarayıcı) | Geçti | D-010 düzeltmesinden (`93656a2`) sonra yeni klon: 1–2: kurulum ✓ · 3: MT-05 kısa (1080×1920, 30 sn, kota 1/10) ✓, MT-11 kısa (çalıştırma Tamamlandı, yayın Onay bekliyor) ✓ · 4: CI yeşil, `v1.2.0` Release ✓. Kanıt: `evidence/MT-16_temiz-kurulum.md` |

## MT-17 — [KULLANICI] Kendi API anahtarıyla gerçek yapay zekâ (v1.1)
Bu testi **kullanıcı** yapar: Claude gerçek bir API anahtarını hiçbir alana giremez. Claude uygulamayı hazırlar, adımları verir ve sonucu kaydeder.
Not: Bu test, sağlayıcıya göre birkaç kuruşluk ücret doğurur. Anahtarı **yalnızca uygulamanın Ayarlar ekranına** gir; sohbete yazma.
1. Ayarlar → Yapay zekâ: geçersiz bir anahtar gir → "Anahtar doğrulanamadı", kaydedilmez.
2. Geçerli anahtarını gir → kaydedildi, yalnızca son 4 karakteri görünür; rozet "Yapay zekâ".
3. Yeni proje → AI senaryo → metin konuya özgü ve marka tonunda (mock kalıbı değil).
4. Anahtarı sil → rozet "Demo içerik", senaryo üretimi tekrar mock kalıbıyla.
5. Eski hiçbir özellik bozulmamış: MT-05 ve MT-08'in ana adımları çalışıyor.

| Tarih | Test eden | Sonuç | Not |
|---|---|---|---|

## MT-18 — Gerçek demo modu: Gemini + Pixabay ile video (CR-02)
Anahtarları **kullanıcı** kök `.env` dosyasına kendisi yazar (`GEMINI_API_KEY`, `PIXABAY_API_KEY`); sohbete yazmaz. Testin geri kalanını Claude yürütür. Gemini TTS ücretlidir (video başına ~1 sent).
1. `.env`'de `ADAPTER_MODE=real` iken anahtarlardan biri boşsa `tools/dev.sh` açılmaz ve eksik anahtarın adını söyler.
2. Anahtarlar dolu, `ADAPTER_MODE=real` ile `tools/dev.sh` → uygulama açılır, `/api/health` 200.
3. İşletme hesabıyla yeni proje (Türkçe, kadın ses, Gerçekçi stil, 30 sn) → "AI ile senaryo üret" → 3–8 sahne, konuya ve marka profiline özgü, akıcı Türkçe cümleler (mock kalıbı değil).
4. "Videoyu oluştur" → video hazır olur; MP4'te her sahnede konuyla ilgili gerçek fotoğraf, alt kısımda altyazı ve **duyulabilir Türkçe seslendirme** vardır; süre hedefe yakındır.
5. "Öneri üret" (açıklama) → konuya özgü açıklama ve geçerli hashtag'ler (BR-07 sınırı içinde).
6. `.env`'de `ADAPTER_MODE=mock`'a dönülünce uygulama eskisi gibi mock çalışır.

| Tarih | Test eden | Sonuç | Not |
|---|---|---|---|
| 15.12.2026 | Claude (yerleşik tarayıcı) | Geçti | 6/6 adım; yol üstünde 3 sorun bulunup düzeltildi (model zaman aşımı, Pixabay 403, Türkçe karakter — K-77). Kanıt: `evidence/MT-18_gercek-demo.md`, `evidence/MT-18_gercek-demo-kareler.png` |

## MT-19 — Yeni arayüz: ilk kez gelen kullanıcı (v2.0, DENEME modu)
Gereksinimler: FR-25, NFR-11 (ve NFR-07 G1–G2'nin arayüz önkoşulu). Terimler: `03_Application/UI_GLOSSARY.md`.
1. Yeni e-postayla kayıt ol → Ana sayfa açılır; üstte "Deneme modu" şeridi; 3 adımlı rehber (Markanı tanıt · Hesabını bağla · İlk videonu oluştur), hiçbiri tamamlanmamış.
2. Rehberden "Markanı tanıt" → Markam ekranı: her alanın altında açıklama ve örnek; "Nasıl konuşalım?" seçeneklerinin altında örnek cümle. Boş kaydetmede hatalar alanların yanında, sade Türkçe. Geçerli bilgilerle kaydet → Ana sayfada 1. adım tamamlandı.
3. "Hesabını bağla" → Bağlı hesaplar: üç platform kartı; YouTube'u bağla (sandbox) → kart "Bağlı"; rehberde 2. adım tamamlandı.
4. "İlk videonu oluştur" → Yeni video sihirbazı: adım göstergesi; alan etiketleri sözlükteki gibi (Video ne hakkında?, Nerede paylaşılacak?, Seslendiren, Görüntü tarzı, Video uzunluğu). Video metni "Yapay zekâ yazsın" → "Videoyu oluştur" → ilerleme göstergesi → "Video hazır", oynatıcıda izlenir.
5. Paylaşım yazısı öner → düzenle → "Paylaşımı zamanla" (yarın 18:00) → Paylaşımlar sayfasında takvimde görünür, durum "Zamanlandı". Ana sayfada rehber gizlendi.
6. Tüm ekranlarda (Ana sayfa, Videolarım, video ayrıntısı, Otomatik planlar, Paylaşımlar, Bağlı hesaplar, Markam, Bildirimler): ham durum/hata kodu (DRAFT, SCHEDULED, VALIDATION_ERROR…) ve "render, slot, CTA, hashtag" gibi teknik kelimeler görünmez; boş listelerde bir sonraki adımı söyleyen boş durum var; konsolda hata yok.
7. Pencere 375 px genişlikte: hiçbir ekranda yatay kaydırma yok, menü alt çubukta; 1440 px'te yan menü. Eski adres (`/projeler`) yeni adrese (`/videolar`) yönlenir.

| Tarih | Test eden | Sonuç | Not |
|---|---|---|---|
| 21.12.2026 | Claude (yerleşik tarayıcı, Windows) | Kaldı | 1–2 ✓ (boş kayıtta 4 alan hatası sade Türkçe, kayıttan sonra rehberde 1. adım tamam) · 3 ✗ — aynı veritabanındaki ikinci AIVO hesabı YouTube'u bağlayamadı: izin sayfası herkese aynı örnek adı (`aivo_demo`) öneriyor → "Bu platform hesabı zaten bir AIVO hesabına bağlı" (**D-008**, açık kayıttı) → T21.F1 ile düzeltildi. |
| 21.12.2026 | Claude (yerleşik tarayıcı, Windows) | Geçti | D-008 düzeltmesinden sonra yeni hesap (`mt19b@aivo.test`), deneme modu, 1440 px: 1 ✓ şerit "Deneme modundasın…", rehber 0/3 · 2 ✓ alan altı açıklama ve örnek; ton seçeneklerinde örnek cümle; boş kayıtta 4 hata alan yanında; kayıt → 1/3 · 3 ✓ üç platform kartı, "YouTube hesabını bağla" → izin sayfası (farklı örnek ad) → "Bağlı", 2/3 · 4 ✓ adım göstergesi (Konu › Video metni › Videoyu oluştur › İzle › Paylaşım yazısı › Paylaş), etiketler sözlükteki gibi; "Yapay zekâ yazsın" okunur cümleler; "Videoyu oluştur" → "Video hazırlanıyor" → "Video hazır", oynatıcı (30 sn) · 5 ✓ "Yapay zekâ önersin" → yazı düzenlendi ve kaydedildi → tek hesap seçili geldi → 22 Aralık 18:00 zamanlandı → takvimde Salı 18:00 "Zamanlandı"; ana sayfada rehber gizlendi, yaklaşan paylaşım "22 Aralık 2026 Salı, 18:00" · 6 ✓ 9 ekran × 2 genişlik otomatik tarama: ham kod/teknik kelime yok, konsol hatası yok; boş durumlar (Otomatik planlar, Kontrol bekleyenler) sonraki adımı söylüyor · 7 ✓ 375 px'te yatay taşma yok, "Ana menü" alt çubukta (Ana sayfa · Videolar · Paylaşımlar · Planlar · Daha fazla); 1440 px'te yan menü; `/projeler` → `/videolar`. Kanıt: `evidence/v2_ui/31_MT-19_paylasimlar-takvim_1440.jpg`, T21.9 ekran görüntüleri. |

## MT-23 — Gerçek yapay zekâ videosu (v2.0, GERÇEK mod)
Gereksinimler: FR-20, FR-21, NFR-10 (tek ölçüm; 5 ölçümlük performans koşusu T26.2 ile ertelendi, K-102). Önkoşul: kök `.env`'de `ADAPTER_MODE=real`, `GEMINI_API_KEY` (görsel ve klip modelleri için **ücretli katman**), kullanıcı tarafından girilmiş. Claude yürütür.
1. `tools/dev.sh` → uygulama açılır, üst şeritte "Deneme modu" **yok**; `/api/health` 200.
2. İşletme hesabıyla yeni video (Türkçe, 30 sn, YouTube) → "Yapay zekâ yazsın" → 6 civarı sahne, konuya ve markaya özgü akıcı Türkçe.
3. Video ayrıntısında maliyet kartı: tahmin 1,00 $'ın altında; kalemler (görsel sayısı, klip saniyesi, seslendirme karakteri) görünür.
4. "Videoyu oluştur" → ilerleme çubuğu yüzdeyle ilerler → "Video hazır"; render süresi ≤ 6 dk.
5. MP4 incelenir (ffprobe + kareler): 1080×1920, süre hedefe yakın; açılışta hareketli klip (sesi kapalı), sahnelerde konuya uygun üretilmiş görseller ve yavaş hareket, okunur altyazı, duyulur Türkçe seslendirme, sonda CTA.
6. Gerçekleşen maliyet kartta görünür, ≤ 1,00 $ ve tahminden farkı ≤ %20.
7. Konsolda hata yok; 375 px'te kart ve çubuk taşmıyor.

| Tarih | Test eden | Sonuç | Not |
|---|---|---|---|
| 22.12.2026 | Claude (yerleşik tarayıcı) | Geçti | 1 ✓ GERÇEK mod, "Deneme modu" şeridi yok, health 200 · 2 ✓ 4 sahne, konuya ve markaya özgü akıcı Türkçe ("Kışın En Tatlı İkilisi…") · 3 ✓ kart: Tahmini maliyet 0,64 $ — 3 sahne görseli · 6 sn açılış klibi · 398 karakter seslendirme · 4 ✓ ilerleme çubuğu %0→13→40→86 → "Video hazır"; render 98 sn · 5 ✓ 1080×1920, 31,5 sn, h264+aac; açılışta buharlı salep klibi, sahnelerde konuya uygun üretilmiş görseller, okunur altyazı, ses ortalama −19 dB (1 sn'den uzun sessizlik yok), sonda turuncu CTA · 6 ✗→✓ gerçekleşen maliyet ekranda yoktu (**D-012**) → düzeltildi: "Maliyet: 0,64 $" (tahminle aynı, sınırın altında) · 7 ✓ konsolda yeni hata yok; 375 px'te yatay taşma yok. Gözlem (T25.1b'ye): geçişte iki sahnenin altyazısı ≈0,5 sn üst üste biniyor; son sahnede CTA hem kutuda hem altyazıda. Kanıt: `evidence/MT-23_gercek-video-kareler.png` |

## MT-24 — Gerçek trend raporu (v2.0, GERÇEK mod)
Gereksinimler: FR-23, FR-24, NFR-10 (rapor süresi). Önkoşul: MT-23 önkoşulları + `YOUTUBE_API_KEY`. Claude yürütür.
1. Fikirler ekranı menüde görünür; "Trendleri tara" → ilerleme adımları (araştır, topla, analiz et, uyarla) → rapor ≤ 5 dk'da tamamlanır.
2. Popüler videolar listesi gerçek YouTube Shorts'tur (bağlantılar açılır), markanın sektörüyle ilgilidir; her birinde analiz (konu, kanca, neden ilgi gördü) Türkçe.
3. Fikir kartları markaya uyarlanmış, başka marka/kanal adı içermeyen, doğal Türkçe; BR-20'ye uygun (en az 3 fikir).
4. Bir fikirden "Video yap" → yeni video formu konu dolu gelir → yapay zekâ senaryosu fikrin kancasını kullanır → video gerçek modda üretilir.
5. Fikir kartında "1 kez kullanıldı" ve oluşturulan videoya bağlantı.

| Tarih | Test eden | Sonuç | Not |
|---|---|---|---|
| 22.12.2026 | Claude (yerleşik tarayıcı) | Geçti | 1. tur ✗: rapor ADAPT adımında Tamamlanamadı — Gemini bağlantıyı yanıtsız kapattı, yeniden denenmedi (**D-013**) → düzeltildi. 2. tur: 1 ✓ ilerleme adımları (Aranacak konular · Popüler videolar · Neden tuttuğu · Sana özel fikirler), rapor 75 sn'de Hazır · 2 ✓ 10 gerçek Shorts (youtube.com/shorts bağlantıları, 26 B–518 B izlenme), hepsi fırın/ekmek; Türkçe analiz (konu, neden ilgi gördü) · 3 ✓ 8 fikir, markaya uyarlanmış ("Ada Fırın", Moda/Kadıköy), başka kanal adı yok, doğal Türkçe · 4 ✓ "Hafta Sonu Kahvaltılarının Vazgeçilmezi Taze Simit" → form fikirle dolu → senaryo fikrin kancasıyla açılıyor → video 156 sn'de, 34,3 sn, 0,64 $ (simit hamuru şekillendirme klibi, susamlama, fırından çıkan simitler, çay ile servis) · 5 ✓ kartta "1 kez kullanıldı". Gözlem (T25.1b'ye): 10 videonun tamamı ilk arama ifadesinden (ekmek) — diğer ifadeler listeye girmedi. Kanıt: `evidence/MT-24_trend-fikri-video-kareler.png` |

## MT-25 — Gerçek yayın: YouTube Shorts ve Instagram Reels (v2.0, GERÇEK mod)
Gereksinimler: FR-04, FR-10, FR-22 (a–f), BR-09, BR-23. TikTok gerçek modda kapsam dışı (K-121). Önkoşul: MT-23 önkoşulları + `.env`'de `YOUTUBE_CLIENT_ID/SECRET`, `INSTAGRAM_APP_ID/SECRET/CONFIG_ID`, `PUBLIC_BASE_URL` (ngrok tüneli açık; `Platform_Setup.md`). Hesap girişleri ve izin ekranları **kullanıcıya** aittir; Claude bağlantı adresini hazırlar, gerisini yürütür.
1. Bağlı hesaplar ekranı yalnızca ayarlanmış platformları gösterir (YouTube, Instagram); açıklama TikTok'u anmaz.
2. YouTube bağla → Google izin ekranı (kullanıcı) → AIVO'ya dönüş → kartta kanal adı, "Bağlı".
3. Instagram bağla → Meta birleşik giriş, **Instagram ile giriş** (kullanıcı) → portföy + Instagram hesabı seçimi → kartta kullanıcı adı, "Bağlı".
4. Hazır bir video için paylaşım yazısı ("Yapay zekâ önersin") → kaydet → YouTube'a ≥ 15 dk sonrasına zamanla → zamanında PUBLISHED, platform bağlantısı açılır; YouTube API'si videoyu herkese açık, başlık/açıklama/etiketlerle döndürür.
5. Instagram'ı hedefleyen video → Instagram'a zamanla → Meta videoyu imzalı genel bağlantıdan çeker → PUBLISHED, Reels bağlantısı.
6. Belirteç yenileme: YouTube erişim belirteci son geçerlilikten ≥ 10 dk önce kendiliğinden yenilenir (BR-23); Instagram bağlantısı süresizdir (K-122). Kartta bitiş saati yerine bu açıklama görünür (K-123).
7. Hesap kaldırma (FR-04d) gerçek hesapta denenmez (kullanıcı isteği, bağlantılar açık kalır); akış otomatik testlerde ve eski deneme hesabı kaldırılırken doğrulandı.

| Tarih | Test eden | Sonuç | Not |
|---|---|---|---|
| 22–23.12.2026 | Claude (yerleşik tarayıcı) + kullanıcı (izin ekranları) | Geçti | 1 ✓ yalnızca YouTube + Instagram; açıklama "Videolarını paylaşacağın hesaplar: YouTube Shorts ve Instagram Reels." (önce TikTok'u da anıyordu → K-123) · 2 ✓ @malikenesalpaslan bağlandı (eski deneme hesabı @aivo_demo uygulama içi onayla kaldırıldı) · 3 ✗→✓ Meta "Instagram girişi"ni yeni uygulamalarda kapatmış → birleşik girişe uyarlandı (K-122); Facebook oturumuyla "Uygulama aktif değil" → `prompt=login` ile Instagram girişi → @menenesalpaslan431 bağlandı, süresiz · 4 ✓ "Kışın En Tatlı İkilisi Ada Fırın'da" 00:40'a zamanlandı → 00:40:2x PUBLISHED, https://youtube.com/shorts/FD7C1v8JYdQ; Data API: public/processed, 32 sn, açıklama + #Shorts, etiketler. Gözlem: #Shorts 100 karakter sınırına sığsın diye son etiket (#Salep) düştü (**D-014**) · 5 ✓ yeni video (poğaça, 32 sn, 0,64 $) 01:20'ye zamanlandı → Meta `GET /api/public/media/…` ile videoyu çekti → PUBLISHED, https://www.instagram.com/reel/DhRHLYWiYo3/ · 6 ✓ YouTube belirteci 01:10'da yenilendi (bitiş 01:20 → 02:10); kart "Bağlantı süresi dolmadan otomatik yenilenir.", Instagram "Bağlantının süresi dolmaz." · 7 — kullanıcı isteğiyle gerçek hesapta yürütülmedi. Kanıt: `evidence/MT-25_instagram-reels-kareler.png` |
