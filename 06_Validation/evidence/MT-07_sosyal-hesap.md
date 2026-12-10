# MT-07 — Sosyal hesap bağlama (sandbox) ve kaldırma (kanıt)

- **Tarih:** 11.12.2026 · **Test eden:** Claude (yerleşik tarayıcı — Claude in Chrome bağlı değildi)
- **Ortam:** geçici SQLite DB, `.env.example` DEMO değerleri + tek kullanımlık rastgele anahtarlar, `seed_demo.py`, backend 8000 + Vite 5173, sandbox platform adaptörü. Demo hesabı `elif@kahveci.test`.

## 1. deneme — Kaldı (D-003)

Ekrandaki 6 adımın hepsi beklendiği gibi çalıştı. Test sonrası NFR-03 incelemesinde veritabanındaki belirteç şifreliydi (`v1:` önekli, düz `sbx-tok.` yok) ancak **`logs/app.log` erişim satırlarında OAuth geri dönüşünün `code` ve `state` değerleri açık yazılıydı** (3 satır) → `D-003` (Yüksek; UC-01 "kod loglanmaz"). Düzeltme `f7e9991` (T8.F1): URL sorgusundaki `code`/`state` maskelenir; regresyon testi `test_logging.py` "d003".

## 2. deneme — Geçti

Yeni veritabanı, sunucu düzeltmeyle yeniden başlatıldı.

| Adım | Beklenen | Gözlenen |
|---|---|---|
| 1 | Instagram "Bağla" → sahte onay sayfası → "İzin ver" | "Instagram Reels bağla" → "Instagram Reels — Sandbox izin" sayfası (`/api/sandbox/oauth/authorize?platform=INSTAGRAM_REELS&state=…&redirect_uri=/sosyal-hesaplar/geri-donus`); sahte hesap adı `modakahve`, "İzin ver" |
| 2 | AIVO'ya dönülür; hesap ACTIVE | `/sosyal-hesaplar`'a dönüldü, "Hesap bağlandı: @modakahve"; listede "Instagram Reels · @modakahve · Aktif · 09.02.2027" (60 gün) |
| 3 | Aynı hesabı tekrar bağla → "zaten bağlı" | Aynı ad ile izin → geri dönüş sayfasında "Bu sosyal medya hesabı zaten bağlı." (409 `ACCOUNT_ALREADY_CONNECTED`); listede yine tek kayıt |
| 4 | TikTok hesabı da bağla | `@modakahve_tt` → "Hesap bağlandı"; listede TikTok (üstte, en yeni) + Instagram, ikisi Aktif |
| 5 | "Reddet" → hesap eklenmez, anlaşılır mesaj | YouTube Shorts izin sayfasında "Reddet" → "Bağlantı iptal edildi." + "Sosyal hesaplara dön"; API listesinde yine 2 hesap (TIKTOK, INSTAGRAM_REELS) |
| 6 | Hesabı onay penceresiyle kaldır → listeden kalkar | "Kaldır" → uygulama içi pencere "Hesap bağlantısı kaldırılsın mı?" (yayın iptali/seri duraklatma uyarısıyla) → "Bağlantıyı kaldır" → "Hesap bağlantısı kaldırıldı: Instagram Reels @modakahve"; yenilemede yalnızca TikTok |

**NFR-03 kontrolleri:** API yanıt alanları `id, platform, handle, status, token_expires_at, created_at` (belirteç yok). DB: `token_encrypted` `v1:` önekli, düz belirteç 0. Log: `sbx-tok`/`sbx.ey…` eşleşmesi 0; erişim satırları `callback?code=***&state=***`.

Konsol: giriş öncesi 401 ve 3. adımın beklenen 409'u. Sekme kapatıldı, sunucular durduruldu, geçici DB/log/medya silindi.
