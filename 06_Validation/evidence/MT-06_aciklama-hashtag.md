# MT-06 — Açıklama ve hashtag (kanıt)

- **Tarih:** 11.12.2026 · **Test eden:** Claude (yerleşik tarayıcı — Claude in Chrome bağlı değildi)
- **Ortam:** geçici SQLite DB, `.env.example` DEMO değerleri + tek kullanımlık rastgele anahtarlar, `seed_demo.py`, backend 8000 (worker açık) + Vite 5173, mock adaptörler. Hazırlık API ile: "Moda Kahve" profili (yasaklı "ucuz"), YouTube Shorts + TikTok hedefli, AI senaryolu ve render edilmiş (RENDERED) proje.

## 1. deneme — Kaldı (D-002)

Proje 1 ("Filtre kahve nasıl demlenir?"). Adım 1–4 geçti. Adım 5'te kayıt kalıcıydı (yenilemede metin ve hashtag'ler aynı) ama **"Açıklama kaydedildi." onay mesajı görünmedi** → `D-002` (Düşük). Düzeltme `ad216db` (T7.F1): mesaj durumu üst bileşende; regresyon testi `captions.test.tsx` "D-002".

## 2. deneme — Geçti

Yeni proje 2 ("Soğuk demleme kahve nasıl yapılır?", RENDERED).

| Adım | Beklenen | Gözlenen |
|---|---|---|
| 1 | "Öneri üret" → her sekmede açıklama + hashtag | YouTube Shorts: "Soğuk demleme kahve nasıl yapılır?" + `#ModaKahve #yiyecekicecek #shorts` (68/100, Hashtag 3/30); TikTok: aynı açıklama + `#tiktok` (68/2200) |
| 2 | YouTube'da 100 üstü → sayaç kırmızı, kayıt hatası | Metin uzatıldı → "Yayın metni: 112/100 karakter" kırmızı (rgb(214,69,69)); kaydet → "Açıklama ve hashtag'ler birlikte en fazla 100 karakter olabilir.", istek gitmedi. (1. denemede sunucu da 101 karakterlik doğrudan isteği 400 `CAPTION_INVALID` `fields.text` ile reddetti.) |
| 3 | `#Kahve #kahve` → hata | "“#kahve” birden fazla kez yazılmış." (1. denemede doğrudan istek 400 `CAPTION_INVALID` `fields.hashtags.1`) |
| 4 | Açıklamada "ucuz" → yasaklı kelime hatası | "Ucuza kahve keyfi…" → sunucu `BRAND_WORD_VIOLATION`: "Metin, marka profilinde yasaklanan bir kelime içeriyor." + "Yasaklı kelime: “Ucuza”" |
| 5 | Geçerli metin kaydet, yenile → kalıcı | "Evde soğuk demleme: 12 saatte pürüzsüz kahve" + `#kahve #soguKdemleme` → "Açıklama kaydedildi." (D-002 doğrulandı); yenilemede aynı metin/hashtag'ler, 65/100 |

Konsol: giriş öncesi 401 ve beklenen 400'ler (yasaklı kelime, bilerek atılan geçersiz istekler). Sekme kapatıldı, sunucular durduruldu, geçici DB/medya silindi.
