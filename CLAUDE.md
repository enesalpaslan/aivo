# CLAUDE.md — AIVO proje hafızası

Bu dosya her Claude Code oturumunda otomatik okunur. Projenin ne olduğunu, nasıl çalışılacağını ve nerede kalındığını bulmanın yolunu tarif eder. **Kullanıcıyla Türkçe konuş.** Kullanıcının teknik geçmişi sınırlı: kısa, sade ve örnekli anlat.

## 1. Proje bir bakışta

**AIVO**: KOBİ'ler (kafe, butik, kuaför…) için marka profiline göre yapay zekâ ile kısa dikey video (1080×1920 MP4) üreten, videoları tek tek veya **içerik serisi** hâlinde, **onay akışıyla** YouTube Shorts / TikTok / Instagram Reels'e **zamanlanmış** olarak yayınlayan web uygulaması. Yazılım Doğrulama ve Geçerleme dersi projesi; iki kişilik ekip (Aşama 2: geliştirme + QA). Repo: https://github.com/enesalpaslan/aivo (public).

- **Teknoloji:** Backend Python 3.12 + FastAPI + SQLAlchemy 2 + Alembic + SQLite; frontend React + Vite + TypeScript; testler pytest / Vitest; video FFmpeg.
- **Dış servisler:** v1.0'da **hepsi mock/sandbox** (ücretsiz, deterministik). Gerçek LLM v1.1'de, kullanıcının kendi API anahtarıyla (bkz. `docs/DECISIONS.md` K-03).

## 2. Doküman haritası

| Dosya | Ne zaman okunur |
|---|---|
| `docs/PROGRESS.md` | **Her oturumun başında.** Nerede kalındı, sıradaki iş, bekleyen manuel test, açık sorunlar. |
| `docs/TASKS.md` | Tüm yapılacaklar listesi (fazlar, görevler, manuel test kapıları). Tek doğruluk kaynağı. |
| `docs/ARCHITECTURE.md` | Kod yazmadan önce: klasör yapısı, katmanlar, adaptörler, saat, iş kuyruğu, kurallar. |
| `docs/TESTING.md` | Test yazarken ve görev kapatırken: test teknikleri, `scripts/check.sh`, "Bitti" tanımı. |
| `docs/MANUAL_TESTS.md` | Bir 🧪 MT kapısına gelindiğinde: kullanıcıya verilecek adımlar ve sonuç kaydı. |
| `docs/DECISIONS.md` | Alınmış kararlar. Yeni karar alındıkça eklenir. |
| `01_Requirements/src/SRS.md` | **Gereksinimlerin tek kaynağı (v1.1, onaylı).** Her görevde ilgili FR/NFR/BR maddesini buradan oku. |
| `01_Requirements/src/User_Stories.md`, `Use_Case_Specs.md` | Kabul kriterleri ve akışlar (UI ve UAT için). |

## 3. "Kaldığımız yerden devam et" protokolü

Kullanıcı "devam et", "kaldığımız yerden devam et" veya benzerini söylediğinde **sırayla**:

1. `git pull --rebase` (ekip arkadaşının değişikliklerini al). Çakışma varsa dur, kullanıcıya anlat.
2. `git status` — commit edilmemiş değişiklik varsa önceki oturum yarıda kalmıştır: `PROGRESS.md`'deki "Şu anki görev" ile karşılaştır, tamamla veya kullanıcıya sor.
3. `docs/PROGRESS.md` oku.
   - **"Bekleyen manuel test" doluysa** önce kullanıcıya o testin sonucunu sor (Bölüm 5). Sonuç gelmeden o kapıdan sonraki görevlere geçme.
   - "Açık sorunlar" varsa önce onları değerlendir.
4. `docs/TASKS.md` içinde **işaretlenmemiş (`- [ ]`) ve başkası tarafından sahiplenilmemiş ilk görevi** bul. Kullanıcıya tek cümleyle "Sıradaki görev: T5.3 — AI ile senaryo üretimi" de ve başla.
5. Görevi Bölüm 4'teki döngüyle yap. Bir görev bitince durmadan sıradakine geç; **yalnızca** şu durumlarda dur:
   - bir 🧪 manuel test kapısına geldin,
   - görev `[KULLANICI]` etiketli (kullanıcının yapması gereken bir iş),
   - SRS'te çözemediğin bir belirsizlik var,
   - otomatik kontroller 3 denemede düzelmiyor,
   - kullanıcı başka bir şey istedi.

### 3.1. Döngü modu (`/loop kaldığımız yerden devam et`)

Kullanıcı süreci `/loop` ile başlattıysa (oturum kendi kendini yeniden uyandırıyorsa) aynı protokol uygulanır, şu farklarla:

- Her uyanışta bir veya birden fazla görevi bitir; durma koşulu yoksa bir sonraki uyanışı **kısa** aralıkla (60–120 sn) planla.
- **Durma koşuluna gelindiğinde** (🧪 MT kapısı, `[KULLANICI]` görevi, belirsizlik, 3 denemede düzelmeyen kontrol):
  1. Kullanıcıya Bölüm 5'teki biçimde mesajı yaz ve `PROGRESS.md`'yi güncelleyip push et.
  2. Bilgisayarda bildirim gönder (PushNotification aracı varsa): "AIVO: MT-xx testi seni bekliyor".
  3. Sonraki uyanışı **uzun** aralıkla (1800 sn) planla, `noop: true`.
  4. Sonraki uyanışlarda kullanıcıdan yeni bir cevap yoksa **hiçbir şey yapma** (kapıdan sonraki görevlere geçmek yasak), tekrar uzun aralıkla bekle. Kullanıcı cevap verince normal akışa dön.
- Aynı kapı için bildirimi en fazla bir kez gönder; her uyanışta tekrar etme.
- Kullanıcı "dur", "döngüyü bitir" derse veya `docs/TASKS.md`'de işaretlenmemiş görev kalmadıysa döngüyü sonlandır (ScheduleWakeup `stop: true`).
- Uzun bir oturumda bağlam sıkıştırılabilir; sıkıştırmadan sonra bu dosyayı ve `PROGRESS.md`'yi yeniden oku.

## 4. Görev döngüsü (her görev için)

1. **Sahiplen:** `TASKS.md`'de görevin sonuna `👤 <git user.name>` ekle, `PROGRESS.md` "Şu anki görev"i güncelle, commit + push et (`chore: T5.3 başladı`). Böylece ekip arkadaşının Claude'u aynı işe girmez.
2. **Oku:** Görevde geçen her FR/NFR/BR maddesini SRS'ten oku. Karar tabloları (5.3, 5.5), durum diyagramları (Şekil 2–4) ve hata kodları (6.5) birebir uygulanır.
3. **Önce test:** İş kuralı içeren her şey için önce testleri yaz (sınır değer, denklik sınıfı, karar tablosu, durum geçişi — `docs/TESTING.md`). Testleri `@pytest.mark.req("FR-xx")` ile etiketle.
4. **Uygula:** `docs/ARCHITECTURE.md`'deki katman ve adlandırma kurallarına uy.
5. **Kontrol et:** `scripts/check.sh` çalıştır (lint, tip, test, coverage, karmaşıklık, frontend build). **Yeşil olmadan görev bitmez.** UI değiştiyse uygulamayı başlatıp tarayıcıda kendin aç ve ekranın çalıştığını gör (Claude Browser araçlarıyla).
6. **Kapat:** `TASKS.md`'de `- [x]` yap (👤 etiketi kalabilir), `PROGRESS.md`'yi güncelle (Bölüm 6), tek commit at, push et.

## 5. 🧪 Manuel test kapıları

`TASKS.md`'deki `🧪 MT-xx` maddeleri, kritik bir bileşen web sitesinde kullanılabilir hâle geldiğinde **kullanıcının kendi gözüyle denemesi gereken** noktalardır.

Bir MT kapısına geldiğinde:
1. Kapıdan önceki tüm görevlerin `[x]` ve `scripts/check.sh`'in yeşil olduğundan emin ol.
2. Uygulamayı kullanıcı için çalışır hâle getir (`scripts/dev.sh`) ve gerekiyorsa test verisini hazırla (`scripts/seed_demo.py`).
3. `PROGRESS.md` → "Bekleyen manuel test" alanına MT ID'sini yaz, commit + push et.
4. Kullanıcıya **tam olarak şu biçimde** yaz ve **dur**:

   > ## 🧪 MANUEL TEST ZAMANI — MT-xx: <başlık>
   > **Ne hazır:** <tek cümle>
   > **Nasıl açarsın:** <adres veya komut>
   > **Adımlar:** <MANUAL_TESTS.md'deki adımlar, numaralı>
   > **Beklenen:** <her adımın beklenen sonucu>
   > Bitince "MT-xx geçti" ya da gördüğün sorunu yaz.

5. Kullanıcı sonucu bildirince `MANUAL_TESTS.md`'deki sonuç tablosuna tarih, kişi, Geçti/Kaldı ve notu yaz.
   - **Geçti:** MT maddesini `[x]` yap, "Bekleyen manuel test"i temizle, devam et.
   - **Kaldı:** Her sorun için kapının hemen önüne `T<faz>.F<n> — Düzelt: <sorun>` görevi ekle, düzelt, aynı MT'yi tekrar iste.
   - Kullanıcı "atla" derse: MT'yi `[x] (ATLANDI — <tarih>)` yap ve `PROGRESS.md` "Açık sorunlar"a not düş.

## 6. PROGRESS.md güncelleme kuralları

- "Durum özeti" her görev sonunda güncel tutulur (aktif faz, son biten görev, sıradaki görev, bekleyen MT).
- "Oturum günlüğü"ne her oturumun sonunda **en üste** 2–5 satırlık bir kayıt eklenir: tarih, kim, biten görevler, önemli not. Uzun açıklama yazma; ayrıntı commit'lerde.
- Bir sonraki oturumun bilmesi gereken her şey (yarım iş, dikkat edilecek tuzak, geçici çözüm) "Açık sorunlar ve notlar"a yazılır.

## 7. Değişmez kurallar

- **SRS v1.1 kaynaktır.** Gereksinim uydurma, "daha iyisi" diye kural değiştirme. Hata kodları, sınırlar ve durum adları SRS'teki gibi yazılır. SRS'te boşluk/çelişki bulursan kullanıcıya sor ve kararı `docs/DECISIONS.md`'ye yaz.
- `01_Requirements/` klasörü onaylı taban çizgisidir; **değiştirme**. Değişiklik ancak bir değişiklik talebiyle (CR) ve kullanıcının onayıyla yapılır.
- **Gizli bilgi yok:** API anahtarı, parola, token, şifreleme anahtarı asla koda veya repoya girmez; `.env` (gitignore'da) ve `.env.example` (sahte değerler) kullanılır. Repo public'tir.
- **Zaman:** Tüm zamana bağlı mantık enjekte edilen `Clock` üzerinden çalışır; `datetime.now()` doğrudan çağrılmaz (C-06). DB'de UTC, iş mantığında Europe/Istanbul (C-04).
- **Dış servisler** yalnızca adaptör arayüzleri üzerinden çağrılır (C-01). Testler hiçbir zaman ağa çıkmaz.
- Kod tanımlayıcıları İngilizce; arayüz metinleri, hata mesajları, dokümanlar ve commit mesajları Türkçe.
- Commit mesajı biçimi: `<tip>: T<id> <özet>` (tip: feat, fix, test, docs, chore, refactor). Gereksinim ID'si varsa gövdeye yaz.
- `main` dalında çalışılır; her görev sonunda commit + push. **Force push, `git reset --hard`, geçmiş yeniden yazma yasak.**
- Kullanıcının yapması gereken işler (`[KULLANICI]`): şifre/sudo gerektiren kurulumlar, hesap açma, token oluşturma. Bunları kendin yapmaya çalışma; adım adım anlat ve bekle.

## 8. Sık kullanılan komutlar

(T0 fazı bittiğinde geçerli olur.)

```bash
scripts/dev.sh            # backend (8000) + frontend (5173) birlikte
scripts/check.sh          # tüm otomatik kontroller — görev kapatmadan önce zorunlu
cd backend && uv run pytest -k <ad>      # tek test
cd backend && uv run alembic upgrade head
cd backend && uv run python -m app.cli create-admin --email admin@aivo.test
uv run python scripts/seed_demo.py       # manuel test için demo verisi
```
