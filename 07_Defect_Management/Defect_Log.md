# AIVO — Hata Kaydı (Defect Log)

Manuel testte (🧪 MT), UAT'de veya otomatik kontrollerde bulunan ve bulunduğu görevde hemen düzeltilmeyen her hata buraya yazılır (`CLAUDE.md` §6.1).

**Önem:** Kritik (uygulama/veri kaybı, güvenlik) · Yüksek (Must gereksinim karşılanmıyor) · Orta (Should gereksinim veya geçici çözümü olan hata) · Düşük (görsel/metin)
**Durum:** Açık → Düzeltildi (commit) → Doğrulandı (test/MT tekrarı) · Kapatıldı-Geçersiz

| ID | Tarih | Bulan | Kaynak | Gereksinim | Önem | Açıklama | Yeniden üretme | Durum | Düzelten commit / test |
|---|---|---|---|---|---|---|---|---|---|
| D-001 | 10.12.2026 | Claude (Chrome) | MT-02 | FR-01, FR-03 | Orta | Tarayıcıda geçersiz (süresi dolmuş/başka veritabanından kalmış) bir oturum belirteci varken herkese açık `/kayit` sayfası açılınca `/api/auth/me` 401 döner ve genel 401 işleyicisi kullanıcıyı `/giris`'e atar; kayıt ekranına ulaşılamaz (belirteç silindiği için ikinci denemede açılır). | 1) Giriş yap. 2) Oturumu sunucuda geçersiz kıl (ör. veritabanını sıfırla). 3) Aynı tarayıcıda http://localhost:5173/kayit aç → /giris açılır. | Doğrulandı | `f69b8e7` · `auth.test.tsx` "D-001" · MT-02 2. deneme |
| D-002 | 11.12.2026 | Claude (yerleşik tarayıcı) | MT-06 | FR-09 | Düşük | Açıklama başarıyla kaydedildiğinde "Açıklama kaydedildi." onay mesajı görünmüyor: kayıt yanıtı proje önbelleğini güncelleyince düzenleyici formu yeni içerikle yeniden oluşturuluyor ve mesaj durumu kayboluyor. Kayıt kendisi doğru ve kalıcı. | 1) Videosu/senaryosu hazır projede "Açıklama ve hashtag'ler" paneline geçerli açıklama yaz. 2) "Açıklamayı kaydet" → mesaj çıkmaz (yenileyince kayıt görünür). | Doğrulandı | `ad216db` · `captions.test.tsx` "D-002" · MT-06 2. deneme |
| D-003 | 11.12.2026 | Claude (yerleşik tarayıcı) | MT-07 | FR-04, NFR-03c, UC-01 | Yüksek | Sunucu erişim logu (`uvicorn.access` → `logs/app.log`) OAuth geri dönüş isteğinin sorgu dizesindeki yetkilendirme `code` ve `state` değerlerini açık yazıyordu; maskeleme yalnızca `*_token`/parola gibi anahtarları kapsıyordu. UC-01 "kod loglanmaz". | 1) Sosyal hesap bağla (sandbox, İzin ver). 2) `logs/app.log`'da `GET /api/social-accounts/callback?code=sbx.…&state=…` satırı görünür. | Doğrulandı | `f7e9991` · `test_logging.py` "d003" · MT-07 2. deneme |
