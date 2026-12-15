# AIVO — Değişiklik Talebi CR-02: İsteğe bağlı gerçek demo modu (Gemini + Pixabay)

| Alan | Değer |
|---|---|
| CR ID | CR-02 |
| Başlık | Dış servis adaptörlerine isteğe bağlı gerçek uygulamalar: Gemini (metin + ses), Pixabay (görsel) |
| Talep eden | Malik Enes Alpaslan (ürün sahibi / geliştirici) |
| Tarih | 15.12.2026 |
| Temel sürüm | `54f74cd` (v1.0 + CR-01) |
| Öncelik | Orta (Should — sunum demosu; mevcut gereksinimleri etkilemez) |
| Karar kaydı | `03_Application/DECISIONS.md` K-75, K-76 |
| Durum | Onaylandı · Uygulanıyor |

## 1. Gerekçe

v1.0'da tüm yapay zekâ servisleri mock'tur (K-02): senaryo rastgele kısa kelimelerden oluşur, görsel düz zemin üzerinde metin, ses sessizdir. Bu, doğrulama için doğru seçimdir (deterministik, ücretsiz, hata enjekte edilebilir) ama final sunumunda ürünün gerçek değerini göstermez. Kullanıcı, düşük maliyetli gerçek servislerle bir demo video üretilebilmesini istedi.

## 2. Değişiklik

| # | Değişiklik | Yer |
|---|---|---|
| 1 | `ADAPTER_MODE` için yeni değer `real`; varsayılan `mock` kalır | `app/config.py` |
| 2 | Gemini metin adaptörleri: `ScriptGenerator`, `CaptionGenerator`, `TopicSuggester` (JSON şemalı yanıt) | `app/adapters/real/gemini.py` |
| 3 | Gemini TTS adaptörü: `SpeechSynthesizer` (PCM → WAV; kadın/erkek ses eşlemesi) | `app/adapters/real/gemini.py` |
| 4 | Pixabay görsel adaptörü: `VisualProvider` (Gemini ile İngilizce arama ifadesi, dikey foto/illüstrasyon, 1080×1920 kırpma). İlk sürüm Pexels'ti; Pexels yeni API anahtarı vermeyi durdurduğu için Pixabay'e geçildi (K-76) | `app/adapters/real/pixabay.py` |
| 5 | Ortak HTTPS istemcisi (stdlib, zaman aşımı ve hata eşleme) | `app/adapters/real/http.py` |
| 6 | Fabrika `real` modunu tanır; FFmpeg birleştirici ve sandbox yayıncı her iki modda ortak | `app/adapters/factory.py`, `app/adapters/real/__init__.py` |
| 7 | `.env.example`: boş anahtar satırları ve model adları | `.env.example` |

## 3. Etki analizi

| Alan | Etkilenen |
|---|---|
| Gereksinimler | Yeni gereksinim yok. SRS C-01 ve 6.3 gerçek servisleri adaptör arkasında isteğe bağlı bırakır. Gerçek çıktı da aynı kurallardan geçer: FR-06b (senaryo yapısı), BR-13 (yasaklı kelime, 1+2 deneme), BR-07 (açıklama), BR-01 (konu), FR-08 (render: 1080×1920 görsel, geçerli WAV). |
| SRS değişikliği | Gerekmez. |
| Modüller | Yalnızca adaptör katmanı ve yapılandırma. Servisler, kurallar, API ve arayüz değişmez. |
| Testler | Yeni birim testleri (sahte HTTP istemcisi; istek biçimi, yanıt ayrıştırma, hata eşleme, mod seçimi, eksik anahtar). Mevcut testlerin tamamı mock modda değişmeden koşar (regresyon). |
| Güvenlik | Anahtarlar yalnızca gitignore'daki `.env`'de; loglara yazılmaz (istek başlıkları loglanmaz, hata mesajlarında anahtar yok). Yalnızca `https` adreslerine istek atılır. |
| Maliyet | Gemini metin: ücretsiz katman; Gemini TTS: 30 sn'lik video için yaklaşık 1 sent; Pixabay: ücretsiz (dakikada 100 istek). |
| Risk | Gerçek servis kesintisi veya kota → SRS hata kodlarıyla kullanıcıya gösterilir, mock'a sessizce düşülmez. Önizleme TTS modelinde Türkçe kararsızlık bildirimleri var → demo videosu sunumdan önce üretilip saklanır. |

## 4. Doğrulama

- Otomatik: `tools/check.sh` yeşil (mock mod + yeni adaptör testleri).
- Manuel: MT-18 — kullanıcı anahtarlarını `.env`'e girer; Claude uygulamayı `ADAPTER_MODE=real` ile başlatıp bir proje için senaryo, video ve açıklama üretir, videoyu izler.

## 5. Onay

| Rol | Ad | Karar | Tarih |
|---|---|---|---|
| Ürün sahibi / Geliştirici | Malik Enes Alpaslan | Onaylandı ("Yapmaya başlayalım", Gemini seçildi) | 15.12.2026 |
| Geliştirici/QA | tigergetir | | |
