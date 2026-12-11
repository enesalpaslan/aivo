# MT-11 — Serinin kendi kendine video üretmesi (test modu)

- **Tarih:** 11.12.2026 · **Test eden:** Claude (yerleşik tarayıcı) · **Sonuç:** Geçti
- **Ortam:** `TEST_MODE=true`, geçici (scratch) veritabanı, `.env.example` + tek kullanımlık anahtarlar, demo hesap `elif@kahveci.test`.
- **Hazırlık:** Marka profili (Samimi, CTA "Hemen uğrayın", yasaklı "ucuz") API ile; Instagram Reels sandbox hesabı tarayıcıda "İzin ver" ile bağlandı; seri "Demleme ipuçları" (Sal, Cum 18:00, Onayımı bekle) + 2 konu API ile kurulup aktifleştirildi (MT-10'da arayüzden denenmiş akış).
- **Hazırlık düzeltmesi:** Adım 4'ün beklediği APPROVAL_REQUIRED bildirimi henüz yoktu (T13.2'ye bırakılmıştı); test öncesi eklendi (commit a672950, K-53 madde 7).

| Adım | Gözlenen |
|---|---|
| 1 | "Sonraki slotu şimdi üret" → "11.12.2026 18:00 slotu için çalıştırma: üretim başladı." |
| 2 | Geçmişte yeni satır: konu "V60 ile filtre kahve demleme" (kuyruğun ilki), "Üretiliyor" → ~18 sn içinde sayfa yenilenmeden "Tamamlandı"; "Proje" ve "Onay bekliyor" bağlantıları. |
| 3 | Proje "Video hazır", 1080×1920, 30,0 sn, kota 1/10. Senaryo mock metin + sahnelerde işletme adı (v1.0 mock LLM, beklenen); son karede CTA "Hemen uğrayın" görüldü (ffmpeg ile son kare). |
| 4 | API: yayın #1 PENDING_APPROVAL, 11.12.2026 18:00, metin + 3 hashtag. Bildirimler (DB; bildirim ekranı Faz 14): RENDER_SUCCEEDED, APPROVAL_REQUIRED (yayın 1). Konu IN_PROGRESS, kuyrukta değil (kuyruk 1/100). |
| 5 | Son QUEUED konu arayüzden silindi → "Sonraki slotu şimdi üret" → 15.12.2026 18:00 "Atlandı — Serinin konu kuyruğu boş."; seri "Duraklatıldı", "Sistem tarafından duraklatıldı: Konu kuyruğu boşaldı."; SERIES_PAUSED_BY_SYSTEM bildirimi (DB). |
| 6 | Yeni konu eklendi → seri "Duraklatıldı" kaldı; "Aktifleştir" ile elle "Aktif" oldu. |

Konsol: yalnızca beklenen 401/403 (test modu algılaması `/api/test/clock` → 403). Bildirimlerin arayüzde görünmesi MT-13'te denenecek.
