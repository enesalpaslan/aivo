# AIVO — Sosyal Medya Platformları İçin AI Video Otomasyonu

[![CI](https://github.com/enesalpaslan/aivo/actions/workflows/ci.yml/badge.svg)](https://github.com/enesalpaslan/aivo/actions/workflows/ci.yml)

KOBİ'ler için, işletmenin marka profiline göre yapay zekâ ile kısa dikey videolar üreten ve bunları içerik serileri hâlinde, onay akışıyla YouTube Shorts, TikTok ve Instagram Reels'te zamanlanmış olarak yayınlayan web uygulaması.

Yazılım Doğrulama ve Geçerleme dersi (2026–2027 Güz) projesi.

## Depo yapısı

| Klasör / dosya | İçerik |
|---|---|
| `CLAUDE.md` | Claude Code'un proje hafızası ve çalışma protokolü |
| `docs/PROGRESS.md` | Nerede kalındı, sıradaki iş |
| `docs/TASKS.md` | Tüm yapılacaklar ve manuel test kapıları |
| `docs/ARCHITECTURE.md`, `docs/TESTING.md` | Mimari, kod ve test kuralları |
| `docs/MANUAL_TESTS.md` | Manuel test adımları ve sonuçları |
| `docs/DECISIONS.md` | Alınan kararlar |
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

Geliştirme Claude Code ile yürütülür. Claude Code'u bu klasörde açıp **"kaldığımız yerden devam et"** demek yeterlidir; Claude `docs/PROGRESS.md` ve `docs/TASKS.md`'ye bakarak sıradaki görevi bulur.

1. Başlamadan önce `git pull` (Claude bunu kendisi yapar).
2. Görevler `docs/TASKS.md`'de sırayla ilerler; başlanan görev `👤 Ad` ile sahiplenilir, böylece iki ekip üyesi aynı işe girmez.
3. Her görev sonunda otomatik kontroller (`scripts/check.sh`) yeşil olmalı; ardından tek commit + push (`main` dalı).
4. 🧪 işaretli noktalarda Claude durur ve tarayıcıda manuel test ister (`docs/MANUAL_TESTS.md`).
5. Commit mesajı biçimi: `<tip>: T<id> <özet>` (ör. `feat: T3.1 marka profili API'si`).
