# AIVO — Code Review Raporu

| Alan | Değer |
|---|---|
| Yöntem | GitHub Pull Request üzerinden inceleme (yönerge §4.3) + her commit'te otomatik kontroller (`tools/check.sh`, CI) |
| Kontrol listesi | Algoritmik doğruluk · okunabilirlik · modülerlik · tekrar · hata yönetimi · güvenlik · test/kanıt |
| Ekip | Malik Enes Alpaslan (`enesalpaslan`) · ekip arkadaşı (`tigergetir`) |

## 1. İnceleme özeti

| # | PR | Yazar | İnceleyen | Durum |
|---|---|---|---|---|
| CR-REV-01 | [#1 test: T17.5 hazırlığı — kurulum ve otomatik test koşusu (D-007, D-008, D-009)](https://github.com/enesalpaslan/aivo/pull/1) | tigergetir | Malik Enes Alpaslan | **Tamamlandı** — birleştirildi (`3295ee6`, 12.12.2026 21:44) |
| CR-REV-02 | (Malik'in bir değişikliği için açılacak PR) | Malik Enes Alpaslan | tigergetir | **Yapılacak** — bkz. §3 |

## 2. CR-REV-01 — PR #1 (inceleyen: Malik Enes Alpaslan)

**Kapsam:** 2 dosya, +68 satır: `06_Validation/evidence/Kurulum_ve_Otomatik_Testler_2026-12-12.md` (kurulum ve otomatik test koşusu raporu) ve `07_Defect_Management/Defect_Log.md` (D-007, D-008, D-009). Kod değişikliği yok; inceleme bulguların doğruluğunu ve kanıtların yeniden üretilebilirliğini hedefledi (12.12.2026, Claude ile).

| # | Kontrol | Bulgu | Önem | Geliştirici yanıtı | Kapanış |
|---|---|---|---|---|---|
| 1 | Doğruluk — D-009 | Yeniden üretildi: test modu saati 17:30'a sabitlenince `test_approval_api.py`'deki 5 test Fail, 09:00 ve 16:30'da Pass. Tüm takım 17:30 ve 23:58'de koşuldu: başka zamana bağlı test yok. Bulgu doğru. | — | — | Kabul |
| 2 | Doğruluk — D-008 | Kod incelendi: sandbox varsayılan hesap adı `aivo_demo` (`adapters/sandbox/publisher.py`), aynı platform hesabı ikinci kullanıcıya bağlanınca FR-04c gereği `ACCOUNT_ALREADY_CONNECTED`. Uygulama SRS'e uygun; sorun kullanılabilirlik test protokolünde. Bulgu doğru, sınıflandırma (protokol) uygun. | — | — | Kabul |
| 3 | Doğruluk — D-007 | Depoda `.gitattributes` yok; dosyalar depoda LF, Windows `core.autocrlf` dönüştürüyor. Bulgu doğru. | — | — | Kabul |
| 4 | Tutarlılık | D-007 geçici çözümü belgede `git config core.autocrlf input`, hata kaydında `core.autocrlf false` yazıyor; ikisi de çalışır ama tek değerde birleşmeli. | Düşük | Yanıt bekleniyor | Açık (belge düzeltmesi) |
| 5 | Kanıt | Rapordaki "5 başarısız" ve "%99 kapsam" sonuçları koşu saati (17:3x) ve sabitlenmiş saatle açıklanmış; ham çıktı eklenmemiş. Bu incelemede ham JUnit çıktıları `05_Dynamic_Testing/raw/` altına eklendi. | Düşük | — | Kapatıldı (inceleyen ekledi) |
| 6 | Güvenlik | Belgelerde gizli bilgi, gerçek kişisel veri veya parola yok; `.env` git dışında. `check.sh` gizli bilgi taraması temiz. | — | — | Kabul |
| 7 | Kontroller | PR dalında `tools/check.sh`: tüm kontroller geçti (1.998 backend + 235 arayüz testi, kapsam %100). Birleşme sonrası `main`'de tekrar: geçti. | — | — | Kabul |

**Karar:** Onaylandı ve birleştirildi. **Kanıt:** PR bağlantısı yukarıda; birleştirme commit'i `3295ee6`; doğrulama koşuları `05_Dynamic_Testing/raw/`.

## 3. CR-REV-02 — yapılacak (inceleyen: tigergetir)

Yönerge her öğrencinin diğerinin kodunu en az bir PR üzerinden incelemesini ister. Malik'in değişiklikleri doğrudan `main`'e gönderildiği için henüz incelenmiş bir PR'ı yoktur. Yapılması gereken:

1. Malik bir değişikliği (öneri: D-007, D-008 veya D-009 düzeltmesi — küçük ve gerçek) ayrı bir dalda yapıp PR açar.
2. tigergetir PR'ı GitHub'da inceler; bulguları satır yorumu olarak yazar ve kontrol listesine göre karar verir.
3. Malik yorumlara yanıt verir veya düzeltir; tigergetir onaylar; PR birleştirilir.
4. Bu bölüm PR bağlantısı, bulgular, yanıt ve kapanış kanıtıyla doldurulur.

| # | Kontrol | Bulgu | Önem | Geliştirici yanıtı | Kapanış |
|---|---|---|---|---|---|
| | | | | | |

## 4. Otomatik inceleme (her commit)

PR incelemesine ek olarak her commit `tools/check.sh` ile (yerelde zorunlu) ve CI ile otomatik incelenir: ruff, mypy (strict), bandit, radon (CC ≤ 10), kapsam eşikleri, oxlint, tsc, gizli bilgi taraması. Bu otomatik incelemenin yakaladığı ve düzeltilen örnek (`1068ee4` → `fa657c8`, ruff E501) `05_Dynamic_Testing/CI_Report.md`'de. Statik analiz sonuçları: `04_Static_Verification/Static_Analysis_Report.md`.
