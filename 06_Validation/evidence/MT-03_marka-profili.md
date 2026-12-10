# MT-03 — Marka profili (kanıt)

- **Tarih:** 10.12.2026 · **Test eden:** Claude (Chrome) · **Sonuç:** Geçti
- **Ortam:** geçici SQLite DB, `.env.example` DEMO değerleri, backend 8000 + Vite 5173. Yeni sahte hesap `mt03@kahveci.test`.

| Adım | Beklenen | Gözlenen |
|---|---|---|
| 1 | Yeni hesapla giriş → marka profili ekranı | Kayıt sonrası URL `/marka-profili`; "Video ve seri oluşturmadan önce işletmenizi tanıtın…" notu görünür |
| 2 | 1 karakter ad + boş hedef kitle → iki alanda hata | "İşletme adı 2–80 karakter olmalı." ve "Hedef kitle 10–300 karakter olmalı." (boş sektör/ton için de "Sektör seçin.", "Ton seçin."); alanlar kırmızı çerçeveli, istek gitmedi |
| 3 | Geçerli profil → başarılı | "Elif'in Kahvecisi", Yiyecek-İçecek, Samimi, hedef kitle, CTA, yasaklı "ucuz" (Enter ile etiket) → "Marka profili kaydedildi." Sayaçlar 17/80, 54/300, 41/80, 1/50 |
| 4 | Yenile → bilgiler korunmuş | Yeniden yüklemede tüm alanlar aynı (sektör `FOOD_BEVERAGE`, ton `FRIENDLY`, etiket `ucuz`); karşılama notu artık yok |
| 5 | Boşluklu yasaklı kelime → hata | "çok ucuz" + Ekle → "Yasaklı kelime boşluk içeremez; her kelimeyi ayrı ekleyin."; etiket eklenmedi |

Tarayıcı konsolunda hata yok. Sunucular durduruldu, geçici DB silindi.
