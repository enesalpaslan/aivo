# MT-12 — Onaylama, reddetme, süre dolumu

- **Tarih:** 11.12.2026 · **Test eden:** Claude (yerleşik tarayıcı) · **Sonuç:** Geçti
- **Ortam:** `TEST_MODE=true`, geçici veritabanı, `.env.example` + tek kullanımlık anahtarlar; demo hesaplar `elif@kahveci.test`, `admin@aivo.test`.
- **Hazırlık:** Marka profili (API), Instagram Reels sandbox hesabı (tarayıcıda "İzin ver"), seri "Demleme ipuçları" (Sal, Cum 18:00, Onayımı bekle) + 3 konu (API), ilk video `run-next` ile (MT-11'deki akış).

| Adım | Gözlenen |
|---|---|
| 1 | Onay bekleyenler: 11.12.2026 18:00, @aivo_demo, metin, "3 sa 19 dk", İncele → video yüklendi (1080×1920), senaryo başlığı + 3 sahne, yayın metni, "Onay için kalan süre 3 sa 19 dk (son: 11.12.2026 17:00)". |
| 2 | Onayla → rozet "Planlandı", düğmeler kalktı; Yayınlar listesinde "Planlandı" + Yeniden zamanla/İptal et. (Pano "yaklaşan yayınlar" T14.2'de.) |
| 3 | "Sonraki slotu şimdi üret" → 15.12 "Soğuk demleme" Tamamlandı/Onay bekliyor → Reddet → uygulama içi pencere ("…kuyruğundan kaldırılır…") → Reddet → "Reddedildi"; kuyrukta konu yok (REMOVED). |
| 4 | Yeni video 18.12 18:00 "Türk kahvesi köpüğü…". Saat (yönetici, test modu) slot − 61 dk'ya alındı, yeniden giriş, onay sayfası açık ("1 dk"); saat +2 dk (slot − 59 dk) → Onayla → "Bu videonun onay süresi doldu." Sayfa ~30 sn içinde kendiliğinden "Süresi doldu" + "artık onay beklemiyor". DB: yayın 3 EXPIRED, POST_EXPIRED bildirimi (14:00:26, ilerletmeyle aynı tick); konu QUEUED ve kuyruğun başında (seri sayfasında tek ve ilk konu). |

Ek gözlem: saat ilerleyince 2. adımda onaylanan yayın 11.12 18:00'de yayınlandı (POST_PUBLISHED), konusu PUBLISHED oldu (SRS 5.6).

Uygulama notu: Saat tek seferde slot − 59 dk'ya alınırsa zamanlayıcı aynı anda süreyi doldurur ve sayfa yenilenince düğme gizlenir; hata mesajını görmek için iki adımda ilerletildi (sayfa eski verideyken tıklama). Ayrıca 60 dk'dan uzun saat ilerletmesi oturumu sonlandırdığı için yeniden giriş yapıldı (FR-02, beklenen).

Konsol: yalnızca beklenen 401/403/409.
