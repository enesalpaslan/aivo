# AIVO — Mimari ve Kod Kuralları

Kod yazmadan önce okunur. Burada yazmayan bir konuda karar alınırsa `03_Application/DECISIONS.md`'ye eklenir ve gerekiyorsa bu dosya güncellenir.

## 1. Genel görünüm

```
Tarayıcı (React + Vite, :5173)
   │  JSON / Bearer token  (/api/* → proxy)
   ▼
FastAPI uygulaması (:8000) ──────────────┐
   │ routers → services → models         │ aynı süreçte
   │                                     ▼
   │                        Worker + Zamanlayıcı (thread)
   │                          • render işleri
   │                          • vadesi gelen yayınlar (FR-12)
   │                          • seri çalıştırmaları (FR-18)
   │                          • onay süresi dolumu (FR-19c)
   ▼                                     │
SQLite (WAL)  ◄──────────────────────────┘
   │
media/ (videolar, ses, görseller)        Adaptörler (mock / sandbox / ileride gerçek)
```

- **Tek süreç, tek makine** (SRS 2.4). Ayrı Redis/Celery yok: iş kuyruğu veritabanındaki `jobs` tablosudur. Böylece yeniden başlatmada hiçbir iş kaybolmaz (NFR-06) ve kurulum basit kalır.
- SQLite yeterlidir. Gerekirse `DATABASE_URL` değiştirilerek PostgreSQL'e geçilebilir; SQLite'a özgü SQL yazılmaz.

## 2. Klasör yapısı

```
(repo kökü — ders yönergesinin aşama numaralı yapısı; ayrıntı: CLAUDE.md §2)
GELISTIRME.md            # görev listesi + ilerleme
01_Requirements/ … 08_Final_Assessment/   # aşama klasörleri
tools/                   # check.sh, dev.sh, seed_demo.py, seed_reference.py, traceability.py, perf/
media/  logs/            # çalışma zamanı çıktıları (kökte, gitignore)
03_Application/
  ARCHITECTURE.md  DECISIONS.md
  backend/
    app/
      main.py              # FastAPI uygulaması, router kaydı, başlangıç/kapanış (worker, kurtarma)
      cli.py               # create-admin vb. komutlar
      config.py            # Settings (pydantic-settings), platform profilleri yükleyici
      enums.py             # katmanlar arası paylaşılan enum'lar (Platform …)
      db.py                # engine, session, Base
      clock.py             # Clock, SystemClock, FakeClock, saat dilimi yardımcıları
      errors.py            # AppError, hata kodu kataloğu, Türkçe mesajlar, işleyiciler
      security.py          # bcrypt, AES-GCM, oturum belirteci
      logging.py           # log yapılandırması + maskeleme
      deps.py              # ortak bağımlılıklar (current_user, require_*, get_owned_or_404, clock)
      models/              # SQLAlchemy modelleri (dosya başına bir varlık grubu)
      schemas/             # Pydantic istek/yanıt şemaları
      routers/             # HTTP katmanı — yalnızca girdi/çıktı ve yetki; iş mantığı YOK
      services/            # İş mantığı (kurallar, durum geçişleri, karar tabloları)
      rules/               # Saf, yan etkisiz kural fonksiyonları (BR-xx doğrulayıcıları, slot hesabı)
      adapters/
        base.py            # Protocol arayüzleri
        factory.py         # yapılandırmaya (ileride kullanıcıya) göre uygulama seçimi
        mock/              # mock metin, ses, görsel
        sandbox/           # sandbox platform + sahte OAuth sayfası
        ffmpeg/            # gerçek video birleştirici
      jobs/
        queue.py           # jobs tablosu, atomik sahiplenme
        worker.py          # iş döngüsü
        scheduler.py       # periyodik tick (≤ 60 sn)
        recovery.py        # NFR-06 başlangıç kurtarması
    config/
      platform_profiles.yaml   # SRS 5.2 (C-05)
    migrations/            # Alembic
    tests/
      unit/                # saf kurallar, servisler (DB'li ama hızlı)
      api/                 # HTTP üzerinden uç nokta testleri
      integration/         # worker, zamanlayıcı, ffmpeg, yeniden başlatma
      security/            # NFR-03/04/05
      conftest.py
    pyproject.toml
  frontend/
    src/
      api/                 # istemci, uç nokta fonksiyonları, tipler
      components/          # ortak bileşenler
      pages/               # ekranlar (SRS 6.1 listesi)
      hooks/  lib/         # yardımcılar (tarih/İstanbul, hata mesajı sözlüğü)
      routes.tsx  main.tsx
```

## 3. Katman kuralları

- **routers/**: şema doğrulama, bağımlılıklar (yetki, sahiplik), servisi çağırma, yanıt şeması. İf-else ile iş kuralı yazılmaz.
- **services/**: kuralları uygular, durum değiştirir, bildirim üretir, iş kuyruğuna iş ekler. `Clock` ve adaptörleri parametre/bağımlılık olarak alır; global durum kullanmaz.
- **rules/**: veritabanına ve saate dokunmayan saf fonksiyonlar (ör. `validate_caption(text, hashtags, profile)`, `contains_banned_word(text, words)`, `next_slots(days, time, after)`). Sınır değer testlerinin çoğu burada.
- Durum makineleri (proje, yayın, seri, konu) her biri **tek bir modülde** izinli geçiş tablosu olarak tanımlanır; durum alanı yalnızca bu modülün fonksiyonlarıyla değiştirilir.
- Bir yayının durumu değiştiğinde konu yaşam döngüsü ve bildirimler **tek bir olay fonksiyonu** üzerinden tetiklenir (ör. `on_post_status_changed`), dağınık çağrılar yapılmaz.

## 4. Zaman (C-04, C-06, C-07)

- `datetime.now()`, `date.today()`, `time.time()` iş mantığında **yasak**; her yerde `clock.now()` (UTC, timezone-aware).
- DB'de UTC saklanır. İstanbul'a çevirme yalnızca: takvim ayı (BR-03), seri slotları (BR-14/16), API'de kullanıcının girdiği yerel zamanın yorumlanması ve arayüz gösterimi.
- API zamanları ISO 8601, ofsetli döner (`2026-12-08T15:00:00Z`).
- Test modu (`TEST_MODE=true`) uygulamanın saatini `FakeClock` yapar; `/api/test/clock/advance` ileri alır. Kapalıyken `/api/test/*` 404'tür ve saat `SystemClock`'tur.

## 5. Adaptörler (C-01, SRS 6.3)

- Her dış servis için `adapters/base.py`'de bir Protocol. Servisler yalnızca bu arayüzü görür.
- `factory.py` uygulamayı seçer: v1.0'da yapılandırmaya göre (`ADAPTER_MODE`), v1.1'de **kullanıcıya göre** (anahtarı varsa gerçek LLM). Bu yüzden fabrika fonksiyonları `user` parametresi alabilecek biçimde yazılır.
- Mock'lar deterministiktir: aynı girdi → aynı çıktı. Rastgelelik gerekiyorsa girdiden türetilmiş tohum kullanılır.
- Hata enjeksiyonu: `FaultInjector` (zaman aşımı, 5xx, geçersiz çıktı, yasaklı kelime içeren çıktı, sandbox yayında "sıradaki N çağrı" kuyruğu). Testler fikstürle, manuel test yapılandırmayla açar.
- Zaman aşımları: LLM 30 sn, platform 60 sn, render işi toplam 10 dk.
- Gerçek ağ çağrısı yapan hiçbir kod testlerde çalışmaz.

## 6. Hata yönetimi (SRS 6.5, NFR-05)

- Tüm beklenen hatalar `raise AppError("SCHEDULE_CONFLICT", fields={"scheduled_at": "SCHEDULE_CONFLICT"})`. HTTP kodu ve Türkçe mesaj katalogdan gelir; kod içinde HTTP numarası yazılmaz.
- Yanıt biçimi her zaman: `{"error": {"code", "message", "fields"}}`.
- Karar tabloları (SRS 5.3, 5.5) koşul sırası korunarak, **ilk sağlanmayan koşulun kodu** dönecek şekilde sıralı kontrol fonksiyonlarıyla yazılır.
- Frontend aynı kodu kendi Türkçe mesaj sözlüğünde karşılar; `fields` varsa ilgili alanın yanında gösterir.

## 7. Güvenlik (NFR-03, NFR-04)

- Parola: bcrypt maliyet 12. Oturum belirteci: rastgele 32 bayt, istemciye düz, DB'de SHA-256 özeti; 60 dk; çıkışta silinir.
- Platform belirteçleri (ve v1.1'de LLM anahtarları): AES-256-GCM, anahtar `ENCRYPTION_KEY`.
- Yanıt şemaları açıkça tanımlanır; model nesnesi doğrudan döndürülmez (gizli alan sızmasın).
- Başka hesabın kaynağı her zaman **404**; rol uyuşmazlığı **403**; kimliksiz **401**.
- CORS yalnızca geliştirme kökenine açık.

## 8. Bilinen tuzaklar

- **Türkçe harf dönüşümü:** Python'da `"İ".lower()` → `"i̇"` (noktalı birleşik karakter), `"I".lower()` → `"i"` (Türkçede `ı` olmalı). BR-13 ve BR-15 karşılaştırmalarında `rules/text.py`'deki `tr_casefold()` kullanılır: önce `İ→i`, `I→ı`, sonra `lower()`. Testlerde "İSTANBUL", "Işık", "ılık" örnekleri bulunur.
- **E-posta benzersizliği** de harf duyarsızdır ama e-posta için Türkçe kuralı değil, standart `lower()` kullanılır.
- **SQLite ve eşzamanlılık:** iş sahiplenme `UPDATE ... WHERE status='queued' AND id=?` ile atomik yapılır, etkilenen satır sayısı kontrol edilir.
- **Kırpma:** BR-01 ve BR-15 kırpılmış metin üzerinde; uzunluk karakter (Unicode kod noktası) sayısıdır.
- **Sınırlar dâhildir** (SRS 1.5) aksi yazılmadıkça.
- Altyazı ve kapanış çağrısı FFmpeg filtresiyle değil, Pillow ile karelere çizilir (Homebrew FFmpeg'de `subtitles`/`drawtext` yok; DECISIONS K-23). Türkçe font K-22.

## 9. Frontend kuralları

- Ekran listesi SRS 6.1'dir. Her ekran `pages/` altında bir klasör.
- Sunucu durumu için tek bir veri getirme yaklaşımı (TanStack Query) kullanılır; elle `useEffect` + `fetch` yazılmaz.
- Tüm tarih/saat gösterimi ve girişi Europe/Istanbul; API'ye UTC ISO gönderilir.
- Formlar sunucu hatalarını `fields` üzerinden alan yanında gösterir; genel hata üstte bir uyarı kutusunda.
- Metinler Türkçe; erişilebilirlik için form alanlarında `label`.
- **Tarayıcı otomasyonu uyumu (CLAUDE.md §5):** `window.alert/confirm/prompt` kullanılmaz — tarayıcı otomasyonunu kilitler; onay ve uyarılar uygulama içi pencere (modal) bileşeniyle yapılır. Önemli butonlar, form alanları ve durum metinleri erişilebilir ad (`label`, `aria-label`, görünür metin) taşır; otomasyonun güvenilir bulması gereken öğelere `data-testid` verilir.
