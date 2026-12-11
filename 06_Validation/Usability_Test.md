# AIVO — Kullanılabilirlik Testi (NFR-07, SC-01)

| Alan | Değer |
|---|---|
| Gereksinim | SRS NFR-07 (Should); Project Vision SC-01 |
| Hazırlık | T17.4 (bu belge) · Yürütme: T17.5 `[KULLANICI]` (ekip, gerçek katılımcılarla) |
| Kabul ölçütü | (a) Tüm görev denemelerinin **≥ %80'i yardımsız** tamamlanır. (b) **G1 + G2** toplam süresinin (render bekleme hariç) **ortancası ≤ 7 dk**. Görev başına hata sayısı ve katılımcı geri bildirimi kaydedilir. |

Bu belgenin 1–5. bölümleri testi yürütecek ekip (moderatör + gözlemci) içindir; **6. bölümdeki görev kartları katılımcıya verilir**; 7–9. bölümler oturum sırasında ve sonrasında doldurulur.

## 1. Katılımcılar

- **En az 3 kişi** (öneri: 5 — tek bir aykırı sonuç ortancayı bozmasın).
- Geliştirici ekipte yer almayan ve AIVO'yu **ilk kez** kullanan kişiler. Hedef kullanıcıya yakın profil tercih edilir: küçük işletme sahibi/çalışanı veya sosyal medya hesabı yöneten biri.
- Katılımcı kodu kullanılır (K1, K2, …); ad, e-posta, telefon gibi kişisel veri **kaydedilmez**.
- Katılımcılar uygulamaya gerçek e-posta veya parolalarını girmez; 6. bölümdeki kartta verilen kurgusal bilgileri kullanır.

## 2. Ortam ve hazırlık (moderatör, her oturumdan önce)

1. Depoyu güncelle: `git pull`.
2. Uygulamayı başlat (test modu gerekmez): `tools/dev.sh`. Aynı veritabanı tüm oturumlarda kullanılabilir; her katılımcı **kendi koduyla** ayrı bir hesap açar (ör. K1 → `k1@kafe.test`), böylece diğer katılımcıların verisini görmez. Aynı e-posta ikinci kez kaydedilemez (FR-01).
3. Tarayıcıda `http://localhost:5173` adresini aç, çıkış yapılmış olduğundan emin ol; tarayıcı geçmişini/otomatik doldurmayı temizle.
4. **G3 ön koşulu:** seri oluşturmak için bağlı bir sosyal hesap gerekir (FR-16). Bu adım NFR-07'nin görevlerinden biri değildir; G2 bittikten sonra moderatör, katılımcıya "Sosyal hesaplar → Instagram Reels bağla → İzin ver" adımlarını **söyleyerek yaptırır** (süre ve yardım sayılmaz). Bu, 8. bölümde not edilir.
5. Kronometre (telefon yeterli) ve bu belgenin 7. bölümündeki gözlem formu hazır olsun.
6. Ekran kaydı yapılacaksa katılımcıdan sözlü izin alınır ve kayıt yalnızca ekip içinde kullanılır.

## 3. Moderatör konuşma metni

> "Bugün yeni bir web uygulamasını deniyoruz; sizi değil uygulamayı test ediyoruz, yanlış yapacağınız bir şey yok. Size üç görev kartı vereceğim. Lütfen her görevi kendiniz, uygulamadaki yönlendirmelere bakarak yapmaya çalışın ve düşündüklerinizi yüksek sesle söyleyin. Takılırsanız bana sorabilirsiniz, ama önce biraz denemenizi rica ediyorum. Görev bitince 'bitti' demeniz yeterli. Kartlardaki işletme bilgileri kurgusaldır; kendi bilgilerinizi girmeyin."

**Yardım kuralı:** Katılımcı 60 saniye ilerleyemezse veya açıkça yardım isterse moderatör **en küçük ipucunu** verir ("Üst menüye bakabilirsiniz") ve bunu yardım olarak kaydeder. Görev, katılımcı yardım almadan bitirirse "yardımsız tamamlandı" sayılır. 10 dakikayı aşan veya katılımcının bıraktığı görev "tamamlanamadı" sayılır.

## 4. Süre ölçümü kuralları

| Görev | Başlangıç | Bitiş | Hariç tutulan |
|---|---|---|---|
| G1 | Katılımcı kartı okuyup "başladım" dediğinde (açık sayfa: giriş ekranı) | "Marka profili kaydedildi." mesajı görüldüğünde | — |
| G2 | Kart okunup "başladım" dendiğinde (açık sayfa: pano) | "Videoyu oluştur" düğmesine basıldığında (render başlar) | Senaryo üretme beklemesi dâhildir; **render beklemesi hariç** (bitiş render başlangıcıdır) |
| G3 | Kart okunup "başladım" dendiğinde (hesap 2. bölüm 4. adımda bağlandıktan sonra) | Seri durumu "Aktif" görüldüğünde | — |

Kronometre süreyi dakika:saniye olarak tutar; sonuç tablosuna saniye cinsinden yazılır.

## 5. "Hata" tanımı

Görev sırasında hedefe götürmeyen her eylem bir hata sayılır: yanlış menüye/sayfaya gitmek ve geri dönmek, form doğrulama hatası almak (ör. kısa konu metni), yanlış düğmeye basmak, aynı adımı gereksiz yere tekrarlamak. Uygulamanın kendi hatası (çökme, beklenmeyen mesaj) ayrıca "sistem sorunu" olarak not edilir ve `07_Defect_Management/Defect_Log.md`'ye yazılır.

## 6. Görev kartları (katılımcıya verilir)

> Her kart ayrı bir kâğıda yazdırılır veya ekranda ayrı ayrı gösterilir.

---

**Kart G1 — Hesap ve marka profili**

Bir kafe işletiyorsunuz ve sosyal medya videolarınızı AIVO ile hazırlamak istiyorsunuz.

1. Uygulamaya kayıt olun:
   - E-posta: `k1@kafe.test` (moderatörün söylediği numarayla: k2, k3 …)
   - Parola: `Kahve2026Test`
2. İşletmenizi tanıtan marka profilini oluşturun:
   - İşletme adı: **Köşe Kahvecisi**
   - Sektör: **Yiyecek-İçecek**
   - Hedef kitle: **Mahalledeki öğrenciler ve çalışanlar**
   - Ton: **Samimi**
   - Videoların sonunda gösterilecek çağrı: **Bizi ziyaret edin**
   - Videolarda asla geçmemesi gereken kelime: **ucuz**

"Bitti" demeden önce profilin kaydedildiğini görün.

---

**Kart G2 — İlk video**

Kafeniz için kısa bir tanıtım videosu hazırlayın:

1. Yeni bir video projesi oluşturun:
   - Konu: **Sabah kahvesi ile güne başlamanın 3 yolu**
   - Platform: **Instagram Reels**
   - Diğer ayarlar size kalmış.
2. Uygulamanın yapay zekâsına senaryoyu yazdırın.
3. Videonun üretimini başlatın.

Video üretimi başladığında "bitti" deyin (videonun bitmesini beklemenize gerek yok).

---

**Kart G3 — Düzenli içerik serisi**

Her hafta otomatik video üretilmesi için bir seri kurun:

1. Yeni bir seri oluşturun:
   - Seri adı: **Haftanın Kahvesi**
   - İçerik başlığı: **Farklı kahve çeşitlerini tanıtma**
   - Hesap: bağladığınız Instagram hesabı
   - Günler: **Salı ve Cuma**, saat **18:00**
   - Onay: videoları yayından önce siz onaylayın
2. Seriye şu **3 konuyu** ekleyin:
   - Filtre kahve nedir
   - Türk kahvesinin hikâyesi
   - Soğuk demleme kahve
3. Seriyi aktifleştirin.

Seri "Aktif" olduğunda "bitti" deyin.

---

## 7. Gözlem formu (her katılımcı için bir tane)

**Katılımcı kodu:** ____ · **Tarih:** ____ · **Moderatör:** ____ · **Gözlemci:** ____
**Profil (kısa):** işletme sahibi / çalışan / öğrenci / diğer: ____ · **Benzer araç kullandı mı?** evet / hayır

| Görev | Süre (sn) | Durum (Yardımsız / Yardımla / Tamamlanamadı) | Yardım sayısı | Hata sayısı | Gözlem (takıldığı yer, yorumlar) |
|---|---|---|---|---|---|
| G1 | | | | | |
| G2 | | | | | |
| G3 | | | | | |

**G3 ön koşulu (hesap bağlama, sayılmaz):** sorunsuz / zorlandı — not: ____

**Görev sonrası sorular (1 = çok zor … 5 = çok kolay):**

| Soru | Puan |
|---|---|
| G1 ne kadar kolaydı? | |
| G2 ne kadar kolaydı? | |
| G3 ne kadar kolaydı? | |
| Uygulamayı işiniz için kullanır mıydınız? (1 = hiç, 5 = kesinlikle) | |

**Açık uçlu:** En çok neyi beğendiniz? · En çok nerede zorlandınız? · Neyi değiştirirdiniz?

## 8. Sonuç tablosu (T17.5'te doldurulur)

| Katılımcı | G1 (sn) | G2 (sn) | **G1+G2 (sn)** | G1 durum | G2 durum | G3 durum | Toplam hata | Not |
|---|---|---|---|---|---|---|---|---|
| K1 | | | | | | | | |
| K2 | | | | | | | | |
| K3 | | | | | | | | |
| K4 (isteğe bağlı) | | | | | | | | |
| K5 (isteğe bağlı) | | | | | | | | |

**Hesaplama:**

- Yardımsız tamamlanma oranı = (durumu "Yardımsız" olan görev denemesi sayısı) ÷ (toplam görev denemesi sayısı = katılımcı × 3). **Hedef ≥ %80.**
- G1+G2 ortancası = G1+G2 sütununun ortanca değeri (3 katılımcıda ortadaki değer; çift sayıda ortadaki iki değerin ortalaması). **Hedef ≤ 420 sn (7 dk).** Tamamlanamayan G1 veya G2'si olan katılımcının süresi 10 dk (600 sn) sayılır.

| Ölçüt | Değer | Hedef | Sonuç |
|---|---|---|---|
| (a) Yardımsız tamamlanma oranı | | ≥ %80 | |
| (b) G1+G2 ortancası | | ≤ 420 sn | |
| **NFR-07 / SC-01** | | | |

## 9. Bulgular ve iyileştirmeler (T17.5'te doldurulur)

| # | Bulgu (kaç katılımcıda) | Görev | Önem | Öneri | Karar (hata kaydı / v1.1 / değişiklik yok) |
|---|---|---|---|---|---|
| 1 | | | | | |

Sonuçlar `05_Dynamic_Testing/Test_Report_v1.0.md` ve `08_Final_Assessment/Final_Report.md`'ye aktarılır; izlenebilirlik matrisinde NFR-07 "Bekliyor"dan çıkarılır (`tools/traceability/traceability.py` içindeki `PENDING` kaydı silinip `EVIDENCE`'a bu belge eklenir).
