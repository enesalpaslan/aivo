# AIVO — Kurulum ve otomatik test koşusu (12.12.2026)

Commit: `b8c7c92` · Testleri yapan: Claude · İlgili hatalar: D-007, D-008, D-009 (`07_Defect_Management/Defect_Log.md`)

Testler bir ekip üyesinin Windows bilgisayarında (Claude'un Linux çalışma ortamında), bulut ortamında ve VMware'deki Ubuntu'da koşturuldu. Kod, projenin satır sonları düzeltilmiş bir kopyasıydı. Aynı testler karşılaştırma için bulut ortamında da tek seferde çalıştırıldı.

> Bu rapor **kullanılabilirlik testinin (NFR-07) sonucu değildir.** O test gerçek katılımcılarla yapılmalıdır. Buradakiler otomatik kontroller ve moderatörün deneme turudur.

## 1. Özet

| Alan | Sonuç |
|---|---|
| Kurulum (`.env`, `uv sync`, `npm ci`, `alembic`, `seed_demo.py`, `tools/dev.sh`) | ✅ Çalışıyor (Windows kopyasında satır sonları düzeltilince); VMware Ubuntu'da temiz `git clone` ile sorunsuz, uygulama tarayıcıda açıldı ve G1–G3 turu el ile tamamlandı |
| Backend statik kontroller (ruff lint, ruff format, mypy, bandit) | ✅ Hepsi geçti |
| Backend testleri (pytest) | ⚠️ 1.993 geçti, **5 başarısız** (zamana bağlı test hatası, bkz. 3.2) |
| Kod kapsama (saat sabitlenerek) | ✅ Satır %99, dal ≈ %99,9 (eşik: %80 / %70) |
| Frontend (oxlint, prettier, tsc, vitest, vite build) | ✅ Hepsi geçti (vitest: 20 dosya, 235 test) |
| Gizli bilgi taraması | ✅ Temiz; `.env` git tarafından yok sayılıyor |
| G1–G3 akışı (API üzerinden, Windows bilgisayarında) | ✅ Uçtan uca tamamlandı, 1080×1920 30 sn video üretildi |
| G1–G3 akışı (tarayıcıyla, bulut ortamında) | ✅ Uçtan uca tamamlandı |

## 2. Yapılanlar

1. `.env` dosyası oluşturuldu ve iki gizli anahtar üretildi (rehber bölüm 4). Dosya git'e eklenmez.
2. Projenin bir kopyası alınıp satır sonları düzeltildi. Bağımlılıklar kuruldu, veritabanı ve demo hesaplar oluşturuldu.
3. `tools/check.sh` adımları tek tek çalıştırıldı. Tek seferlik koşu ortam tarafından yarıda kesildiği için pytest dosya gruplarına bölünerek koşturuldu.
4. Uygulama `tools/dev.sh` ile başlatıldı: API `/api/health` → `ok`, arayüz `5173` → 200.
5. Görev kartlarındaki bilgilerle G1 → G2 → Instagram bağlama → G3 akışı API üzerinden çalıştırıldı. Bu ortamda tarayıcı indirmeye izin olmadığı için arayüz turu bulut ortamında yapıldı.

## 3. Bulgular

### 3.1 (D-007) Proje dosyaları Windows satır sonlarıyla (CRLF) kayıtlı — **kurulumu engelliyor**

- Belirti: `bash tools/dev.sh` → `$'\r': command not found` ve `set: pipefail: invalid option name`. Uygulama açılmıyor.
- Kapsam: Git'te "değişmiş" görünen 387 dosyanın hepsi bundan kaynaklanıyor. İçerikte gerçek bir değişiklik yok.
- Çözüm (öneri): WSL içinde projeyi yeniden indirmek en temizi:
  `cd ~ && git clone https://github.com/enesalpaslan/aivo.git`
  Mevcut klasörü düzeltmek için WSL'de: `git config core.autocrlf input && git checkout -- .`
  Kalıcı çözüm için repoya `*.sh text eol=lf` satırını içeren bir `.gitattributes` eklenmesi önerilir.

### 3.2 (D-009) `tests/api/test_approval_api.py` — 5 test günün saatine göre başarısız oluyor

- Başarısız testler: `test_approve_then_second_call_state_invalid`, `test_reject_removes_topic`, `test_window_closed_after_clock_advance`, `test_clock_advance_expires_and_requeues`, `test_approval_deadline_and_seconds_left`.
- Neden: Testlerdeki `FakeClock` gerçek saatle başlıyor ve seri saati 18:00 sabit. Onay penceresi yayından 60 dk önce kapandığı için (BR-17) testler **İstanbul saatiyle 17:00–18:00 arasında** çalıştırılınca onay süresi zaten dolmuş oluyor.
- Kanıt: Saat 09:00'a (İstanbul) sabitlenince 5 test de geçti. Windows bilgisayarında ve bulutta sonuç aynıydı (17:3x'te koşturuldu).
- Öneri: `_pending_post` / `_seed` saatini sabit bir zamana bağlamak, örneğin `FakeClock(datetime(..., 6, 0, tzinfo=UTC))`.

### 3.3 (D-008) Kullanılabilirlik testi: 2. katılımcıdan itibaren Instagram bağlama hata veriyor — **test protokolünü engelliyor**

- Belirti: Deneme izin sayfasındaki "Sahte hesap adı" varsayılan olarak herkes için `aivo_demo`. İlk katılımcı bağladıktan sonra aynı veritabanında başka bir kullanıcı **İzin ver** dediğinde "Bu sosyal medya hesabı zaten bağlı." (409 `ACCOUNT_ALREADY_CONNECTED`) uyarısı çıkıyor.
- Kanıt: Windows bilgisayarında iki kullanıcıyla denendi. İlki bağlandı, ikincisi 409 aldı. Hesap adı farklı verildiğinde iki kullanıcı da bağlanabildi.
- Etkisi: Rehber tüm oturumlarda aynı veritabanının kullanılmasını söylüyor. Bu durumda K2, K3… G3'ün ön koşulunu tamamlayamaz.
- Moderatör için geçici çözüm: Ön koşul adımında katılımcıdan **İzin ver**'e basmadan önce "Sahte hesap adı" kutusuna kendi kodunu yazmasını isteyin (`k2_kafe`, `k3_kafe`…). Bu adım süreye ve yardıma sayılmıyor. Diğer seçenek: her oturumdan önce veritabanını sıfırlamak.

### 3.4 Kartlar ile arayüz arasındaki farklar (gözlemde dikkat edilecekler)

- G2 ve G3'te **"Ses" ve "Görsel stil" zorunlu**, ama kartlar bunu söylemiyor (G2: "diğer ayarlar size kalmış"). Seçmeyen katılımcı "Ses seçin." ve "Görsel stil seçin." uyarısı alır; kurala göre hata sayılır.
- Konu kutusunda **Enter** konuyu eklemiyor, yalnızca "Konu ekle" düğmesi ekliyor.
- Rehberde "Senaryo üret" yazıyor, düğmenin adı **"AI ile senaryo üret"**. Kartta "videoların sonunda gösterilecek çağrı" geçiyor, formdaki alanın adı **"Kapanış çağrısı"**.

## 4. Bu raporun kapsamadığı şeyler

- Uygulama Windows'ta yerel olarak (Git Bash) henüz denenmedi.
- MT-16 yapılmadı: adım 4'ün istediği `v1.0.0` sürümü (T17.7) henüz yayınlanmadı. GitHub Actions'ta `b8c7c92` için CI başarılı.
- Kullanılabilirlik testi (NFR-07) yapılmadı; gerçek katılımcı gerektirir.
