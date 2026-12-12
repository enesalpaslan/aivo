# AIVO — UAT Raporu (Bağımsız Kabul Testi)

> **Durum: Yürütülmedi (Not Run).** Bu belge, ders sorumlusunun eşleştireceği **değerlendirici grubun** dolduracağı rapordur (yönerge §6.1). Senaryolar, kabul kriterleri ve kurulum adımları `06_Validation/UAT_Guide.md`'dedir. Geliştirici ekip bu rapordaki "Gerçek sonuç", "Pass/Fail", "Geri bildirim" ve "Karar" alanlarını doldurmaz.

| Alan | Değer |
|---|---|
| Değerlendirici grup | (grup adı / üyeler) |
| Değerlendirme tarihi | |
| Uygulama sürümü | `v1.1` etiketi (commit SHA: ) |
| Ortam | (işletim sistemi, tarayıcı, `TEST_MODE=true`) |
| Kılavuz | `06_Validation/UAT_Guide.md` |
| Kabul ölçütü (SC-07) | Yürütülen senaryoların ≥ %80'i Pass ve açık kritik hata yok; en az 5 senaryo |

## 1. Senaryo ve kabul kriteri sonuçları

| Senaryo | AC ID | Tür | Given | When | Then (beklenen) | Gerçek sonuç | Pass/Fail | Kullanıcı geri bildirimi | Kanıt |
|---|---|---|---|---|---|---|---|---|---|
| UAT-01 | AC-01.1 | Pozitif | `elif@modakahve.example` ile kayıtlı hesap yoktur | Kullanıcı bu e-posta ve `Kahve2026` parolasıyla kayıt olur | Hesap oluşturulur; rol İşletme Kullanıcısı, plan Free, durum Aktif'tir; kullanıcı marka profili ekranına yönlendirilir. | | | | |
| UAT-01 | AC-12.1 | Pozitif | Yeni kayıt olmuş hesabın marka profili yoktur | Kullanıcı Moda Kahve profilini (Bölüm 1) girip kaydeder | Profil kaydedilir; kullanıcı proje ve seri oluşturabilir. | | | | |
| UAT-01 | AC-12.2 | Negatif | Hesabın marka profili yoktur | Kullanıcı proje oluşturmaya çalışır | İşlem `BRAND_PROFILE_REQUIRED` ile reddedilir; kullanıcı marka profili ekranına yönlendirilir. | | | | |
| UAT-01 | AC-03.1 | Pozitif | Kullanıcının bağlı Instagram hesabı yoktur | Kullanıcı Instagram'ı seçip platform (sandbox) yetkilendirme ekranında onay verir | Hesap "Aktif" durumuyla Sosyal Hesaplar listesinde görünür; ekranda ve API yanıtında erişim belirteci görünmez. | | | | |
| UAT-02 | AC-04.1 | Pozitif | Moda Kahve marka profili tanımlıdır | Konu "Yeni kış menümüzdeki tarçınlı latte", platform Instagram Reels, dil TR, ses TR_FEMALE, görsel stil MINIMAL, süre 45 sn ile proje oluşturup "Senaryo üret"e basar | Başlık ve 3–8 sahneden oluşan, samimi tonda senaryo gösterilir; her sahnede anlatım ve görsel tanımı vardır; proje "Senaryo hazır" durumundadır. | | | | |
| UAT-02 | AC-05.1 | Pozitif | Proje "Senaryo hazır" durumunda ve 5 sahnelidir | Kullanıcı 2. sahnenin anlatımını değiştirip kaydeder | Değişiklik kalıcı olarak kaydedilir; sayfa yenilendiğinde yeni metin görünür. | | | | |
| UAT-02 | AC-06.1 | Pozitif | Free plandaki hesabın bu ay 9 render'ı vardır; proje "Senaryo hazır"dır | Kullanıcı "Video oluştur"a basar | Render başlar; tamamlandığında proje "Video hazır" olur, 1080×1920 MP4 video seçilen sesle önizlenebilir, altyazılar görünür, video süresi gösterilir ve "Video hazır" bildirimi oluşur. | | | | |
| UAT-02 | AC-12.4 | Pozitif | Profilde kapanış çağrısı "Siparişler için profildeki linke tıklayın" tanımlıdır | Kullanıcı bir projenin videosunu oluşturur | Videonun son sahnesi boyunca kapanış çağrısı ekranda görünür. | | | | |
| UAT-03 | AC-04.6 | Pozitif | Proje Taslak durumundadır | Kullanıcı "Kendi senaryomu gir"i seçer; başlık ve boş satırlarla ayrılmış 4 paragraflık (toplam 400 karakter) metin girer | Senaryo 4 sahne olarak kaydedilir; proje "Senaryo hazır" olur. (2 paragraflık metin `VALIDATION_ERROR` ile reddedilir.) | | | | |
| UAT-03 | AC-12.5 | Negatif | Profilde yasaklı kelime "ucuz" tanımlıdır | Kullanıcı kendi senaryosunda "Kahvelerimiz artık daha ucuza" cümlesini kaydetmeye çalışır | Kayıt `BRAND_WORD_VIOLATION` ile reddedilir ve "ucuza" kelimesi işaretlenir. | | | | |
| UAT-04 | AC-08.1 | Pozitif | Hedef platformu YouTube Shorts olan projenin 45 sn'lik videosu hazırdır; YouTube Shorts hesabı Aktiftir; hesapta başka yayın yoktur | Kullanıcı yayını şimdiden 1 gün sonrasına, geçerli bir açıklamayla planlar | Yayın "Planlandı" durumuyla listede görünür. | | | | |
| UAT-04 | AC-08.4 | Negatif | Planlama ekranı açıktır | Kullanıcı yayın zamanı olarak şimdiden 14 dakika sonrasını seçer | İşlem `SCHEDULE_OUT_OF_WINDOW` ile reddedilir; 15 dakika sonrası kabul edilir. | | | | |
| UAT-04 | AC-08.5 | Negatif | Hesapta 20:00'ye planlı bir yayın vardır | Kullanıcı aynı hesaba 20:59 için yayın planlar | İşlem `SCHEDULE_CONFLICT` ile reddedilir; 21:00 kabul edilir. | | | | |
| UAT-04 | AC-09.1 | Pozitif | Yayın 2 saat sonrasına planlıdır | Kullanıcı yayını iptal eder | Yayın "İptal edildi" durumuna geçer ve zamanı geldiğinde yayınlanmaz. | | | | |
| UAT-05 | AC-13.1 | Pozitif | Moda Kahve'nin Aktif Instagram hesabı vardır | Kullanıcı "Kahve demleme ipuçları" serisini Salı ve Cuma 18:00, TR, TR_FEMALE, MINIMAL, 45 sn, onay modu "Onayımı bekle" ile oluşturur, kuyruğa 1 konu ekler ve "Aktifleştir"e basar | Seri önce "Duraklatıldı" olarak oluşturulur; aktifleştirmeden sonra "Aktif" olur ve bir sonraki paylaşım zamanı gösterilir. | | | | |
| UAT-05 | AC-13.2 | Negatif | Serinin konu kuyruğu boştur | Kullanıcı "Aktifleştir"e basar | İşlem `QUEUE_EMPTY` ile reddedilir; seri Duraklatıldı kalır. | | | | |
| UAT-05 | AC-14.1 | Pozitif | Serinin kuyruğunda 2 konu vardır | Kullanıcı "V60 ile filtre kahve nasıl demlenir" konusunu ekler | Konu kuyruğun 3. sırasına eklenir. | | | | |
| UAT-05 | AC-14.4 | Pozitif | Marka profili ve içerik başlığı tanımlıdır | Kullanıcı "Konu öner"e basar ve önerilerden 2'sini seçer | 5 öneri gösterilir; hiçbiri kuyruktaki bir konuyla aynı değildir; yalnızca seçilen 2 öneri kuyruğun sonuna eklenir. | | | | |
| UAT-06 | AC-15.1 | Pozitif | Seri Aktif, onay modu "Onayımı bekle", sonraki paylaşım Salı 18:00, kuyrukta 3 konu var | Saat Pazartesi 18:00 olur (veya test modunda "Sonraki slotu çalıştır" kullanılır) | En geç 18:02'de üretim başlar; kuyruğun ilk konusu için video ve açıklama üretilir; Salı 18:00 için "Onay bekliyor" durumunda yayın oluşur ve "Onay gerekiyor" bildirimi gelir; kuyrukta 2 konu kalır. | | | | |
| UAT-06 | AC-16.1 | Pozitif | Salı 18:00 için onay bekleyen bir yayın vardır; saat Salı 12:00'dir | Kullanıcı videoyu izleyip "Onayla"ya basar | Yayın "Planlandı" olur ve 18:00'de otomatik yayınlanır. | | | | |
| UAT-06 | AC-10.1 | Pozitif | Sandbox platform başarı döndürecek şekilde ayarlıdır; yayın 10:00'a planlıdır | Saat 10:00 olur | En geç 10:02'de yükleme başlar; yayın "Yayınlandı" olur, gönderi bağlantısı görünür ve "Yayınlandı" bildirimi oluşur. | | | | |
| UAT-07 | AC-16.4 | Pozitif | Onay bekleyen bir yayın vardır | Kullanıcı "Reddet"e basar | Yayın "Reddedildi" olur ve paylaşılmaz; konusu kuyruktan çıkarılır. | | | | |

Not: Bazı Given/When/Then değerleri kabul kriterlerinde genel olarak tanımlıdır (ör. "9 render'ı vardır", "yayın 2 saat sonrasına planlıdır"); kılavuzdaki adımlar bunları test moduyla üretir.

## 2. Senaryo özeti

| Senaryo | Pass/Fail | Hata (Bug ID / Issue) |
|---|---|---|
| UAT-01 İşletme kaydı, marka profili, sosyal hesap | | |
| UAT-02 Kampanya videosu | | |
| UAT-03 Kendi senaryosu ve yasaklı kelime | | |
| UAT-04 Elle yayın planlama | | |
| UAT-05 Seri kurma | | |
| UAT-06 Seri videosu üretim–onay–yayın | | |
| UAT-07 Seri videosu reddi | | |

Geçme oranı: ___ / ___ = ___ % · Açık kritik hata: ___

## 3. Karar ve onay

| Karar | ☐ Kabul ☐ Koşullu kabul ☐ Ret |
|---|---|
| Koşullar / gerekçe | |
| Değerlendirici onayı (ad, tarih) | |

## 4. Geliştirici ekibin yanıtı (geliştirici ekip doldurur)

| Geri bildirim / hata | Yanıt | Karar (düzeltildi / v1.2'ye ertelendi / değişiklik yok) | Commit / Issue |
|---|---|---|---|
| | | | |
