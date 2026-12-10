# MT-05 — Video üretimi ve oynatma (kanıt)

- **Tarih:** 11.12.2026 · **Test eden:** Claude (yerleşik tarayıcı — Claude in Chrome bağlı değildi) · **Sonuç:** Geçti
- **Ortam:** geçici SQLite DB, `.env.example` DEMO değerleri + tek kullanımlık rastgele anahtarlar, `seed_demo.py`, backend 8000 (arka plan worker açık) + Vite 5173, mock TTS/görsel + gerçek FFmpeg. Hazırlık (API ile, test kapsamı dışında): demo hesabına "Moda Kahve" profili (CTA "Moda Kahve: profildeki linkten sipariş verin"), MT-04'teki proje ("Filtre kahve nasıl demlenir?", 45 sn) ve AI senaryosu (4 sahne).

| Adım | Beklenen | Gözlenen |
|---|---|---|
| 1 | "Videoyu oluştur" → oluşturuluyor → hazır | Panel başta "Bu ayki video kotası: 0/10". Tıklayınca rozet "Video hazırlanıyor" + "Video hazırlanıyor… sayfa kendiliğinden güncellenir."; ~9 sn içinde sayfa yenilenmeden "Video hazır", "Süre: 45,2 sn" |
| 2 | Dikey video, sahneler, altyazı, son sahnede CTA | Oynatıcı 1080×1920, süre 45,2 sn, hata yok. 0:02'de sahne 1 görseli + altta altyazı kutusu; 0:44'te sahne 4 + üstte turuncu CTA kutusu "Moda Kahve: profildeki linkten sipariş verin" + altyazı. Ses mock (sessiz) — beklenen |
| 3 | Kota 1 artar | 0/10 → 1/10 |
| 4 | İndir → oynuyor | "Videoyu indir" bağlantısı `download="aivo_proje_1.mp4"`, blob 455.830 bayt `video/mp4`. Tarayıcıdan dosya indirme izin gerektirdiği için aynı dosya API'den (`GET /api/projects/1/video`, `attachment; filename="aivo_proje_1.mp4"`, 455.830 bayt) alındı; ffprobe: H.264 1080×1920 30 fps + AAC, 45,2 sn; `ffmpeg -f null` ile baştan sona hatasız çözümlendi |
| 5 | Senaryo düzenle → "Senaryo hazır", eski video gösterilmez | Başlık "Filtre kahve rehberi" yapılıp kaydedildi → "Senaryo kaydedildi.", rozet "Senaryo hazır", oynatıcı/süre kalktı, "Videoyu oluştur" geri geldi; kota 1/10 kaldı |
| 6 | Kota 10/10 → "kotanız doldu" | Geçici DB'ye 9 başarılı render işi eklendi → yenilemede "Bu ayki video kotası: 10/10", "Bu ayki video üretim kotanız doldu.", buton pasif; doğrudan istek 409 `QUOTA_EXCEEDED` |

Konsol: yalnızca giriş öncesi 401 (`/api/auth/me`, beklenen) ve 6. adımda bilerek atılan 409. Not: MANUAL_TESTS'teki "Oluşturuluyor/Hazır" ifadeleri uygulamada "Video hazırlanıyor/Video hazır" etiketleridir (aynı durumlar). Sekme kapatıldı, sunucular durduruldu, geçici DB ve medya silindi.
