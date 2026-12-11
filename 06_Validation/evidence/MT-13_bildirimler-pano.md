# MT-13 — Bildirimler ve pano

- **Tarih:** 11.12.2026 · **Test eden:** Claude (yerleşik tarayıcı) · **Sonuç:** Geçti
- **Ortam:** `TEST_MODE=true`, MT-12'nin geçici veritabanı (onaylanan/yayınlanan, reddedilen, süresi dolan yayınlar ve bildirimleri).
- **Hazırlık (API):** kuyruğa 1 konu; `run-next` ile 22.12 videosu üretilip onaylandı (SCHEDULED), `run-next` ile 25.12 videosu (PENDING_APPROVAL). API'ye göre beklenen: okunmamış 10 / toplam 12 bildirim, kota 5/10, 5 proje, 1 aktif seri.

| Adım | Gözlenen |
|---|---|
| 1 | Üst menüde "Bildirimler" yanında kırmızı rozet "10" (erişilebilir ad "10 okunmamış bildirim"). |
| 2 | Bildirimler ekranı (Türkçe metinler, en yeni önce) → "Videonuz hazır." (proje 5) → `/projeler/5` "Chemex ile berrak kahve demleme" açıldı, rozet 9. Tekrar Bildirimler → "Onayınızı bekleyen yeni bir seri videosu var." → `/onay-bekleyenler/5` "Video onayı" açıldı, rozet 8. |
| 3 | Pano: "Bu ay 5 / 10 video (FREE)"; Onay bekleyen: "25.12.2026 18:00 — kalan 14 gün 2 sa 57 dk"; Yaklaşan: "22.12.2026 18:00 — Instagram Reels @aivo_demo"; Projeler: "Toplam 5 proje" + son 3; Seriler: "Demleme ipuçları — Aktif"; "Sunucu çalışıyor". Sayılar API ile aynı. |

Konsol: yalnızca önceki yüklemelerden kalan 401/403/409 ve sunucu yeniden başlatılırken oluşan bağlantı hataları.
