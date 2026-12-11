# MT-08 — Yayın planlama kuralları, iptal ve yeniden zamanlama — kanıt

- **Tarih:** 11.12.2026 · **Test eden:** Claude (yerleşik tarayıcı; Chrome eklentisi bağlı değil) · **Sonuç:** Geçti
- **Ortam:** `localhost:5173` (Vite) + `localhost:8000` (uvicorn), geçici SQLite, `.env.example` + tek kullanımlık anahtarlar, `seed_demo.py`.
- **Hazırlık (API ile, MT kapsamı dışı):** marka profili; proje "Filtre kahve nasıl demlenir?" (hedef Instagram Reels + TikTok, 30 sn) → senaryo → açıklama önerisi → render → RENDERED, 30,0 sn. Tarayıcıda sandbox izin sayfasıyla Instagram Reels ve YouTube Shorts hesapları bağlandı (@aivo_demo).
- Sunucu saati gerçek saat (İstanbul ~05:38).

| Adım | Beklenen | Gözlenen |
|---|---|---|
| 1 | 1 saat sonrasına planla → planlandı, listede görünür | Hesap seçilince kayıtlı Instagram açıklaması + hashtag'ler forma doldu. 06:38 → "Yayın planlandı: Instagram Reels @aivo_demo, 11.12.2026 06:38." `/yayinlar`'da "Planlandı". |
| 2 | 10 dk sonrası → pencere hatası | 05:48 → zaman alanının altında "Yayın zamanı izin verilen aralığın dışında." + sabit ipucu "En erken 15 dakika, en geç 30 gün sonrası seçilebilir (İstanbul saati)." Kayıt oluşmadı. |
| 3 | +30 dk çakışma, tam +60 dk kabul | 07:08 → "Bu hesapta 60 dakika içinde başka bir yayın var." · 07:38 → planlandı. Listede 2 yayın. |
| 4 | Hedeflenmeyen platform hesabı listede yok | Hesap listesinde yalnızca "Instagram Reels — @aivo_demo"; bağlı YouTube Shorts hesabı yok. |
| 5 | Yeniden zamanla → yeni saat; iptal → "İptal edildi" | 06:38 yayını formda ön dolu geldi, 09:38'e taşındı → "Yayın yeni zamana taşındı: 11.12.2026 09:38", liste yeniden sıralandı. Onay penceresi ("Yayın iptal edilsin mi?", hesap+zaman, "geri alınamaz") → "Yayın iptal edildi.", durum "İptal edildi", işlem düğmeleri kalktı. |
| 6 | Aktif yayınlı projede senaryo düzenleme reddedilir | Başlık değiştirilip kaydedildi → "Projenin planlı veya süren yayınları var." Proje RENDERED, başlık ve video (30,0 sn) değişmedi (API). |

**API doğrulaması:** `GET /api/posts` → #1 CANCELLED `2026-12-11T06:38:00Z` (= 09:38 İstanbul), #2 SCHEDULED `04:38:00Z` (= 07:38). Konsolda yalnızca 2. ve 3. adımdaki beklenen 400/409 yanıt kayıtları.

**Ek bulgu:** AC-05.4 "kullanıcıya önce yayını iptal etmesi gerektiği belirtilir" diyor; 6. adımda yalnızca SRS 6.5 mesajı vardı → **D-004** (Düşük), aynı oturumda düzeltildi (ScriptEditor yönlendirme metni + Yayınlar bağlantısı, regresyon testi). MT-08 adımlarının beklenenleri karşılandığından MT tekrarlanmadı; D-004'ün tarayıcıda doğrulanması sonraki tarayıcı testine bırakıldı (GELISTIRME §2).

Temizlik: sekme kapatıldı, sunucular durduruldu, geçici klasör silindi.
