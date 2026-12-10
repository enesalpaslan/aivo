# CLAUDE.md — AIVO proje hafızası

Bu dosya her Claude Code oturumunda otomatik okunur. Projenin ne olduğunu, nasıl çalışılacağını ve nerede kalındığını bulmanın yolunu tarif eder. **Kullanıcıyla Türkçe konuş.** Kullanıcının teknik geçmişi sınırlı: kısa, sade ve örnekli anlat.

## 1. Proje bir bakışta

**AIVO**: KOBİ'ler (kafe, butik, kuaför…) için marka profiline göre yapay zekâ ile kısa dikey video (1080×1920 MP4) üreten, videoları tek tek veya **içerik serisi** hâlinde, **onay akışıyla** YouTube Shorts / TikTok / Instagram Reels'e **zamanlanmış** olarak yayınlayan web uygulaması. Yazılım Doğrulama ve Geçerleme dersi projesi; iki kişilik ekip (Aşama 2: geliştirme + QA). Repo: https://github.com/enesalpaslan/aivo (public).

- **Teknoloji:** Backend Python 3.12 + FastAPI + SQLAlchemy 2 + Alembic + SQLite; frontend React + Vite + TypeScript; testler pytest / Vitest; video FFmpeg.
- **Dış servisler:** v1.0'da **hepsi mock/sandbox** (ücretsiz, deterministik). Gerçek LLM v1.1'de, kullanıcının kendi API anahtarıyla (bkz. `03_Application/DECISIONS.md` K-03).

## 2. Klasör yapısı ve doküman haritası

Repo, ders yönergesinin aşama numaralı yapısındadır. **Yeni klasör açma, bu yapıya uy.**

| Klasör / dosya | İçerik · ne zaman okunur |
|---|---|
| `GELISTIRME.md` | **Her oturumun başında.** §1 durum özeti, §2 açık sorunlar, §3 tüm görev listesi (tek doğruluk kaynağı), §4 oturum günlüğü. |
| `01_Requirements/` | Onaylı gereksinimler. **`src/SRS.md` (v1.1) gereksinimlerin tek kaynağı**; her görevde ilgili FR/NFR/BR'yi buradan oku. `src/User_Stories.md`, `src/Use_Case_Specs.md`: kabul kriterleri ve akışlar. **Değiştirilmez.** |
| `02_Test_Planning/` | `TESTING.md` (test teknikleri, `tools/check.sh`, "bitti" tanımı — test yazarken ve görev kapatırken oku); ileride `Test_Plan.md`, `Traceability.md`. |
| `03_Application/` | Uygulama: `backend/`, `frontend/`. `ARCHITECTURE.md` (kod yazmadan önce oku), `DECISIONS.md` (karar kaydı; yeni karar alındıkça ekle). |
| `04_Static_Verification/` | Statik analiz raporları (ruff, mypy, bandit, radon), kod inceleme kayıtları. |
| `05_Dynamic_Testing/` | Test koşu raporları, coverage, performans ölçümleri (`reports/`). |
| `06_Validation/` | `MANUAL_TESTS.md` (🧪 kapılarda oku/yaz), UAT kılavuzu, kullanılabilirlik testi. |
| `07_Defect_Management/` | `Defect_Log.md` (bulunan her hata), değişiklik talepleri (CR-xx). |
| `08_Final_Assessment/` | Final değerlendirme raporu ve sürüm özeti. |
| `tools/` | `check.sh`, `dev.sh`, demo/referans veri, izlenebilirlik ve performans betikleri. |

## 3. "Kaldığımız yerden devam et" protokolü

Kullanıcı "devam et", "kaldığımız yerden devam et" veya benzerini söylediğinde **sırayla**:

1. `git pull --rebase` (ekip arkadaşının değişikliklerini al). Çakışma varsa dur, kullanıcıya anlat.
2. `git status` — commit edilmemiş değişiklik varsa önceki oturum yarıda kalmıştır: `GELISTIRME.md` §1 "Şu anki görev" ile karşılaştır, tamamla veya kullanıcıya sor.
3. `GELISTIRME.md` §1 ve §2'yi oku.
   - **"Bekleyen manuel test" doluysa** önce kullanıcıya o testin sonucunu sor (Bölüm 5). Sonuç gelmeden o kapıdan sonraki görevlere geçme.
   - "Açık sorunlar" varsa önce onları değerlendir.
4. `GELISTIRME.md` §3'te **işaretlenmemiş (`- [ ]`) ve başkası tarafından sahiplenilmemiş ilk görevi** bul. Kullanıcıya tek cümleyle "Sıradaki görev: T5.3 — AI ile senaryo üretimi" de ve başla.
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
  1. Kullanıcıya Bölüm 5'teki biçimde mesajı yaz, `GELISTIRME.md`'yi güncelleyip push et.
  2. Bilgisayarda bildirim gönder (PushNotification aracı varsa): "AIVO: MT-xx testi seni bekliyor".
  3. Sonraki uyanışı **uzun** aralıkla (1800 sn) planla, `noop: true`.
  4. Sonraki uyanışlarda kullanıcıdan yeni bir cevap yoksa **hiçbir şey yapma** (kapıdan sonraki görevlere geçmek yasak), tekrar uzun aralıkla bekle. Kullanıcı cevap verince normal akışa dön.
- Aynı kapı için bildirimi en fazla bir kez gönder; her uyanışta tekrar etme.
- Kullanıcı "dur", "döngüyü bitir" derse veya `GELISTIRME.md` §3'te işaretlenmemiş görev kalmadıysa döngüyü sonlandır (ScheduleWakeup `stop: true`).
- Aynı anda yalnızca **bir** oturum görev yürütür. Başka bir oturumun son birkaç dakikada commit attığını görürsen (git log) kullanıcıya sor.
- Uzun bir oturumda bağlam sıkıştırılabilir; sıkıştırmadan sonra bu dosyayı ve `GELISTIRME.md`'yi yeniden oku.

## 4. Görev döngüsü (her görev için)

1. **Sahiplen:** `GELISTIRME.md` §3'te görevin sonuna `👤 <git user.name>` ekle, §1 "Şu anki görev"i güncelle, commit + push et (`chore: T5.3 başladı`). Böylece ekip arkadaşının Claude'u aynı işe girmez.
2. **Oku:** Görevde geçen her FR/NFR/BR maddesini SRS'ten oku. Karar tabloları (5.3, 5.5), durum diyagramları (Şekil 2–4) ve hata kodları (6.5) birebir uygulanır.
3. **Önce test:** İş kuralı içeren her şey için önce testleri yaz (sınır değer, denklik sınıfı, karar tablosu, durum geçişi — `02_Test_Planning/TESTING.md`). Testleri `@pytest.mark.req("FR-xx")` ile etiketle.
4. **Uygula:** `03_Application/ARCHITECTURE.md`'deki katman ve adlandırma kurallarına uy.
5. **Kontrol et:** `tools/check.sh` çalıştır (lint, tip, test, coverage, karmaşıklık, frontend build). **Yeşil olmadan görev bitmez.** UI değiştiyse uygulamayı başlatıp tarayıcıda kendin aç ve ekranın çalıştığını gör (Claude Browser araçlarıyla; §2 notlarına bak).
6. **Kapat:** §3'te `- [x]` yap (👤 etiketi kalabilir), §1'i güncelle (Bölüm 6), tek commit at, push et.

## 5. 🧪 Manuel test kapıları

`GELISTIRME.md` §3'teki `🧪 MT-xx` maddeleri, kritik bir bileşen web sitesinde kullanılabilir hâle geldiğinde **kullanıcının kendi gözüyle denemesi gereken** noktalardır. Adımlar `06_Validation/MANUAL_TESTS.md`'dedir.

Bir MT kapısına geldiğinde:
1. Kapıdan önceki tüm görevlerin `[x]` ve `tools/check.sh`'in yeşil olduğundan emin ol.
2. Uygulamayı kullanıcı için çalışır hâle getir (`tools/dev.sh`) ve gerekiyorsa test verisini hazırla (`tools/seed_demo.py`).
3. `GELISTIRME.md` §1 → "Bekleyen manuel test" alanına MT ID'sini yaz, commit + push et.
4. Kullanıcıya **tam olarak şu biçimde** yaz ve **dur**:

   > ## 🧪 MANUEL TEST ZAMANI — MT-xx: <başlık>
   > **Ne hazır:** <tek cümle>
   > **Nasıl açarsın:** <adres veya komut>
   > **Adımlar:** <MANUAL_TESTS.md'deki adımlar, numaralı>
   > **Beklenen:** <her adımın beklenen sonucu>
   > Bitince "MT-xx geçti" ya da gördüğün sorunu yaz.

5. Kullanıcı sonucu bildirince `06_Validation/MANUAL_TESTS.md`'deki sonuç tablosuna tarih, kişi, Geçti/Kaldı ve notu yaz.
   - **Geçti:** MT maddesini `[x]` yap, "Bekleyen manuel test"i temizle, devam et.
   - **Kaldı:** Her sorunu `07_Defect_Management/Defect_Log.md`'ye `D-xxx` olarak kaydet (Bölüm 6.1), kapının hemen önüne `T<faz>.F<n> — Düzelt D-xxx: <sorun>` görevi ekle, düzelt, aynı MT'yi tekrar iste.
   - Kullanıcı "atla" derse: MT'yi `[x] (ATLANDI — <tarih>)` yap ve §2 "Açık sorunlar"a not düş.

## 6. GELISTIRME.md güncelleme kuralları

- §1 "Durum özeti" her görev sonunda güncel tutulur (aktif faz, son biten görev, sıradaki görev, bekleyen MT).
- §4 "Oturum günlüğü"ne her oturumun sonunda **en üste** 2–5 satırlık bir kayıt eklenir: tarih, kim, biten görevler, önemli not. Uzun açıklama yazma; ayrıntı commit'lerde.
- Bir sonraki oturumun bilmesi gereken her şey (yarım iş, dikkat edilecek tuzak, geçici çözüm) §2 "Açık sorunlar ve notlar"a yazılır.

### 6.1. Hata kaydı

Manuel testte, UAT'de veya kendi kontrolünde bulunan ve o görevin kapsamında hemen düzeltilmeyen **her hata** `07_Defect_Management/Defect_Log.md`'ye yazılır: ID (`D-001`…), tarih, bulan, kaynak (MT-xx / UAT / test), ilgili gereksinim, önem (Kritik/Yüksek/Orta/Düşük), açıklama, yeniden üretme adımları, durum (Açık → Düzeltildi → Doğrulandı), düzelten commit. Düzeltmeyle birlikte hatayı yeniden üreten bir regresyon testi eklenir.

## 7. Değişmez kurallar

- **SRS v1.1 kaynaktır.** Gereksinim uydurma, "daha iyisi" diye kural değiştirme. Hata kodları, sınırlar ve durum adları SRS'teki gibi yazılır. SRS'te boşluk/çelişki bulursan kullanıcıya sor ve kararı `03_Application/DECISIONS.md`'ye yaz.
- `01_Requirements/` klasörü onaylı taban çizgisidir; **değiştirme**. Değişiklik ancak bir değişiklik talebiyle (CR, `07_Defect_Management/`) ve kullanıcının onayıyla yapılır.
- **Gizli bilgi yok:** API anahtarı, parola, token, şifreleme anahtarı asla koda veya repoya girmez; `.env` (gitignore'da) ve `.env.example` (sahte değerler) kullanılır. Repo public'tir.
- **Zaman:** Tüm zamana bağlı mantık enjekte edilen `Clock` üzerinden çalışır; `datetime.now()` doğrudan çağrılmaz (C-06). DB'de UTC, iş mantığında Europe/Istanbul (C-04).
- **Dış servisler** yalnızca adaptör arayüzleri üzerinden çağrılır (C-01). Testler hiçbir zaman ağa çıkmaz.
- Kod tanımlayıcıları İngilizce; arayüz metinleri, hata mesajları, dokümanlar ve commit mesajları Türkçe.
- Commit mesajı biçimi: `<tip>: T<id> <özet>` (tip: feat, fix, test, docs, chore, refactor). Gereksinim ID'si varsa gövdeye yaz.
- `main` dalında çalışılır; her görev sonunda commit + push. **Force push, `git reset --hard`, geçmiş yeniden yazma yasak.**
- Kullanıcının yapması gereken işler (`[KULLANICI]`): şifre/sudo gerektiren kurulumlar, hesap açma, token oluşturma. Bunları kendin yapmaya çalışma; adım adım anlat ve bekle.

## 8. Sık kullanılan komutlar

Repo kökünden:

```bash
tools/dev.sh                     # backend (8000) + frontend (5173) birlikte
tools/check.sh                   # tüm otomatik kontroller — görev kapatmadan önce zorunlu
tools/check.sh backend           # yalnızca backend (veya: frontend)
cd 03_Application/backend && uv run pytest -k <ad>      # tek test
cd 03_Application/backend && uv run alembic upgrade head
cd 03_Application/backend && uv run python -m app.cli create-admin --email admin@aivo.test
cd 03_Application/backend && uv run python ../../tools/seed_demo.py   # manuel test için demo verisi
```
