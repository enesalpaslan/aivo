# MT-14 — Yönetici işlemleri

- **Tarih:** 11.12.2026 · **Test eden:** Claude (yerleşik tarayıcı, iki ayrı oturum) · **Sonuç:** Geçti
- **Ortam:** `TEST_MODE=true`, MT-12/13'ün geçici veritabanı. Chrome eklentisi bağlı olmadığından iki oturum yerleşik tarayıcıda iki ayrı kökenle açıldı: yönetici `http://localhost:5173`, işletme `http://[::1]:5173` (farklı köken → ayrı localStorage/oturum).
- **Hazırlık (API):** seriye 2 konu, seri aktifleştirildi; `run-next` ile yayın 6 (onaylandı → SCHEDULED) ve yayın 7 (PENDING_APPROVAL).

| Adım | Gözlenen |
|---|---|
| 1 | Yönetici `/yonetim`: "elif@kahveci.test · Elif'in Kahvecisi · Free · Aktif · 7 / 10 · 1" ve "admin@aivo.test (yönetici)" satırı (işlem düğmesi yok). |
| 2 | Açık işletme oturumu Yayınlar'da (6 Planlandı, 7 Onay bekliyor). Yönetici "Askıya al" → onay penceresi → Askıda. İşletme sekmesinde Seriler'e geçiş → "Hesabınız askıya alındı." DB: yayın 6 ve 7 CANCELLED, seri 1 PAUSED (ACCOUNT_SUSPENDED). |
| 3 | Arayüz yöneticinin kendi satırında askıya alma düğmesi göstermiyor; aynı istek doğrudan API'ye gönderildi → 409 "Kendi hesabınızı askıya alamazsınız." (CANNOT_SUSPEND_SELF). |
| 4 | "Aktifleştir" → onay penceresi → Aktif; işletme girişi 200, pano açıldı; yayın 6/7 CANCELLED ve seri PAUSED olarak kaldı (geri gelmedi). |
| 5 | Yönetici "Pro'ya geçir" → Pro, kota 7/100. İşletmeye ikinci seri "Kış menüsü" (API) ve iki seri aktifleştirildi → tabloda "Aktif seri 2". "Free'ye düşür" → onay penceresi ("…Free sınırını (1) aşıyorsa… tüm aktif serileri duraklatılır") → Free, 7/10, aktif seri 0. İşletme: iki seri "Duraklatıldı — Plan düşürüldü"; iki yeni "Seri sistem tarafından duraklatıldı." bildirimi. |

Not: Bildirim listesinin en üstünde 18.12 tarihli kayıtlar görünüyor; test saati önceki sunucu çalıştırmasında 18.12'ye ilerletilmişti, yeniden başlatmada gerçek saate döndü (test verisi; hata değil).

Konsol: yalnızca önceki yüklemelerden kalan 403'ler.
