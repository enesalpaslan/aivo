# MT-16 — Temiz kurulum kanıtı (21.12.2026, Claude, yerleşik tarayıcı)

## 1. tur — Kaldı (D-010)
- `git clone` (scratchpad) → `uv sync`, `npm ci`, `cp .env.example .env`, SECRET_KEY/ENCRYPTION_KEY üretildi (README §Kurulum 3–4).
- `tools/dev.sh` → `/api/health` `{"status":"ok"}`; `seed_demo.py` iki demo hesabı oluşturdu.
- MT-05 kısa: marka profili → proje (YouTube Shorts, 30 sn) → AI senaryo → "Videoyu oluştur" → "Video hazır", 30,0 sn, kota 1/10. ✓
- MT-11 kısa: `TEST_MODE=true tools/dev.sh` ile yeniden başlatıldı ama `/api/test/clock` 404, "Sonraki slotu şimdi üret" görünmedi → **D-010**: `dev.sh` `.env`'i `source` ederek komut satırındaki `TEST_MODE=true`'yu eziyor.
- Düzeltme `93656a2` (`tools/lib/load_env.sh`, regresyon testi `test_dev_env_loading.py`), `tools/check.sh` yeşil.

## 2. tur — Geçti (`93656a2` sonrası yeni klon)
- Kurulum adımları aynen; `TEST_MODE=true tools/dev.sh` → `/api/test/clock` 401 (uç nokta açık, kimlik ister). ✓
- MT-05 kısa: proje → senaryo → video hazır; oynatıcı `readyState 4`, 1080×1920, 30 sn; kota 1/10. ✓
- MT-11 kısa: sandbox YouTube hesabı bağlandı → seri (Pzt 18:00, onay modu) → konu eklendi → aktifleştirildi → "Sonraki slotu şimdi üret" → ~6 sn'de çalıştırma "Tamamlandı", konu "Üretimde", bağlantılı proje, yayın "Onay bekliyor". ✓
- Adım 4: CI `b65cb00` başarılı; `v1.2.0` etiketi gönderildi, `release.yml` Release'i oluşturdu: https://github.com/enesalpaslan/aivo/releases/tag/v1.2.0 ✓ (etiket adı K-85).
