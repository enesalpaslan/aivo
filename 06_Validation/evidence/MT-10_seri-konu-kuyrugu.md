# MT-10 — Seri, konu kuyruğu, AI önerisi

- **Tarih:** 11.12.2026
- **Test eden:** Claude (yerleşik tarayıcı; Chrome eklentisi bağlı değil)
- **Ortam:** `TEST_MODE=true`, geçici SQLite (scratch), `.env.example` değerleri + rastgele tek seferlik anahtarlar, mock/sandbox adaptörler. Demo hesap: `elif@kahveci.test` (işletme, **Free** plan).
- **Hazırlık:** marka profili (API). Instagram Reels hesabı tarayıcıda sandbox izin sayfasıyla bağlandı (@aivo_demo).
- **Sonuç:** **Geçti**

| Adım | Beklenen | Gözlenen |
|---|---|---|
| 1 | Seri "Duraklatıldı" olarak oluşur | Formda ad "Demleme ipuçları", içerik başlığı "Kahve demleme ipuçları", Instagram Reels — @aivo_demo, Salı + Cuma, saat 18:00 (varsayılan), onay modu varsayılan "Onayımı bekle" (MANUAL_APPROVAL), Türkçe kadın ses, Minimal, 30 sn → `/seriler/1`: "Duraklatıldı", takvim "Sal, Cum · 18:00". |
| 2 | Boş kuyrukta aktifleştir → kuyruk boş | "Serinin konu kuyruğu boş." |
| 3 | 3 konu; farklı harf büyüklüğüyle tekrar → reddedilir | 3 konu eklendi (3/100). "v60 İLE FİLTRE KAHVE DEMLEME" → "Bu konu seride zaten var." İlk konu eklenince adım 2'deki uyarı kalktı. |
| 4 | 5 öneri; 2'si seçilir, diğerleri eklenmez | "Konu öner" → 5 öneri. 1. ve 3. öneri "Kuyruğa ekle" → "Eklendi"; kuyruk 5/100, kalan 3 öneri kuyrukta yok. |
| 5 | Sıra değişir, biri silinir | "Soğuk demleme" yukarı taşındı, "French press" silindi → sıra: V60, Soğuk demleme, 2 öneri. API'den (`GET /topics`) aynı sıra (1–4) doğrulandı. |
| 6 | Aktifleştir → Aktif; Free'de ikinci seri → limit | Seri 1 → "Aktif". İkinci seri ("Kış menüsü", 1 konu; API ile kuruldu, form adım 1'de denendi) "Aktifleştir" → "Planınızın aynı anda aktif seri sınırına ulaştınız." |
| 7 | Aktif seri düzenlenemez → önce duraklatın | Detayda "Ayarları düzenle" yok, "Ayarları değiştirmek için önce seriyi duraklatın." yazıyor. `/seriler/1/duzenle` doğrudan açılıp kaydedilince "Seri şu anki durumunda bu işleme uygun değil." çıktı → iyileştirme yapıldı: aktif seride düzenleme sayfası artık formu göstermeden "Ayarları değiştirmek için önce seriyi duraklatın." yazıyor (yeniden açılıp doğrulandı). |

**Notlar:**
- Mesaj metinleri SRS 6.5 kataloğundaki Türkçe karşılıklardır; MT metnindeki "Bu konu zaten kuyrukta" / "Seri limitine ulaştınız" ifadeleri aynı hata kodlarının (TOPIC_DUPLICATE, SERIES_LIMIT_EXCEEDED) kısaltılmış yazımıdır.
- Konsolda yalnızca beklenen HTTP hataları (girişten önceki 401, kural reddi 409'ları) var; JS hatası yok.
