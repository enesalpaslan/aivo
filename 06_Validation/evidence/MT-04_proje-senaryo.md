# MT-04 — Proje, AI senaryo, elle senaryo ve düzenleme (kanıt)

- **Tarih:** 11.12.2026 · **Test eden:** Claude (yerleşik tarayıcı — Claude in Chrome bağlı değildi) · **Sonuç:** Geçti
- **Ortam:** geçici SQLite DB, `.env.example` DEMO değerleri + tek kullanımlık rastgele anahtarlar, `seed_demo.py`, backend 8000 + Vite 5173, mock adaptörler. Demo hesabı `elif@kahveci.test`; profili olmadığı için önce `/marka-profili`'ne yönlendirildi (FR-15b), profil "Moda Kahve" + yasaklı "ucuz" ile kaydedildi.

| Adım | Beklenen | Gözlenen |
|---|---|---|
| 1 | Yeni proje → "Taslak" | Konu "Filtre kahve nasıl demlenir?", Instagram Reels + TikTok (ipucu "15–90 saniye"), TR, Türkçe — kadın, Minimal, 45 → `/projeler/1`, rozet "Taslak", bilgiler doğru |
| 2 | Dil EN → yalnızca EN sesler | Ses listesi: "Seçin…, İngilizce — kadın, İngilizce — erkek" |
| 3 | AI senaryo → başlık + 3–8 sahne, "Senaryo hazır" | Başlık (28/100) + 4 sahne (45 sn → 4–5 sahne, K-21), rozet "Senaryo hazır", düğme "AI ile yeniden üret" |
| 4 | Sahneye "ucuz" → hata, senaryo değişmez | Sahne 2 anlatımına " ucuz" eklendi → "Metin, marka profilinde yasaklanan bir kelime içeriyor." + "Yasaklı kelime: “ucuz”"; API'deki sahne 2 metni değişmemiş, durum SCRIPT_READY |
| 5 | Ekle / sil / sırala → kaydet → yenile, kalıcı | Sahne 3 yukarı, sahne 4 silindi, yeni sahne eklendi → "Senaryo kaydedildi."; yenilemede sıra 1, 3, 2, yeni sahne |
| 6 | İkinci projede 4 paragraf → 4 sahne | Proje 2 (YouTube Shorts, 30 sn); 4 paragraf (biri yalnızca boşluk içeren satırla, biri ardışık 3 boş satırla ayrılmış) → sayaç "4 paragraf", kayıt sonrası 4 sahne, "Senaryo hazır" |
| 7 | Durum filtresi | 3 proje; "Senaryo hazır" → 2 proje, "Taslak" → 1 proje |

Tarayıcı konsolunda yalnızca adım 4'teki beklenen 400 (BRAND_WORD_VIOLATION) yanıtı var. Sekme kapatıldı, sunucular durduruldu, geçici DB silindi.
