# AIVO — Sosyal Medya Platformları İçin AI Video Otomasyonu

KOBİ'ler için, işletmenin marka profiline göre yapay zekâ ile kısa dikey videolar üreten ve bunları içerik serileri hâlinde, onay akışıyla YouTube Shorts, TikTok ve Instagram Reels'te zamanlanmış olarak yayınlayan web uygulaması.

Yazılım Doğrulama ve Geçerleme dersi (2026–2027 Güz) projesi.

## Depo yapısı

| Klasör / dosya | İçerik |
|---|---|
| `01_Requirements/` | Project Vision, SRS v1.1 (geliştirmeye esas), User Stories, Use Case Specs, Requirements Review ve inceleme kanıtları |
| `01_Requirements/src/` | Dokümanların Markdown kaynakları ve diyagramlar |
| `AIVO_Yardimci_Repolar.pdf` | Kullanılabilecek açık kaynak repoların değerlendirmesi |

## Temel teknik kararlar

- **Teknoloji yığını:** Backend Python + FastAPI, frontend React (Vite), testler pytest.
- **Dış servisler adaptör arkasında (SRS C-01).** Senaryo, açıklama, konu önerisi (LLM), seslendirme (TTS), görsel ve platform yayını için birer arayüz bulunur.
- **v1.0 tamamen mock/sandbox adaptörlerle çalışır.** Hiçbir ücretli API gerekmez. Testler ve UAT deterministik mock'larla yürütülür. Video birleştirme gerçek **FFmpeg** ile yapılır, yani çıktı gerçek bir MP4'tür.
- **Gerçek LLM desteği v1.1 değişiklik talebi olarak planlanmıştır.** İşletme kullanıcısı Ayarlar'dan kendi API anahtarını girer. Anahtar varsa metin üretimi gerçek LLM ile, yoksa mock ile yapılır. Anahtar şifreli saklanır. LLM hata verirse sistem sessizce mock'a geçmez.
- **Gizli bilgiler depoya girmez (SRS C-02).** Tüm anahtarlar ortam değişkenleriyle (`.env`) verilir. `.env` dosyası `.gitignore`'dadır.

## Çalışma düzeni

1. `main` dalına doğrudan push yapılmaz.
2. Her iş için ayrı bir dal açılır: `feature/<kısa-ad>`, `fix/<kısa-ad>`.
3. İş bitince Pull Request açılır ve diğer ekip üyesi inceleyip onaylar.
4. Commit mesajlarında mümkünse ilgili gereksinim ID'si yazılır (ör. `FR-15: marka profili API`).
