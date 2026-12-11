# MT-15 — Uçtan uca: "Elif'in Kahvecisi"nin bir haftası

- **Tarih:** 11.12.2026 · **Test eden:** Claude (yerleşik tarayıcı; yönetici ikinci kökende `http://[::1]:5173`) · **Sonuç:** Geçti
- **Ortam:** `TEST_MODE=true`, sıfır geçici veritabanı, `.env.example` + tek kullanımlık anahtarlar. Yeni test hesabı `elif.hafta@kahveci.test` (parolası test sırasında üretildi, kaydedilmedi). Test saati yönetici olarak `POST /api/test/clock/advance` ile ilerletildi (saat panelinin kendisi MT-09'da arayüzden denendi).

| Adım | Gözlenen |
|---|---|
| 1 | `/kayit` → hesap açıldı → marka profili ekranına yönlendi; "Elif'in Kahvecisi", Yiyecek-İçecek, Samimi, CTA "Siparişler için profildeki linke tıklayın", yasaklı kelime "ucuz" → "Marka profili kaydedildi." |
| 2 | Instagram Reels ve TikTok sandbox "İzin ver" → ikisi de "Aktif" (yetki bitişi 09.02.2027). |
| 3 | Formdan "Demleme Salıları" (Sal + Cum 18:00, Instagram, Onayımı bekle) ve "Pazar Menüsü" (Paz 12:00, TikTok, Otomatik yayınla); 3'er konu. İlki aktifleşti; ikincisi "Planınızın aynı anda aktif seri sınırına ulaştınız." → yönetici ekranından "Pro'ya geçir" → aktifleşti. |
| 4 | Saat: Cmt 12:01 → Pazar videosu üretildi, doğrudan SCHEDULED; Paz 12:01 → PUBLISHED. Pzt 18:01 → Salı videosu PENDING_APPROVAL; onay ekranında (kalan 22 sa 58 dk) **Onayla** → Planlandı; Sal 18:01 → PUBLISHED. Per 18:01 → Cuma videosu PENDING_APPROVAL; **Reddet** (onay penceresi) → Reddedildi. Cum 18:01. |
| 5 | Yayınlar: 13.12 TikTok Yayınlandı, 15.12 Instagram Yayınlandı, 18.12 Instagram Reddedildi. Konular: V60 ve Tarçınlı sıcak çikolata PUBLISHED, "Soğuk demleme" REMOVED, diğerleri QUEUED. Çalıştırma geçmişi: haftanın 3 slotunun (Paz 12:00, Sal 18:00, Cum 18:00) her biri için kayıt var — 2'si yayınlandı, 1'i reddedildi; sessiz kayıp yok (SC-09). |
| 6 | Arka uç durduruldu ve aynı veritabanı + anahtarlarla yeniden başlatıldı: 16 tablonun hepsi satır satır aynı (önce/sonra SHA-256 karşılaştırması, değişen tablo 0); arayüzde 3 yayın ve 2 "Aktif" hesap görünüyor. |

Gözlem (hata değil): Konu alanı 500 karakterlik çok satırlı metin kutusudur; Enter yeni satır ekler, konu "Konu ekle" düğmesiyle eklenir (standart textarea davranışı).

Not: Yeniden başlatmada test saati gerçek saate döner (test modu `FakeClock` her açılışta şimdiki zamandan başlar); kayıtlı veriler etkilenmez.
