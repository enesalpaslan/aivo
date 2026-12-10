# MT-02 — Kayıt, giriş, çıkış ve hesap kilitleme · kanıt

**Tarih:** 10.12.2026 · **Yürüten:** Claude (Chrome eklentisi) · **Ortam:** geçici SQLite veritabanı,
demo hesaplar `tools/seed_demo.py` ile `.env.example`'daki `DEMO_*` değerlerinden. Test hesabı: `mt02@kahveci.test` (sahte).

## 1. deneme — Kaldı
Hazırlıkta tarayıcıda önceki denemeden kalan geçersiz belirteç vardı; `/kayit` açılınca `/giris`'e yönlendi → **D-001**.
Düzeltme: `f69b8e7` (T2.F1), regresyon testi `src/auth/auth.test.tsx` "D-001".

## 2. deneme — Geçti
| Adım | Beklenen | Gözlenen |
|---|---|---|
| 0 (D-001 koşulu) | Geçersiz belirteçle `/kayit` açık kalır | localStorage'a sahte belirteç yazıldı; `/kayit` açıldı, form görüldü |
| 1 | Zayıf parola (`abc`) → alan yanında Türkçe hata | "Parola kurala uymuyor: 8–64 karakter; en az bir büyük harf, bir küçük harf ve bir rakam." İstek gönderilmedi |
| 2 | Geçerli kayıt → giriş yapılmış olarak ana sayfa | `Kahve2026` ile kayıt → `/` (Pano), üst çubukta `mt02@kahveci.test` ve Çıkış |
| 3 | Çıkış, aynı e-posta BÜYÜK harfle kayıt → "zaten kayıtlı" | Çıkış → `/giris`; `MT02@KAHVECI.TEST` → e-posta alanında "Bu e-posta adresiyle kayıtlı bir hesap zaten var." |
| 4 | 5. yanlışta kilit mesajı; 6. denemede doğru parola da reddedilir | 1–4: "E-posta veya parola hatalı."; 5: "Hesap 15 dakika kilitlendi…"; 6 (doğru parola): kilit mesajı, `/giris`'te kalındı. API: 423 `ACCOUNT_LOCKED`; DB: `failed_login_count=5`, `locked_until` dolu |
| 5 | Demo yönetici → yönetim ekranı, içerik menüleri yok | `/yonetim` "Yönetim"; menüde yalnızca "Hesaplar" ve Çıkış; `/projeler` elle açılınca `/yonetim`'e döndü |

Tarayıcı konsolunda hata yok. Sunucu loglarında parola geçmiyor (0 eşleşme).
