# CLAUDE.md — AIVO proje hafızası

Bu dosya her Claude Code oturumunda otomatik okunur. Projenin ne olduğunu, nasıl çalışılacağını ve nerede kalındığını bulmanın yolunu tarif eder. **Kullanıcıyla Türkçe konuş.** Kullanıcının teknik geçmişi sınırlı: kısa, sade ve örnekli anlat.

## 1. Proje bir bakışta

**AIVO**: KOBİ'ler (kafe, butik, kuaför…) için marka profiline göre yapay zekâ ile kısa dikey video (1080×1920 MP4) üreten, videoları tek tek veya **içerik serisi** hâlinde, **onay akışıyla** YouTube Shorts / TikTok / Instagram Reels'e **zamanlanmış** olarak yayınlayan web uygulaması. Yazılım Doğrulama ve Geçerleme dersi projesi; iki kişilik ekip (Aşama 2: geliştirme + QA). Repo: https://github.com/enesalpaslan/aivo (public).

- **Teknoloji:** Backend Python 3.12 + FastAPI + SQLAlchemy 2 + Alembic + SQLite; frontend React + Vite + TypeScript; testler pytest / Vitest; video FFmpeg.
- **Dış servisler:** v1.0'da **hepsi mock/sandbox** (ücretsiz, deterministik). Gerçek LLM v1.1'de, kullanıcının kendi API anahtarıyla (bkz. `03_Application/DECISIONS.md` K-03).
- **v2.0 (CR-03, Faz 20–26):** yeni arayüz, Google ile gerçek video hattı (video başına < 1 $), YouTube + Instagram + TikTok'a gerçek yayın, YouTube trend ajanı. Mock'lar yalnızca test ve deneme modu için (K-79…K-84).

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
   - **"Bekleyen manuel test" doluysa** o 🧪 testi Bölüm 5'e göre **kendin** yürüt (veya kaldığı yerden tamamla). Test geçmeden kapıdan sonraki görevlere geçme.
   - "Açık sorunlar" varsa önce onları değerlendir.
4. `GELISTIRME.md` §3'te **işaretlenmemiş (`- [ ]`) ve başkası tarafından sahiplenilmemiş ilk görevi** bul. `- [~]` (ertelendi) maddeleri atla. Kullanıcıya tek cümleyle "Sıradaki görev: T5.3 — AI ile senaryo üretimi" de ve başla.
5. Görevi Bölüm 4'teki döngüyle yap. Bir görev bitince **durmadan** sıradakine geç. 🧪 kapılar dâhil her şeyi kendin yaparsın; **yalnızca** şu durumlarda dur:
   - görev `[KULLANICI]` etiketli (yalnızca bir insanın yapabileceği iş: şifre/sudo, gerçek API anahtarı girme, gerçek kişilerle kullanılabilirlik testi),
   - otomatik kontroller veya bir 🧪 tarayıcı testi 3 düzeltme denemesinde geçmiyor,
   - tarayıcı aracı çalışmıyor (Bölüm 5.3'teki yedek de çalışmıyorsa),
   - yapılacak iş `01_Requirements/`'ı değiştirmeyi, veri silmeyi veya güvenlik kuralını gevşetmeyi gerektiriyor,
   - kullanıcı başka bir şey istedi.

   **Belirsizlikte durma:** SRS'te açıkça yazmayan bir nokta çıkarsa SRS'in geri kalanıyla en tutarlı, en dar yorumu seç; `03_Application/DECISIONS.md`'ye `VARSAYIM` etiketiyle yaz (ne, neden, alternatif); `GELISTIRME.md` §2'ye "kullanıcı gözden geçirmeli: K-xx" notu düş ve devam et.

### 3.1. Döngü modu (`/loop kaldığımız yerden devam et`)

Kullanıcı süreci `/loop` ile başlattıysa (oturum kendi kendini yeniden uyandırıyorsa) aynı protokol uygulanır, şu farklarla:

- Her uyanışta mümkün olduğunca çok görev bitir (🧪 tarayıcı testleri dâhil); durma koşulu yoksa bir sonraki uyanışı **kısa** aralıkla (60–120 sn) planla.
- **Durma koşuluna gelindiğinde** (Bölüm 3 madde 5'teki liste):
  1. Kullanıcıya neyin beklendiğini kısa ve adım adım yaz, `GELISTIRME.md` §1'i (Şu anki görev: "BEKLİYOR — <neden>") güncelleyip push et.
  2. Bilgisayarda bildirim gönder (PushNotification aracı varsa): "AIVO: <görev> seni bekliyor".
  3. Sonraki uyanışı **uzun** aralıkla (1800 sn) planla, `noop: true`.
  4. Sonraki uyanışlarda kullanıcıdan yeni bir cevap yoksa **hiçbir şey yapma** (bekleyen işten sonraki görevlere geçmek yasak), tekrar uzun aralıkla bekle. Kullanıcı cevap verince normal akışa dön.
- Aynı bekleme için bildirimi en fazla bir kez gönder; her uyanışta tekrar etme.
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

### 4.1. Kalite çıtası (v2.0, kullanıcının açık isteği)

Kullanıcı 21.12.2026'da şunu istedi: "Dümenden olmasın hiçbir şey… Her şey güzel gözüksün ve mantıklı olsun. Kendi kendine bunları ayarla. Sürekli senden şunu düzelt bunu düzeltmeni istemek istemiyorum." Bu yüzden **"testler yeşil" tek başına bitti demek değildir.** Her v2.0 görevinde ek olarak:

1. **Dümenden yok:** Gerçek modda çalışmayan buton, sahte sayı, "yakında" yazısı, yer tutucu metin/görsel, TODO, işlevsiz menü bırakılmaz. Bir özellik bitmediyse arayüzde **hiç görünmez**. Deneme modunda gösterilen örnek içerik "Deneme modu" diye açıkça etiketlenir.
2. **Kullanıcı gözüyle bak:** UI değiştiyse uygulamayı açıp ekran görüntüsü al ve şu listeyle kendin eleştir: hiç bilmeyen bir esnaf bu ekranda ne yapacağını 5 saniyede anlıyor mu; terimler `03_Application/UI_GLOSSARY.md`'ye uyuyor mu; hizalama, boşluk, yazı boyutu tutarlı mı; dar (375 px) ve geniş ekranda bozulma var mı; boş, yükleniyor ve hata durumları tasarlanmış mı; konsolda hata yok mu. Beğenmediğin her şeyi **aynı görevde** düzelt.
3. **Çıktıya bak:** Video, ses, senaryo, açıklama, trend fikri üreten görevlerde üretilen örneği gerçekten incele (videodan kareler çıkar ve görüntüye bak, metni oku): Türkçe doğru mu, markaya uygun mu, altyazı okunuyor mu, görsel 9:16 ve kaliteli mi, ses senkron mu. "Paylaşılmaya utanılmayacak" düzeyde değilse istemi/kurguyu düzelt.
4. **Mantık:** Akış gerçek kullanımda anlamlı mı (ör. hesap bağlamadan paylaşım butonu yerine "Önce hesabını bağla" yönlendirmesi). Kararsız kalınan tasarım noktalarında sade ve yaygın uygulamalardaki (Canva, CapCut, Buffer) alışılmış çözümü seç, `DECISIONS.md`'ye yaz, kullanıcıya sorma.
5. **Faz sonu öz denetim:** Her v2.0 fazının sonundaki `🔍 Öz denetim` görevinde fazın tüm ekranları ve çıktıları baştan bu listeyle gözden geçirilir; bulunan her kusur düzeltilir (yapılamıyorsa `Defect_Log.md`). Kanıt (ekran görüntüleri / video kareleri) `06_Validation/evidence/`'a konur.

Kullanıcıya yalnızca Bölüm 3 madde 5'teki durma koşullarında gidilir; tasarım ve kalite kararları için gidilmez.

## 5. 🧪 Tarayıcı kabul testleri (Claude kendisi yürütür)

`GELISTIRME.md` §3'teki `🧪 MT-xx` maddeleri, kritik bir bileşen web sitesinde kullanılabilir hâle geldiğinde **gerçek bir tarayıcıda, bir kullanıcı gibi** denenmesi gereken noktalardır. Bu testleri **Claude kendisi** yürütür; kullanıcıya "git test et" denmez (istisna: `[KULLANICI]` etiketli MT'ler). Adımlar ve beklenen sonuçlar `06_Validation/MANUAL_TESTS.md`'dedir.

### 5.1. Yürütme

1. Kapıdan önceki tüm görevlerin `[x]` ve `tools/check.sh`'in yeşil olduğundan emin ol.
2. `GELISTIRME.md` §1 → "Bekleyen manuel test" alanına MT ID'sini yaz, commit + push et.
3. Uygulamayı başlat: `tools/dev.sh`'ı Bash'te **arka planda** çalıştır (MT gerektiriyorsa `TEST_MODE=true tools/dev.sh`), `curl -sf localhost:5173/api/health` ile hazır olmasını bekle. Gerekiyorsa demo veriyi kur (`tools/seed_demo.py`).
4. Tarayıcı aracını aç (Bölüm 5.3), **yeni bir sekme** oluştur ve `http://localhost:5173`'e git.
5. `MANUAL_TESTS.md`'deki adımları sırayla uygula. Her adımdan sonra sayfayı oku (`read_page` / `get_page_text`, gerekiyorsa ekran görüntüsü) ve **beklenen sonuçla karşılaştır**. Tarayıcı konsolunda hata var mı bak. Bir adımın "beklenen"i API veya veritabanı durumu gerektiriyorsa `curl` veya test betiğiyle doğrula.
6. Mümkünse testin tamamını GIF olarak kaydet (`gif_creator`, ad: `MT-xx_<kısa-ad>.gif`) ve `06_Validation/evidence/`'a koy; kaydedilemiyorsa metin kanıtı yeterlidir.
7. Açtığın sekmeleri kapat, arka plandaki `dev.sh`'ı durdur.

### 5.2. Sonuç

`06_Validation/MANUAL_TESTS.md`'deki sonuç tablosuna yaz: tarih, `Claude (Chrome)` veya `Claude (yerleşik tarayıcı)`, Geçti/Kaldı, **her adım için gözlenen sonuç** (kısa), kanıt dosyası.
- **Geçti:** MT maddesini `[x]` yap, "Bekleyen manuel test"i temizle, commit + push, **durmadan** sıradaki göreve geç.
- **Kaldı:** Her sorunu `07_Defect_Management/Defect_Log.md`'ye `D-xxx` olarak kaydet (Bölüm 6.1), kapının hemen önüne `T<faz>.F<n> — Düzelt D-xxx: <sorun>` görevi ekle, düzelt (önce sorunu yakalayan otomatik test), aynı MT'yi baştan tekrar yürüt. **3 düzeltme turunda geçmezse dur** ve kullanıcıya bildir (Bölüm 3.1).
- Testin kendisi SRS'e göre yanlışsa (adım hatalı yazılmışsa) adımı düzelt, `DECISIONS.md`'ye gerekçesini yaz; testi gevşeterek geçirmek yasak.

### 5.3. Hangi tarayıcı?

- **Öncelik: Claude in Chrome** (`mcp__claude-in-chrome__*`). Araçları tek bir ToolSearch ile yükle (`tabs_context_mcp, tabs_create_mcp, navigate, computer, read_page, find, form_input, get_page_text, read_console_messages, gif_creator, tabs_close_mcp`), önce `tabs_context_mcp`, sonra kendi yeni sekmen. Kullanıcının kendi sekmelerine dokunma.
- **Yedek: yerleşik tarayıcı** (`mcp__Claude_Browser__*`). Chrome eklentisi bağlı değilse veya yanıt vermiyorsa bununla devam et; §2'ye not düş. İki ayrı oturum gereken adımlarda (ör. MT-14: yönetici + işletme aynı anda) biri Chrome'da, diğeri yerleşik tarayıcıda açılır.
- `preview_start` Masaüstü klasörüne erişemediği için kullanılmaz (§2 notu).
- Uygulamada tarayıcının yerel `alert/confirm/prompt` pencereleri **kullanılmaz** (otomasyonu kilitler); onaylar uygulama içi pencerelerle yapılır (ARCHITECTURE §9).
- Sadece `localhost` üzerinde çalış; test sırasında başka sitelere gitme. Test hesapları yalnızca `.env`'deki `DEMO_*` değerleri veya test içinde üretilen sahte hesaplardır.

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
- Kullanıcının yapması gereken işler (`[KULLANICI]`): şifre/sudo gerektiren kurulumlar, hesap açma, token oluşturma, gerçek API anahtarı girme, gerçek kişilerle kullanılabilirlik testi. Bunları kendin yapmaya çalışma; adım adım anlat ve bekle.
- İzin istemleri (permission prompt) ve tarayıcı site izinleri kullanıcıya aittir: Claude bunları kendisi onaylamaz, izin ayarlarını değiştirmez. Bir izin bekleniyorsa kullanıcıya bildir ve bekle.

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
