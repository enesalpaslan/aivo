# MT-18 — Gerçek demo modu (Gemini + Pixabay) · 15.12.2026 · Claude (yerleşik tarayıcı)

Ortam: macOS, `tools/dev.sh`, `.env`'de `ADAPTER_MODE=real`; anahtarları kullanıcı girdi. Metin modeli `gemini-3.5-flash-lite`, ses `gemini-3.1-flash-tts-preview` (ses: Kore), görseller Pixabay.

| Adım | Gözlenen |
|---|---|
| 1 | `ADAPTER_MODE=real`, `PIXABAY_API_KEY` boş → `ConfigError`: "ADAPTER_MODE=real için PIXABAY_API_KEY tanımlı olmalı". |
| 2 | Anahtarlar dolu → uygulama açıldı, `/api/health` `{"status":"ok"}`. |
| 3 | Proje #4 (TR, kadın ses, Gerçekçi, 30 sn) → "AI ile senaryo üret": 4 sahne, konuya ve markaya özgü akıcı Türkçe anlatım (ör. "Özenle seçilen kahve çekirdekleri ustalıkla öğütülüyor ve en taze sütle buluşuyor."). |
| 4 | "Videoyu oluştur" → RENDERED, 31,8 sn, 1080×1920 H.264 + AAC; ses ortalama −19,4 dB (duyulabilir seslendirme); her sahnede konuya uygun gerçek fotoğraf ve altyazı (kareler: `MT-18_gercek-demo-kareler.png`). |
| 5 | "Öneri üret" → "Palermo Kafe'de imza lattenin sırrını keşfet!" + `#PalermoKafe #Latte #KahveKeyfi #Kahve #MekanKeşfi`. |
| 6 | Varsayılan mod `mock`: tüm otomatik test paketi mock modda yeşil (`tools/check.sh`). |

**Yol üstünde bulunan ve aynı oturumda düzeltilen sorunlar (K-77):**
1. `gemini-flash-latest` 60 sn'de yanıt vermedi → senaryo 30 sn sınırında `AI_SERVICE_UNAVAILABLE` (arayüz hatayı doğru gösterdi). Varsayılan metin modeli `gemini-3.5-flash-lite` (≈2 sn).
2. Pixabay, `Python-urllib` kimliğini Cloudflare 1010 / HTTP 403 ile engelledi → render `VISUAL_FAILED` (arayüz "Sahne görseli üretilemedi" gösterdi). HTTPS istemcisine genel bir `User-Agent` eklendi.
3. İlk senaryonun başlığında Türkçe karakter eksikti ("Imza Kesfi") → istemlere Türkçe karakter kuralı eklendi; başlık elle düzeltildi.
