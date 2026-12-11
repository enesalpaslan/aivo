# MT-09 — Otomatik yayınlama ve yeniden deneme (test modu)

- **Tarih:** 11.12.2026
- **Test eden:** Claude (yerleşik tarayıcı; Chrome eklentisi bağlı değil)
- **Ortam:** `TEST_MODE=true`, geçici SQLite (scratch), `.env.example` değerleri + rastgele tek seferlik anahtarlar, sandbox adaptörler. Demo hesaplar: `elif@kahveci.test` (işletme), `admin@aivo.test` (yönetici).
- **Hazırlık (API):** marka profili, 3 proje (senaryo + render → "Video hazır"). TikTok hesabı tarayıcıda sandbox izin sayfasıyla bağlandı (@aivo_demo).
- **Sonuç:** **Geçti**

| Adım | Beklenen | Gözlenen |
|---|---|---|
| 1 | Yayın planlanır | Uygulama saati 06:14; proje 1'de TikTok @aivo_demo, 06:34 → "Yayın planlandı: TikTok @aivo_demo, 11.12.2026 06:34." (İlk denemede açıklama boştu → "Açıklama veya hashtag'ler platform kurallarına uymuyor." — projede kayıtlı açıklama yoktu; açıklama yazılınca kabul edildi.) |
| 2 | Yönetici "Saati ileri al" 25 dk | Yönetici ekranında Dakika=25 → "Uygulama saati: 11.12.2026 06:39 (İstanbul)". |
| 3 | ≤ 1 dk içinde "Yayınlandı"; detayda sahte bağlantı + 1 deneme; bildirim | Listede "Yayınlandı"; ayrıntıda "Deneme sayısı 1 / 4", "Platformdaki gönderi https://sandbox.aivo.test/tiktok/sbx-000001", deneme 1 = 06:39 Başarılı. Bildirim: DB'de `POST_PUBLISHED` (related_id=1) — bildirim ekranı Faz 14'te (T14.2), bu yüzden veritabanından doğrulandı. |
| 4 | 2 × 503 → yeniden deneme, 3. denemede yayın | `POST /api/test/faults/publish {"next":["server_error","server_error"]}` (K-45). Proje 2, 07:40 (aynı hesaba 60 dk kuralı nedeniyle). Saat +61 dk → "Yeniden denenecek", 1/4, sonraki deneme 07:41, deneme 1 "Geçici hata — Platform sunucu hatası (5xx)". +1 dk → sayfa kendiliğinden yenilendi: 2/4, sonraki 07:46. +5 dk → "Yayınlandı", 3/4, deneme 3 Başarılı, bağlantı sbx-000002. |
| 5 | Kalıcı hata → "Başarısız", bildirim | `{"next":["permanent"]}`; proje 3, 08:50; saat +64 dk → "Başarısız", deneme 1 "Kalıcı hata — Platform isteği reddetti (4xx)"; DB'de `POST_FAILED` (related_id=3). Listede 3 yayın: Başarısız, Yayınlandı, Yayınlandı. |

**Ek doğrulama — D-004:** Proje 1'de aktif yayın varken "Senaryoyu kaydet" → uyarı "Projenin planlı veya süren yayınları var. Düzenlemek için önce bu projenin yayınlarını iptal edin:" + "Yayınlar" bağlantısı. D-004 → Doğrulandı.

**Notlar:**
- Adım 4–5'teki saat ilerletmeleri, adım 2'de arayüzü denenen aynı yönetici uç noktasıyla (`POST /api/test/clock/advance`) API'den yapıldı (oturum değiştirmeden).
- Saat 1 saatten fazla ilerletilince oturumlar (uygulama saatine göre 1 saat) doldu ve yeniden giriş gerekti — beklenen davranış (NFR-03/oturum süresi Clock üzerinden); hata değil, §2'ye UAT notu yazıldı.
- Konsol hataları yalnızca beklenen yanıtlar: 401 (oturum süresi doldu), 400 (boş açıklama), 409 (D-004 denemesi).
- Ortam sonunda sekme kapatıldı, sunucular durduruldu, geçici veritabanı silindi.
