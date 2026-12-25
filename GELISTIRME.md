# AIVO — Geliştirme Planı ve İlerleme

Bu dosya projenin **tek görev listesi ve ilerleme kaydıdır**. Claude Code her oturumun başında §1–§2'yi okur, §3'te işaretlenmemiş ilk görevden devam eder ve her görev sonunda bu dosyayı günceller (bkz. `CLAUDE.md`).

**İçindekiler:** §1 Durum özeti · §2 Açık sorunlar ve notlar · §3 Görev listesi · §4 Oturum günlüğü

## 1. Durum özeti

| Alan | Değer |
|---|---|
| Aktif faz | Faz 26 — v2.0 sürümü (tamamlandı) |
| Şu anki görev | — (**proje kapatıldı, 25.12.2026**; aktif geliştirme yok) |
| Son biten görev | T26.4 v2.0 sürümü: statik analiz, test raporu, izlenebilirlik, sürüm notları, final rapor, test rehberi; `v2.0.0` etiketi |
| Sıradaki görev | — |
| Bekleyen manuel test | — |
| Sürüm | **`v2.0.0` (23.12.2026)**; önceki `v1.0`, `v1.1`, `v1.2.0` |

## 2. Açık sorunlar ve notlar

- **Proje kapatıldı (25.12.2026, kullanıcının isteği):** `.env`'deki Gemini, Pixabay, YouTube ve Instagram anahtarları silindi, `ADAPTER_MODE=mock` yapıldı. Uygulama yalnızca deneme modunda açılır; gerçek mod için yeni anahtar gerekir (`06_Validation/Platform_Setup.md`). README proje tanıtımı olarak yeniden yazıldı, görselleri `.github/assets/` içinde.

- **Windows'ta açma (23.12.2026, tigergetir için):** `git pull` → `cd 03_Application/backend && uv sync` → `tools/dev.sh` (Git Bash) ya da `tools\dev.ps1`. Gizli değerler repoda yok; `.env`'deki gerçek mod satırlarını Malik özelden paylaşır (`ADAPTER_MODE=real`, `GEMINI_API_KEY`, `YOUTUBE_*`, `INSTAGRAM_APP_ID/SECRET/CONFIG_ID`; `.env.example`'a bak). Veritabanı (`aivo.db`), bağlı hesaplar ve videolar **her bilgisayarda ayrıdır**: hesaplar o bilgisayarda yeniden bağlanır. YouTube: Google hesabın OAuth "Test users" listesinde olmalı (dönüş `http://localhost:5173/...`, her bilgisayarda çalışır). Instagram: dönüş adresi https tünel ister; Malik'in ngrok alanı aynı anda iki bilgisayarda açılamaz → ya kendi ngrok hesabın + Meta yapılandırmasının **Redirect URL** listesine kendi adresin + `.env`'de kendi `PUBLIC_BASE_URL`, ya da Instagram satırlarını boş bırak (uygulama yalnızca YouTube ile açılır). Gemini kredisi ortak (≈ 0,64 $/video).
- **T25.2 (23.12.2026):** Meta yeni uygulamalarda "Instagram girişi"ni kapattı → birleşik giriş (K-122, `Platform_Setup.md` §2). Bağlarken Facebook değil **Instagram ile giriş** seçilmeli. Instagram belirteci süresiz; YouTube belirteci saatlik kendini yeniler (Google "Testing" modunda yenileme kimliği 7 günde düşer → "Yeniden bağla").
- **Gerçek mod (22.12.2026):** Gemini API ön ödemeli kredi (Tier 1) ile çalışıyor; kredi biterse görsel/klip 402 döner (`prepayment credits are depleted`) → kullanıcı AI Studio'dan kredi yüklemeli. Video ≈ 0,64 $.
- **Devir (22.12.2026 ≈ 01:05) kapandı:** T22.6'nın kalanları Malik'in oturumunda bitti (K-103). Bu Mac'te (M1, 8 GB) tam pytest paralel hâlde ≈ 10,5 dk; geliştirirken yalnızca ilgili test dosyalarını `-n 4` ile koş.

- **Windows geliştirme ortamı (21.12.2026, tigergetir):** uv ve FFmpeg winget ile kuruldu (`%LOCALAPPDATA%\Microsoft\WinGet\Links`; `check.sh`/`dev.sh` bu klasörü PATH'e kendisi ekler), `.env` kökte (`FONT_PATH=C:/Windows/Fonts/arial.ttf`). `dev.sh` Git Bash'te çalışıyor (`lsof` yoksa `/dev/tcp` ile port denetimi), **ama** (1) uvicorn `--reload` Windows'ta backend değişikliğini almıyor → backend kodu değişince sunucuyu yeniden başlat; (2) arka plandaki `dev.sh` durdurulunca python/node alt süreçleri açık kalabiliyor → `Get-NetTCPConnection -LocalPort 8000,5173` ile sahibini bulup `taskkill /PID <üst süreç> /T /F`. Tam `check.sh` bu makinede ≈ 8 dk. Konsolda Türkçe karakter için `PYTHONIOENCODING=utf-8`.


- **Kullanıcı gözden geçirmeli: K-97, K-100** (Pixabay yalnızca ayarla seçilen görsel kaynağı; Google görseli başarısız olursa otomatik stok fotoğrafa düşülmez).
- **Test süresi (K-102):** hareketli kurgu render testlerini yavaşlattı; `check.sh` artık pytest-xdist ile paralel (bu Windows makinede tam pytest ≈ 8,5 dk, tek başına ≈ 13 dk). Daha da hızlandırmak için testlerde hafif render ayarı düşünülebilir.
- **Faz 22 API biçimi (K-96):** görsel ve klip `POST https://generativelanguage.googleapis.com/v1beta/interactions` (`Api-Revision: 2026-05-20` başlığı), metin/TTS eski `models/{m}:generateContent` ile çalışmaya devam ediyor. T22.3 açılış klibi artık Veo değil Gemini Omni (`gemini-omni-1.2-flash`; klip kendi sesini üretir, kurguda kapatılmalı). Görevlerdeki "Veo"/"Imagen" adları bu modellerle okunmalı.
- **Gerçek modda sahne görselleri (T21.5 gözlemi):** Pixabay stok araması konuyla zayıf eşleşebiliyor (Sevgililer Günü gül videosunda dizüstü bilgisayar fotoğrafı çıktı). Faz 22'de Google görsel üretimine geçince T22.x çıktı denetiminde mutlaka kontrol et.
- **Arayüz v2 (T21.1–T21.2):** Metinler `03_Application/UI_GLOSSARY.md`'den (K-87). Yeni ekranlar `src/ui/` bileşenlerini (`Button`, `Card`, `PageHeader`, `StatusPill`, `Stepper`, `HelpTip`…) ve `src/styles/tokens.css` belirteçlerini kullanır; sabit renk yazılmaz. Adresler v2 (`/videolar`…); eski adresler `components/legacyRoutes.ts` ile yönlenir, OAuth dönüşü `/sosyal-hesaplar/geri-donus` değişmez. Menü `components/menus.ts` (`secondary` → dar ekranda "Daha fazla"). Ekranların içeriği T21.3–T21.8'de yenilenecek; o zamana kadar eski sınıflar belirteçlerle boyanmış hâlde çalışır.
- **SRS v2.0 (T20.2):** v2.0 işlerinde gereksinim kaynağı `01_Requirements/src/SRS_v2.0.md`. Hata kataloğu testi ve frontend hata sözlüğü testi T22.5'ten beri `SRS_v2.0.md` 6.5'i okuyor (37 kod). Sayısal varsayımlar K-86 (kullanıcı gözden geçirmeli).
- **v2.0 planı (21.12.2026, CR-03, K-79…K-84):** Kullanıcı arayüzün baştan yenilenmesini, tüm üretimin gerçek API'lerle (tek sağlayıcı Google, video başına < 1 $), YouTube + Instagram + TikTok'a gerçek yayın ve YouTube tabanlı trend ajanı istedi. Görevler Faz 20–26. **Anahtar girişi sona bırakıldı:** Faz 20–24 anahtarsız yapılır (sahte HTTP testleri + deneme modu MT'leri); anahtar/hesap isteyen her şey Faz 25'te ([KULLANICI], döngü orada durur). T17.5 ve Faz 18 `[~]` ertelendi (döngü atlar). T17.7 için kullanıcı onayı alındı.
- **Gerçek demo modu (15.12.2026, K-75, CR-02):** `ADAPTER_MODE=real` + `GEMINI_API_KEY` + `PIXABAY_API_KEY` (kök `.env`) → senaryo/açıklama/konu ve ses Gemini'den, görseller Pixabay'den. Kod `app/adapters/real/` (HTTP: stdlib, yalnızca https). Anahtar eksikse uygulama açılmaz. Testler sahte HTTP istemcisiyle (`FakeHttp`, `tests/unit/test_real_adapters.py`); ağa çıkmaz. Model adları `.env`'den (`GEMINI_TEXT_MODEL`, `GEMINI_TTS_MODEL`); Google adları değiştirirse oradan güncelle. Sunum için videoyu önceden üretip sakla (önizleme TTS Türkçede kararsız olabilir). `gemini-flash-latest` 15.12.2026'da 60 sn+ yanıt süresiyle kullanılamaz durumdaydı; Pixabay `Python-urllib` kimliğini engelliyor (K-77). Gemini zaman zaman 503 (aşırı yoğun) döndürüyor: 429/5xx'te 1,5 sn sonra aynı model, sonra yedek model denenir (K-78).
- **Windows (13.12.2026):** Windows kullanıcıları artık sanal makine/WSL kurmaz: `powershell -ExecutionPolicy Bypass -File tools\dev.ps1` (`.env`, bağımlılık, DB, demo verisini ilk seferde kendisi kurar). `.gitattributes` ile satır sonları LF (D-007 → Düzeltildi). `dev.ps1` gerçek bir Windows'ta henüz denenmedi; ekip arkadaşı denemeli. `dev.sh` değişirse `dev.ps1` de güncellenmeli.
- **Tarayıcı testleri (10.12.2026):** 🧪 MT'leri artık Claude kendisi yürütür (CLAUDE.md §5, DECISIONS K-11). Belirsizlikte durulmaz, `VARSAYIM` kaydıyla devam edilir (K-12). Döngüde yalnızca `[KULLANICI]` görevlerinde, 3 turda düzelmeyen hatada veya tarayıcı aracı tamamen çalışmazsa durulur.
- **Klasör yapısı (10.12.2026):** Repo ders yönergesindeki aşama numaralı yapıya taşındı (CLAUDE.md §2, DECISIONS K-10). Kod `03_Application/`, betikler `tools/`. Eski `docs/`, `scripts/`, `backend/`, `frontend/` yolları artık yok.
- Ortam (10.12.2026): Mac M1, 8 GB RAM. Homebrew 7.0, Node 26.15, FFmpeg/ffprobe 9.1, uv 0.13 (Homebrew, `/opt/homebrew/bin`), Python 3.12.16 (uv ile). Sistem Python'u 3.15 — **kullanılmaz**, her şey `uv run` ile.
- Claude'un `preview_start` aracı Masaüstü klasörüne erişemiyor (macOS izni, "Operation not permitted"). Uygulamayı denemek için: `tools/dev.sh`'ı Bash'te arka planda çalıştır, sonra tarayıcı aracıyla `http://localhost:5173`'e git; iş bitince arka plan görevini durdur.
- macOS bash 3.2: betiklerde `wait -n`, ilişkisel dizi gibi bash 4+ özellikleri kullanılmaz.
- T1.1'den itibaren uygulama `.env` olmadan açılmaz (SECRET_KEY, ENCRYPTION_KEY zorunlu). Bu makinede kök `.env` rastgele anahtarlarla oluşturuldu (gitignore'da). Ekip arkadaşı kendi `.env`'ini README §4'teki gibi üretmeli.
- Veritabanı (T1.2): zaman sütunları `Mapped[datetime]` yazılır, otomatik `UtcDateTime` olur (naive datetime reddedilir). Yeni model eklenince `app/models/__init__.py`'de içe aktar ve `cd 03_Application/backend && uv run alembic revision --autogenerate -m "<ad>"` ile göç üret; `test_migrations.py` model–göç uyumsuzluğunu yakalar. Testlerde `db` / `db_engine` fikstürleri temiz bellek-içi DB verir. `tools/dev.sh` başlarken `alembic upgrade head` çalıştırır.
- Saat (T1.3): servisler `Clock`'u parametre alır; router'da `Depends(get_clock)`. Ay hesabı `month_start_utc` / `next_month_start_utc` (İstanbul takvimi, BR-03). `app.state.clock` test modunda `FakeClock`. `test_time_discipline.py`, `app/` içinde `datetime.now(`/`date.today(`/`time.time(` görürse (clock.py hariç) testi düşürür.
- Hatalar (T1.4): yalnızca `raise AppError("KOD", fields=...)`; HTTP kodu/mesaj `app/errors.py` kataloğundan. Katalog testi SRS.md 6.5 tablosunu doğrudan okur. **Kullanıcı gözden geçirmeli: K-13** (405→404 vb. eşleme varsayımı).
- Loglama (T1.5): `logging.getLogger("aivo.<modül>")` kullan; `logs/app.log` JSON satırları. Parola/belirteç/API anahtarı adlı alanlar ve `Bearer` değerleri otomatik `***`. Uvicorn'un kendi (maskesiz) log işleyicileri `configure_logging` ile değiştirilir — erişim logunda sorgu dizesindeki `access_token` vb. de maskelenir.
- Güvenlik (T1.6): `app/security.py` → `hash_password`/`verify_password` (bcrypt 12; testlerde `rounds=4` ile hızlandır), `TokenCipher.from_settings(settings)` ile AES-256-GCM, `new_session_token`/`hash_session_token`. Çözülemeyen şifreli metin `DecryptionError`.
- Arka plan işleri (T1.7): `app.state.jobs` (`JobSystem`). İş eklemek: `enqueue(session, clock, "tür", payload, run_after=..., dedupe_key=...)` çağıranın işleminde. İşleyici: `jobs.register("tür", fn(session, payload))`; periyodik görev: `jobs.add_tick_task(ad, fn(session, now))`; NFR-06 kurtarması: `jobs.add_recovery_hook(ad, fn(session, now))`. Testlerde thread yok (`background_worker=False`); `jobs.run_pending()` / `drain()` ile senkron çalıştır. İşleyicideki hata işi FAILED yapar ve işleyicinin DB değişikliklerini geri alır — yeniden deneme (BR-09) alan mantığında yazılır.
- Bildirimler (T1.8): olayı üreten serviste aynı işlem içinde `notify(session, clock, user_id=..., type=NotificationType.X, related_id=...)`. Bildirim artık var olan bir kullanıcıya bağlı olmalı (yabancı anahtar, T2.1'de eklendi); testlerde önce `User` oluştur.
- Frontend (T1.9): sunucu verisi yalnızca TanStack Query + `apiFetch` (`src/api/client.ts`) ile; hata → `ApiError` (`.message` Türkçe, `.fieldMessage(alan)`), formlarda `<FormField error={err}>`. Yeni ekran: `src/pages/<ad>/` + `src/routes.tsx`. Tarih: `formatDateTime`, `istanbulInputToUtcIso`. Menüdeki henüz olmayan sayfalar şimdilik "Sayfa bulunamadı" gösterir. Hata sözlüğü testi SRS.md'yi `?raw` ile okur.
- Kullanıcı (T2.1): e-posta küçük harfle saklanır (`normalize_email`); kurallar `app/rules/account.py` (`is_valid_email`, `is_valid_password` — BR-11). Kayıt (T2.2): `create_business_user`; yanıt 201 + `UserOut` (K-15, kullanıcı gözden geçirmeli). Giriş/çıkış (T2.3): `services/auth` (`login`, `resolve_session`, `logout`), tablo `auth_sessions` (belirteç özeti); `app/deps.py` → `current_session` (401). **Yetkilendirme (T2.4):** her yeni uç nokta `require_business` / `require_admin` / `current_user` kullanır ve `tests/api/test_access_matrix.py` içindeki `ROLES` tablosuna yazılır (yazılmazsa test kırmızı). Başka hesabın kaydı: `get_owned_or_404(db, Model, id, user)`. API testlerinde kullanıcı/belirteç: `tests/factories.py` (`add_user`, `auth_header`). BR-10 ayrıntıları K-16 (kullanıcı gözden geçirmeli). `services/auth` hata yanıtından önce açıkça commit eder (sayaç kalıcı olsun diye).
- Frontend oturum (T2.5): `auth/session.ts` (`useCurrentUser`, `useLogin`, `useLogout`, `homeFor`), rota korumaları `auth/RequireRole.tsx` (BUSINESS → `/`, ADMIN → `/yonetim`), menüler `components/menus.ts`, istemci doğrulama `lib/validation.ts`. Testlerde fetch taklidi: `src/test/fetchMock.ts` (`mockApi`, `apiError`).
- Marka profili (T3.1): kurallar `app/rules/brand.py` (BR-12), servis `services/brand_profile.py` (`get_profile`, `save_profile`), uç nokta GET/PUT `/api/brand-profile` (yoksa `null`; K-18, kullanıcı gözden geçirmeli). **Proje ve seri oluşturan her uç nokta `Depends(require_brand_profile)` kullanmalı** (409 `BRAND_PROFILE_REQUIRED`; dönen profil AI bağlamı ve BR-13 için kullanılır) ve kendi testinde 409 durumu denenmeli. Sektör/ton enum'ları `app/enums.py` (`Sector`, `Tone`).
- Yasaklı kelime (T3.2): `app/rules/banned_words.py` → `find_violations(text, words)` (konumlu `Violation` listesi), `ensure_no_banned_words({alan: metin}, words)` → `BRAND_WORD_VIOLATION` + `fields`. Türkçe harf: `app/rules/text.py` `tr_casefold`. Kelime sınırı kararları K-19 (kullanıcı gözden geçirmeli). AI çıktısı için 1+2 deneme kuralı (AC-12.6) senaryo/açıklama üretiminde bu modülle yapılacak.
- Marka profili ekranı (T3.4): `pages/brand-profile/`, API kancaları `api/brandProfile.ts` (`useBrandProfile`, `useSaveBrandProfile`, `SECTORS`/`TONES` Türkçe etiketleri), select/textarea için `components/Field.tsx`. Profilsiz hesap Pano'dan `/marka-profili`'ye yönlenir (diğer sayfalar engellenmez; proje/seri uçları zaten 409 verir).
- Adaptörler (T4.1): arayüzler ve veri tipleri `app/adapters/base.py` (Protocol'ler, `BrandContext`, `Script`…, istisnalar; zaman aşımı sabitleri). Fabrika `app.state.adapters` (`AdapterFactory`; router'da `Depends(get_adapters)`), metin adaptörleri `user` alır (v1.1 için). Yeni mock: `app/adapters/mock/<ad>.py` yaz, `app/adapters/mock/__init__.py`'de bir kurucu fonksiyonla `MOCK_BUILDERS`'a ekle (lambda mypy'de tip hatası veriyor). Mock çağrının başında `faults.text_fault(kind)` (zaman aşımı/5xx fırlatır; INVALID_OUTPUT/BANNED_WORD dönerse çıktıyı boz); sandbox yükleme `faults.check_publish()`. Testlerde `faults` fikstürü. Hata kodu çevirisi servis katmanında (K-20, kullanıcı gözden geçirmeli).
- Mock metin (T4.2): `app/adapters/mock/text.py` — `MockScriptGenerator` (süre planı `scene_plan`, K-21), `MockCaptionGenerator` (platform profillerini alır), `MockTopicSuggester`; `publish_text(caption)` SRS'teki "yayın metni"ni üretir (BR-07 uzunluk kontrolünde kullanılabilir). Mock'lar geçersiz çıktıyı **döndürür**, doğrulamaz: FR-06b/BR-07/BR-13 kontrolü servis katmanında yazılmalı. K-21 kullanıcı gözden geçirmeli.
- Mock TTS (T4.3): `app/adapters/mock/speech.py` — sessiz mono 22.050 Hz WAV, süre `speech_duration(text)` = kelime × 0,4 sn (boş metin 1 kelime). INVALID_OUTPUT hatası WAV olmayan dosya + 0 sn döner; render (FR-08) bunu yakalamalı.
- Mock görsel (T4.4): `app/adapters/mock/visual.py` — Pillow ile 1080×1920 PNG; font `find_font(settings.font_path)` (FONT_PATH → macOS Arial → Linux DejaVu; K-22). Altyazı (T4.5) için de aynı font kullanılabilir. INVALID_OUTPUT → 100×100 görsel; render bunu yakalamalı.
- Video birleştirici (T4.5): `app/adapters/ffmpeg/composer.py` `FfmpegVideoComposer.compose(ComposeRequest(scenes, output_path, cta))` → `ComposedVideo(path, duration_s)` (ffprobe, 0,1 sn). Hata: `ComposeError` (geçersiz girdi/FFmpeg), `AdapterTimeout` (10 dk). Altyazı/CTA Pillow ile (K-23). Kare yerleşimi: `render_frame`. Metin satırlama ortak: `app/adapters/text_layout.py`. Uygulama `ffmpeg`'i PATH'te arar (Mac: `/opt/homebrew/bin`).
- Sandbox platform (T4.6): `app/adapters/sandbox/publisher.py` (`SandboxPlatformPublisher`; `make_code(platform, ad)` testte OAuth kodu üretir; `publisher.uploads` yapılan yüklemeler). Onay sayfası `app/routers/sandbox.py` (herkese açık, erişim matrisinde PUBLIC). Fabrika artık uygulama saatini alır: `AdapterFactory.from_settings(settings, clock)`, adaptörde `f.clock`. K-24 kullanıcı gözden geçirmeli.
- Claude in Chrome 10.12.2026 T4.6 kontrolünde ve 11.12.2026 MT-04…MT-08'de bağlı değildi; yerleşik tarayıcıyla devam edildi.
- Adaptör çağrısı (T4.7): servisler adaptörü **her zaman** `app/adapters/guard.py` üzerinden çağırır: `call_ai(gen.generate_script, topic=..., ...)` (30 sn; `AI_SERVICE_UNAVAILABLE` / `AI_INVALID_OUTPUT`), `call_platform(publisher.upload, ...)` (60 sn; sonuç ya başarı ya `PublishError(error_code, transient)` — BR-09). Testte kısa süre için `timeout_s=` verilebilir. Mock'un döndürdüğü kurala aykırı çıktı (boş başlık vb.) yine servis doğrulamasıyla `AI_INVALID_OUTPUT` olmalı (T5.3).
- Proje (T5.1): modeller `app/models/project.py` (`VideoProject`, `Scene`; sahne sırası `position` 1'den başlar, `project.scenes` sıralı ve listeden çıkarılan sahne silinir; senaryo başlığı `script_title`). Durum değişikliği **yalnızca** `app/rules/project_states.py` `next_status(status, ProjectEvent.X)` ile (izinsiz geçiş → `PROJECT_STATE_INVALID`). RENDERED → SCRIPT_READY'deki [aktif yayın yok] koşulu servis katmanında (T9.5).
- Proje oluşturma (T5.2): `POST /api/projects` → 201 + proje (`ProjectOut`, `app/schemas/project.py`). Girdi kuralları `app/rules/project.py` (`validate_project_input`, `duration_bounds` profilden). Kullanıcı gözden geçirmeli: **K-25** (30.0 süresi reddedilir vb.).
- Senaryo (T5.3): kurallar `app/rules/script.py` (`normalize_script`, `script_errors` → `title`/`scenes`/`scenes.<i>.narration` alan anahtarları, `banned_word_fields`); kayıt `app/services/scripts.py` `save_script` (önceki sahneleri siler). T5.4/T5.5 bunları yeniden kullanmalı (T5.4: `manual_script`, `split_paragraphs`; hata alanları `title`/`text`, K-27). T5.5 düzenleme: `services/scripts.edit_script` (K-28; FR-07d aktif yayın kontrolü T9.5'te buraya eklenecek). Proje sahipliği `services/projects.get_project` (başkasınınki 404). Kullanıcı gözden geçirmeli: **K-26**.
- Proje API özeti (T5.2–T5.6, frontend için): `POST /api/projects` (201), `GET /api/projects?status&platform&created_from&created_to&page` → `{items, page, page_size, total}` (K-29), `GET /api/projects/{id}` (sahnelerle), `POST /{id}/script` (AI), `POST /{id}/script/manual` `{title, text}`, `PUT /{id}/script` `{title, scenes:[{narration, visual_description}]}`. Hata alanları: K-25…K-28.
- Kota (T6.1): `RenderJob` (`app/models/render_job.py`, durum QUEUED/RUNNING/SUCCEEDED/FAILED), `services/quota.py` → `get_quota`, `ensure_quota` (render başlatmadan önce çağır; QUOTA_EXCEEDED). `GET /api/me/quota` → `{plan, used, limit, period_start}`. **Kullanıcı gözden geçirmeli: K-30.**
- Render (T6.2): `services/render.py` — `start_render` (durum → kota → RenderJob + RENDERING + `enqueue("render")`), `run_render` (worker; `produce_video` ayrı iş parçacığında, 10 dk sınırı; hata kodları K-31), kayıt `register_render` (`main.py`). Video yolu `project.video_path` media klasörüne göreli (`videos/project_<id>/render_<iş>.mp4`). Proje yanıtında `render_error`. Testte işi çalıştırmak: `client.app.state.jobs.drain()`. Zaman aşımında arka plandaki iş parçacığı bitene kadar çalışmaya devam eder (yetim dosya kalabilir). **Kullanıcı gözden geçirmeli: K-31.**
- Video (T6.3): `GET /api/projects/{id}/video` (`render.video_file`; Range destekli). Frontend `<video src>` Authorization başlığı gönderemez → `apiFetch` ile blob alıp `URL.createObjectURL` kullan (K-32). **Kullanıcı gözden geçirmeli: K-32.**
- Render ekranı (T6.4): `pages/projects/RenderPanel.tsx` (DRAFT dışındaki projelerde; kota `useQuota`, `useStartRender`, RENDERING'de `useProject` 3 sn'de bir sorgular — `RENDER_POLL_MS`; oynatıcı `useVideoUrl` → `apiBlob` + `createObjectURL`). Render hata metinleri `RENDER_ERRORS` (K-31 kodları). Testlerde `URL.createObjectURL` taklit edilmeli (jsdom'da yok).
- Yayın metni (T7.1): `app/rules/caption.py` — `normalize_caption`, `caption_errors(text, hashtags, profile)` (alanlar `text`/`hashtags`/`hashtags.<i>`, K-33), `publish_text`, `is_valid_hashtag`. Mock'taki `adapters/mock/text.publish_text(Caption)` aynı biçimi üretir. T7.2'de BR-13 için `publish_text` sonucu yasaklı kelime kontrolüne verilmeli. **Kullanıcı gözden geçirmeli: K-33.**
- Açıklamalar (T7.2): model `Caption` (`app/models/caption.py`, proje+platform benzersiz; `project.captions` platform adına göre sıralı), servis `services/captions.py` (`generate_captions`, `save_caption`, `banned_fields`). Uçlar `POST /api/projects/{id}/captions/generate`, `PUT /api/projects/{id}/captions/{platform}` `{text, hashtags}` → güncel proje; `ProjectOut.captions: [{platform, text, hashtags}]`. **Kullanıcı gözden geçirmeli: K-34.**
- Açıklama ekranı (T7.3): `pages/projects/CaptionEditor.tsx` (senaryolu, DRAFT olmayan projelerde; düzenleme yalnızca SCRIPT_READY/RENDERED). İstemci BR-07 kopyası `lib/validation.ts` → `captionErrors`, `publishLength`, `parseHashtags`; platform sınırları `PLATFORMS[].captionMax/maxHashtags` (sunucu profiliyle aynı tutulmalı).
- Sosyal hesaplar (T8.1): model `SocialAccount` + `OAuthState` (`app/models/social_account.py`), servis `services/social_accounts.py` (`begin_connect`, `complete_connect`, `connect_account`, `account_status(account, now)` — durum saklanmaz, Clock ile türetilir). Uçlar `GET /api/social-accounts`, `POST /connect` `{platform}` → `{authorization_url}`, `GET /callback?code&state` (frontend `/sosyal-hesaplar/geri-donus` sayfası çağırır). Belirteç çözmek için `TokenCipher.from_settings`; yayın (T9.x) ACTIVE kontrolünü `account_status` ile yapmalı. **Kullanıcı gözden geçirmeli: K-35.**
- Hesap kaldırma (T8.2): `DELETE /api/social-accounts/{id}` (204, kalıcı silme). **T9.5 ve T11.2 mutlaka** `services/social_accounts.REMOVAL_HOOKS`'a kanca eklemeli (yayın iptali / seri duraklatma + bildirim; hesap silinmeden önce çalışır). Yayın/seri modellerinde hesap FK'si `ondelete="SET NULL"`, boş bırakılabilir olmalı. **Kullanıcı gözden geçirmeli: K-36.**
- Sosyal hesaplar ekranı (T8.3): `/sosyal-hesaplar` (`pages/social-accounts/SocialAccountsPage.tsx`) ve platform dönüş sayfası `/sosyal-hesaplar/geri-donus` (`ConnectCallbackPage.tsx`; callback'i tek kez çağırır, başarıda listeye `state.connected` ile döner). Kancalar `api/socialAccounts.ts` (`browser.go` testte taklit edilir). **Onay pencereleri için ortak `components/ConfirmDialog.tsx`** (role=dialog, Escape kapatır) — yayın/seri iptallerinde de bunu kullan.
- Planlı yayın (T9.1): modeller `app/models/post.py` (`ScheduledPost`, `PublishAttempt`; hesap FK `SET NULL`, platform/kullanıcı adı kopyası). Durum değişikliği **yalnızca** `app/rules/post_states.next_status(status, PostEvent.X)`; `ACTIVE_STATUSES`/`is_active` (SRS 1.3), `SLOT_STATUSES` (BR-06 kapsamı), `failure_outcome(deneme, transient=)` (BR-09: 1/5/15 dk, 4. deneme FAILED). **Kullanıcı gözden geçirmeli: K-37.**
- Yayın planlama (T9.2): `POST /api/posts` → `services/posts.schedule_post` (biçim → sahiplik → C1…C7). T9.3 yeniden zamanlama için hazır yardımcılar: `ensure_whole_minute`, `ensure_slot(session, account_id, at, now, exclude=post.id)` (BR-05 + BR-06), `get_account`; saf kurallar `app/rules/schedule.py`. Yanıt şeması `routers/posts.PostOut`/`post_out`. C7 yasaklı kelime → `CAPTION_INVALID` + alan `BRAND_WORD_VIOLATION`. **Kullanıcı gözden geçirmeli: K-38 (SRS çelişkisi: 5.3 C7 ↔ BR-13 hata kodu).**
- İptal / yeniden zamanlama (T9.3): `POST /api/posts/{id}/cancel`, `PATCH /api/posts/{id}` `{scheduled_at}`; servis `cancel_post`, `reschedule_post`, sahiplik `get_post(session, user, id)` (proje üzerinden, başkasınınki 404). **Kullanıcı gözden geçirmeli: K-39.**
- Yayın listesi (T9.4): `GET /api/posts?status&platform&scheduled_from&scheduled_to&page` → `{items, page, page_size, total}`, planlanan zamana göre azalan. `local_day_start` artık `services/projects.py`'de herkese açık. Seri filtresi T11.1'e ertelendi. **Kullanıcı gözden geçirmeli: K-40.**
- Geriye dönük bağlantılar (T9.5): `services/post_links.py` → `has_active_posts(session, project_id)` (FR-07d, `edit_script` kullanır) ve hesap kaldırma kancası `cancel_posts_of_account`. `REMOVAL_HOOKS` imzası artık `(session, clock, account)`; T11.2 seri kancası da bu imzayla eklenmeli. **Kullanıcı gözden geçirmeli: K-41.**
- Yayın ekranları (T9.6): proje detayında RENDERED iken `SchedulePostPanel` (hesap listesi yalnızca hedef platformlar, EXPIRED "Süresi doldu" etiketli ama seçilebilir → sunucu `ACCOUNT_NOT_AVAILABLE`; kayıtlı açıklama hesap seçilince dolar). `/yayinlar` sayfası (menüde "Yayınlar"): filtreler, SCHEDULED satırda "Yeniden zamanla" / "İptal et" (ConfirmDialog). BR-05 penceresi istemcide denetlenmez (test modu saati sunucuda farklı olabilir), yalnızca ipucu gösterilir. API kancaları `src/api/posts.ts`.
- Test modu (T10.1): `TEST_MODE=true` → `routers/testing.py` eklenir (`GET /api/test/clock`, `POST /api/test/clock/advance {minutes}`, ADMIN). İleri alma `jobs.tick()` çağırır; T10.2 yayın tick görevi `jobs.add_tick_task` ile eklenince saat ilerletmek yayını da tetikler. C-07a (`/api/test/series/{id}/run-next`) T11'de aynı yönlendiriciye eklenecek. Yönetici ana sayfasında `TestClockPanel` (404 ise gizli). Saat ilerletmek >60 dk ise oturum düşer → MT'lerde yeniden giriş gerekir. **Kullanıcı gözden geçirmeli: K-42.**
- Otomatik yayınlama (T10.2): `services/publishing.py` → tick `enqueue_due_posts` (koşullu UPDATE ile sahiplenme + deneme + iş), iş `run_publish` (BR-09), kurtarma `recover_publishing`; `main.py`'de `register_publishing`. Bildirimler POST_PUBLISHED / POST_FAILED burada oluşur. Testler: `test_publishing.py` (servis) + `test_publishing_system.py` (dosya SQLite, iki worker thread, BR-09 sınıfları, merdiven). NFR-08 ölçümü T16.8'de. **Kullanıcı gözden geçirmeli: K-43.**
- Yayın ayrıntısı (T10.4): `GET /api/posts/{id}` (deneme geçmişi), sayfa `/yayinlar/:id` (listede zaman bağlantısı). **Kullanıcı gözden geçirmeli: K-44.**
- MT-09 (Geçti): test modunda sandbox yükleme hataları `POST /api/test/faults/publish {"next":["server_error",…],"default":"none"}` ile ayarlanır (yönetici). **UAT notu:** saat 1 saatten fazla ileri alınınca oturumlar dolar (oturum süresi uygulama saatine bağlı) → yeniden giriş gerekir; UAT kılavuzuna yazılmalı. **Kullanıcı gözden geçirmeli: K-45.**
- Seriler (T11.1): `models/series.py`, `rules/series.py`, `services/series.py`, `routers/series.py`; migration 0012. Durum işlemleri T11.2'de (hesap kaldırma REMOVAL_HOOK'u da orada: hesabı kullanan seri PAUSED + ACCOUNT_NOT_AVAILABLE). **Kullanıcı gözden geçirmeli: K-46.**
- Seri durumları (T11.2): `rules/series_states.py` (Şekil 4, `time_conflict`), `services/series.py` activate/pause/stop/`system_pause` (sistem duraklatmaları bunu kullanmalı: neden + bildirim), hesap kaldırma kancası. `SeriesTopic` modeli + migration 0013 eklendi (T11.3 uç noktaları buna yazar). **Kullanıcı gözden geçirmeli: K-47.**
- Konu kuyruğu (T11.3): `rules/topics.py` (BR-15), `services/topics.py` — SRS 5.6'nın tek servisi: `take_head`, `requeue_front`, `mark_published`, `mark_rejected` (T12.3/T12.4 bunları çağırmalı); `ensure_can_add` T11.4 öneri ayıklamasında kullanılabilir. **Kullanıcı gözden geçirmeli: K-48.**
- AI konu önerisi (T11.4): `topics.suggest_topics` + `POST /api/series/{id}/topics/suggest` → `{suggestions}`; seçilen öneri normal `POST /topics` ile eklenir. **Kullanıcı gözden geçirmeli: K-49.**
- Seriler ekranı (T11.5): `src/api/series.ts`, `src/pages/series/` (liste, form, detay + `TopicQueue`). Seri detayına "çalıştırma geçmişi" (SRS 6.1) T12.6'da eklenecek. **Kullanıcı gözden geçirmeli: K-50.**
- Slotlar (T12.1): `rules/slots.py` — `slot_on`, `slots_in`, `next_slot`, `production_time`, `due_slots(active_since, now)`, `first_production_slot`. T12.2 için Series'te aktifleştirme anı (ör. `activated_at`) tutulmalı; `due_slots`'a `active_since` = max(aktifleştirme, son kontrol) verilir. **Kullanıcı gözden geçirmeli: K-51.**
- Seri çalıştırmaları (T12.2–T12.3): tetikleme `services/series_runs.py` (tick `series_runs`, karar tablosu `rules/series_runs.decide_run`, durdurma kancası `cancel_posts_of_series`); hat `services/series_production.py` (`SeriesProduction`: `series_production` işi + render kancası `after_render` + kurtarma `series_runs_interrupted`; `skip_run` FR-18d'nin tek noktası). Yayın durumu değişiklikleri **yalnızca** `services/post_events.set_post_status`/`apply_post_event` ile yapılır (T12.4); konu bağlantısı kanca `series_runs.link_topic`. T13.1/T13.2 (REJECTED/EXPIRED) de bu fonksiyonları kullanmalı. Test modu `POST /api/test/series/{id}/run-next` (T12.5) seriyi beklemeden üretir; yanıt şeması `RunStartedOut` (routers/testing.py) — T12.6 çalıştırma geçmişi şemasını yazarken birleştirilebilir. Onay/ret `services/posts.approve_post/reject_post` (T13.1, `APPROVAL_LEAD`); T13.2 süre dolumu aynı `APPROVAL_LEAD`'i ve `apply_post_event(APPROVAL_EXPIRED)`'i kullanmalı. Süre dolumu `services/approval_expiry.py` (T13.2). Bildirim API'si `routers/notifications.py` (T14.1; `related_kind` ile bağlantı türü). Yönetici uçları `routers/admin.py`, servis `services/admin_users.py` (T15.1). Referans verisi `tools/seed_reference.py` (T16.5; T16.6–T16.8 ölçümleri için). Yük testi `tools/loadtest/run_loadtest.sh` (T16.6, Locust; ≈ 6 dk, ölçüm sırasında makinede ağır iş çalıştırma). Render ölçümü `tools/perf/run_render_benchmark.sh` (T16.7, ≈ 1 dk). Zamanlayıcı ölçümü `tools/perf/run_scheduler_timeliness.sh` (T16.8, ≈ 6 dk). Statik analiz raporu `04_Static_Verification/Static_Analysis_Report.md` (T16.9; arayüz kapsamı `npm run test:coverage`). İzlenebilirlik matrisi `tools/traceability/traceability.py` ile yeniden üretilir (T17.2; ≈ 2,5 dk; yeni MT eklenince araçtaki `MT_REQS`'e yaz; v2.0 için `--v2` → `Traceability_v2.0.md`, MT yalnızca "Geçti" satırı varsa sayılır). **Kullanıcı gözden geçirmeli: K-52…K-74.** İki tarayıcı oturumu gereken MT'lerde (Chrome eklentisi yoksa) yerleşik tarayıcıda `http://localhost:5173` ve `http://[::1]:5173` ayrı kökenler olarak kullanılabilir (MT-14).
- Proje ekranları (T5.7): `/projeler` (liste + filtre), `/projeler/yeni`, `/projeler/:id` (senaryo üret / kendi senaryom / düzenleyici). Platform azami süreleri frontend'de `api/projects.ts` `PLATFORMS` içinde kopya (yalnızca ön doğrulama; profil dosyası değişirse güncellenmeli). Sorgular artık API hatalarında yeniden denenmez (`api/retry.ts`). MT-04 ile tarayıcıda doğrulandı.
- Demo verisi (T2.6): mantık `app/seed.py` (`seed_demo`, `DemoSettings` ← `DEMO_*`), betik `tools/seed_demo.py`. Tekrar çalıştırmak hesapları sıfırlar (kilit, askı, parola). Yeni fazlarda (marka profili, projeler…) `seed_demo`'ya eklenir.
- MT yürütme ipucu: geçici veritabanıyla çalışmak için backend (8000) ve vite (5173) elle, `DATABASE_URL` + `DEMO_*` (`.env.example`'dan) dışa aktarılarak başlatılır; önce `alembic upgrade head` ve `tools/seed_demo.py`. Chrome'da aynı adreste önceki testten belirteç kalabilir (D-001 bu yüzden bulundu).
- `tools/dev.sh` `.env`'i kaynak aldığı için dışarıdan verilen `DATABASE_URL`'i ezer; geçici veritabanıyla deneme için backend ve vite elle başlatılır.
- 10.12.2026: T2.3 sırasında `tools/check.sh` bir kez pytest'i kırmızı gösterdi, sonraki 7 koşuda tekrar etmedi (nedeni bulunamadı). Tekrar görülürse kararsız (flaky) test olarak incele.
- Testler `tests/conftest.py`'deki `settings` fikstürünü / `make_settings()` kullanır; kabuktaki AIVO ortam değişkenleri otomatik temizlenir.
- Repo public: https://github.com/enesalpaslan/aivo — commit'lerde görünen e-posta kullanıcının tercihiyle olduğu gibi bırakıldı.

## 3. Görev listesi

**İşaretler**
- `- [ ]` bekliyor · `- [x]` bitti · `👤 Ad` görevi o kişi sahiplendi (başkası alma)
- `- [~]` **ertelendi**: görev iptal değil ama şimdilik yapılmaz; "devam et" / döngü bu maddeleri **atlar** (gerekçe maddenin sonunda)
- `[KULLANICI]` kullanıcının kendisinin yapması gereken iş: Claude adım adım anlatır ve bekler
- `🧪 MT-xx` **tarayıcı kabul testi**: Claude uygulamayı başlatır ve testi Claude in Chrome (yoksa yerleşik tarayıcı) ile **kendisi** yürütür, sonucu kaydeder; geçmezse hata kaydı açıp düzeltir ve tekrarlar (adımlar `06_Validation/MANUAL_TESTS.md`, kurallar `CLAUDE.md` §5). Kullanıcıyı beklemez.
- Parantez içindeki ID'ler SRS v1.1 maddeleridir: FR (fonksiyonel), NFR (fonksiyonel olmayan), BR (iş kuralı), C (kısıt)

**Her görev için "bitti" tanımı** (`02_Test_Planning/TESTING.md` §5): testler yazıldı ve `@pytest.mark.req` ile etiketlendi, `tools/check.sh` yeşil, UI değiştiyse tarayıcıda açılıp denendi, bu dosya güncellendi, commit + push yapıldı.

**Faz sırası neden böyle?** Her faz, bir önceki fazın üzerine kurulur ve sonunda kullanıcının tarayıcıda deneyebileceği bir parça bırakır. Backend + otomatik testler + o özelliğin ekranı aynı fazda yapılır; böylece manuel test kapısı anlamlı olur.

**Çıktıların klasörleri:** kod `03_Application/`, test planı ve izlenebilirlik `02_Test_Planning/`, statik analiz raporları `04_Static_Verification/`, test ve performans raporları `05_Dynamic_Testing/`, manuel test / UAT / kullanılabilirlik `06_Validation/`, hata kayıtları ve değişiklik talepleri `07_Defect_Management/`, final rapor `08_Final_Assessment/`, betikler `tools/`.

### Faz 0 — Geliştirme ortamı ve proje iskeleti

- [x] **T0.1 [KULLANICI] Araçların kurulumu.** Homebrew (şifre ister), ardından `brew install node ffmpeg uv`. Claude komutları tek tek verir, kullanıcı çalıştırır. Doğrulama: `node -v` (≥ 20), `ffmpeg -version`, `ffprobe -version`, `uv --version`. Python 3.12'yi `uv python install 3.12` ile Claude kurar (sistemdeki 3.15 bazı paketlerle uyumsuz olabilir). 👤 Malik Enes Alpaslan
- [x] **T0.2 Monorepo iskeleti.** `03_Application/backend/` (uv projesi, `pyproject.toml`, Python 3.12, FastAPI uygulaması, `GET /api/health` → `{"status":"ok"}`), `03_Application/frontend/` (Vite + React + TypeScript strict), `tools/`. Klasör yapısı `03_Application/ARCHITECTURE.md` §2'deki gibi. 👤 Malik Enes Alpaslan
- [x] **T0.3 Backend araç zinciri.** ruff (lint + format), mypy (temel), pytest, pytest-cov, radon (karmaşıklık), bandit (güvenlik statik analizi). Ayarlar `pyproject.toml`'da. Özel pytest işareti `req` tanımlı (`02_Test_Planning/TESTING.md` §3).
- [x] **T0.4 Frontend araç zinciri.** oxlint (ESLint yerine, DECISIONS K-08), Prettier, Vitest + Testing Library, `tsc --noEmit`. Vite dev sunucusu `/api` isteklerini `localhost:8000`'e yönlendirir (proxy).
- [x] **T0.5 Çalıştırma ve kontrol betikleri.** `tools/check.sh` (`02_Test_Planning/TESTING.md` §4'teki adımların hepsi; ilk hata da sonuna kadar çalışır, özet basar, hata varsa çıkış kodu ≠ 0), `tools/dev.sh` (backend + frontend birlikte, Ctrl+C ikisini de kapatır), `.env.example` (tüm değişkenler, sahte değerler), `.claude/launch.json` (Claude'un önizleme için sunucuları başlatabilmesi).
- [x] **T0.6 Sürekli entegrasyon.** `.github/workflows/ci.yml`: push ve PR'da Ubuntu'da ffmpeg kurulumu + `tools/check.sh`. README'ye CI rozeti.
- [x] **T0.7 README kurulum bölümü.** Sıfırdan kurulum (arkadaşın bilgisayarı için), `.env` hazırlama, çalıştırma, test etme.
- [x] **🧪 MT-01 — Uygulama iskeleti açılıyor mu?**
- [x] **T0.8 [KULLANICI] Claude in Chrome kurulumu (engelleyici değil).** Kullanıcı Chrome'a Claude eklentisini kurar ve Claude hesabıyla bağlar (README §"Claude in Chrome"). Claude `list_connected_browsers` ile bağlantıyı doğrular, `localhost:5173`'te bir sekme açıp kapatarak dener → `[x]`. **Bağlı değilse durmaz:** §2'ye not düşer, 🧪 testleri yerleşik tarayıcıyla yürütür ve bir sonraki 🧪 testte bağlantıyı yeniden dener.

### Faz 1 — Çekirdek altyapı

- [x] **T1.1 Yapılandırma.** pydantic-settings ile ortam değişkenleri: `DATABASE_URL`, `SECRET_KEY` (oturum), `ENCRYPTION_KEY` (AES-256, base64), `TEST_MODE` (varsayılan `false`, C-07), `MEDIA_DIR`, adaptör seçimi (`ADAPTER_MODE=mock`), mock hata enjeksiyon ayarları. Eksik zorunlu değişkende anlaşılır hata ile açılmama. Platform profilleri `03_Application/backend/config/platform_profiles.yaml` dosyasından okunur (SRS 5.2, C-05). 👤 Malik Enes Alpaslan
- [x] **T1.2 Veritabanı.** 👤 Malik Enes Alpaslan — SQLAlchemy 2 + Alembic, SQLite (WAL modu, foreign keys açık). İstek başına oturum (session). Tüm zaman sütunları UTC ve timezone-aware (C-04). Test için her testte temiz veritabanı fikstürü.
- [x] **T1.3 Saat soyutlaması (C-06).** 👤 Malik Enes Alpaslan — `Clock` arayüzü, `SystemClock`, `FakeClock` (ayarlanabilir, ileri alınabilir). Tüm servislere bağımlılık olarak verilir. Yardımcılar: İstanbul saatine çevirme, takvim ayı başlangıcı (BR-03), dakika hassasiyeti kontrolü. Testler: ay sınırı, yıl sınırı.
- [x] **T1.4 Hata altyapısı (SRS 6.5, NFR-05).** 👤 Malik Enes Alpaslan — `AppError(code, http_status, fields)`; SRS 6.5'teki **tüm** hata kodları tek bir katalogda (kod → HTTP → Türkçe mesaj). Global işleyiciler: Pydantic doğrulama hatası → 400 `VALIDATION_ERROR` + `fields`; beklenmeyen hata → 500 `INTERNAL_ERROR` (yığın izi, SQL, dosya yolu yok). Yanıt biçimi SRS 6.5 JSON'u. Testler: katalog SRS tablosuyla birebir.
- [x] **T1.5 Güvenli loglama (NFR-03c).** 👤 Malik Enes Alpaslan — Yapılandırılmış log + maskeleme filtresi (`Authorization`, `password`, `token`, `access_token`, `api_key` alanları ve Bearer değerleri `***`). Log dosyası `logs/app.log`. Test: maskeleme.
- [x] **T1.6 Kriptografi yardımcıları (NFR-03).** 👤 Malik Enes Alpaslan — Parola: bcrypt maliyet 12. Belirteç şifreleme: AES-256-GCM (rastgele nonce, anahtar `ENCRYPTION_KEY`'den). Testler: tur atma, yanlış anahtarla çözülememe, aynı metnin farklı şifreli çıktısı.
- [x] **T1.7 Arka plan iş altyapısı.** 👤 Malik Enes Alpaslan — DB tabanlı `jobs` tablosu + uygulama süreciyle başlayan worker (thread) + en fazla 60 sn'de bir çalışan zamanlayıcı "tick"i (FR-12a). İşin atomik sahiplenilmesi (aynı iş iki kez çalışmaz, FR-12e). Başlangıçta çalışan "kurtarma" kancası (içi NFR-06 fazında dolacak). Testlerde worker senkron çalıştırılabilir.
- [x] **T1.8 Bildirim servisi temeli (FR-13b).** 👤 Malik Enes Alpaslan — `Notification` modeli + `notify(user, type, related_id)` servisi; bildirim tipleri enum'u (SRS FR-13b'deki 9 tip). Uç noktalar Faz 14'te.
- [x] **T1.9 Frontend temeli.** 👤 Malik Enes Alpaslan — Router, ana yerleşim (üst çubuk + menü), API istemcisi (Bearer başlığı, 401'de girişe yönlendirme, hata kodu → Türkçe mesaj sözlüğü), form alanlarının yanında hata gösterimi (SRS 6.1), yükleniyor/boş/hata durum bileşenleri, tarih gösterimi Europe/Istanbul.

### Faz 2 — Hesap, giriş ve yetkilendirme

- [x] **T2.1 Kullanıcı modeli ve yönetici oluşturma.** 👤 Malik Enes Alpaslan — `User` (SRS 6.4) + migration. `python -m app.cli create-admin` komutu (A4; parola komut satırında sorulur, ekrana basılmaz). Kayıt ekranından ADMIN oluşturulamaz. Aynı göçte `notifications.user_id` → `users.id` yabancı anahtarı eklenir (T1.8 notu).
- [x] **T2.2 Kayıt (FR-01, BR-11).** 👤 Malik Enes Alpaslan — `POST /api/auth/register`. Testler: e-posta biçimi ve 254/255 karakter sınırı, büyük/küçük harf duyarsız benzersizlik (`EMAIL_ALREADY_EXISTS`), parola 7/8/64/65 karakter ve büyük harf/küçük harf/rakam eksikliği, yeni hesabın BUSINESS/Free/ACTIVE olması, hatalı girdide kayıt oluşmaması, `fields` içeriği.
- [x] **T2.3 Giriş, çıkış, kilitleme (FR-02, BR-10).** 👤 Malik Enes Alpaslan — Opak oturum belirteci (DB'de özeti saklanır), 60 dk geçerlilik. Aynı `INVALID_CREDENTIALS` yanıtı (hesap var/yok ayrımı sızmaz). 5 ardışık hatada 15 dk kilit (`ACCOUNT_LOCKED`, 423), kilitte doğru parola da reddedilir ve kilit uzamaz, başarılı giriş/kilit bitişi sayacı sıfırlar. SUSPENDED → `ACCOUNT_SUSPENDED`. Çıkışta belirteç sunucuda geçersiz. Tüm süre testleri `FakeClock` ile (59. dk / 60. dk, 14:59 / 15:00).
- [x] **T2.4 Yetkilendirme altyapısı (FR-03, NFR-04).** 👤 Malik Enes Alpaslan — `current_user`, `require_business`, `require_admin` bağımlılıkları. 401 (belirteç yok/geçersiz/süresi dolmuş/çıkış yapılmış), 403 (rol uyuşmazlığı), 404 (başka hesabın kaynağı — `get_owned_or_404` yardımcısı). SUSPENDED kullanıcının mevcut belirteci → `ACCOUNT_SUSPENDED`.
- [x] **T2.5 Frontend: Kayıt / Giriş / Çıkış.** 👤 Malik Enes Alpaslan — Formlar, istemci tarafı ön doğrulama (sunucu yine doğrular), hata mesajları alan yanında, kilit mesajı, rol bazlı yönlendirme (BUSINESS → Pano, ADMIN → Yönetim), korumalı rotalar.
- [x] **T2.6 Demo veri betiği (ilk sürüm).** 👤 Malik Enes Alpaslan — `tools/seed_demo.py`: 1 admin, 1 işletme kullanıcısı (kurgusal "Elif'in Kahvecisi"). Test parolaları `.env.example`'daki `DEMO_*` değişkenlerinden okunur; README'de yazılı. Her fazda gerekirse genişletilir.
- [x] **T2.F1 — Düzelt D-001: geçersiz belirteçle herkese açık sayfa girişe atıyor.** 👤 Malik Enes Alpaslan — 401 işleyicisi `/giris` ve `/kayit`'te yönlendirme yapmamalı, yalnızca belirteci silmeli. Önce sorunu yakalayan frontend testi.
- [x] **🧪 MT-02 — Kayıt, giriş, çıkış ve hesap kilitleme**

### Faz 3 — Marka profili

- [x] **T3.1 Marka profili API'si (FR-15a, BR-12).** 👤 Malik Enes Alpaslan — `BrandProfile` modeli, `GET/PUT /api/brand-profile` (hesap başına tek profil). Testler: işletme adı 1/2/80/81, hedef kitle 9/10/300/301, CTA 0/80/81, yasaklı kelime sayısı 50/51, kelime 1/2/30/31 karakter ve boşluk içerme, geçersiz sektör/ton.
- [x] **T3.2 Yasaklı kelime denetleyicisi (BR-13).** 👤 Malik Enes Alpaslan — Bağımsız, saf bir modül: **Türkçe büyük/küçük harf duyarsız** (`İ→i`, `I→ı` — Python `lower()` yetmez, bkz. ARCHITECTURE §8), **kelime başı** eşleşmesi. SRS örnekleri birebir test: yasaklı "ucuz" → "ucuza", "ucuzluk", "en ucuz", "UCUZ" ihlal; "kucuz" ihlal değil. Noktalama ve hashtag (`#ucuzkahve`) davranışı test edilir ve DECISIONS'a yazılır.
- [x] **T3.3 Marka profili zorunluluğu (FR-15b).** 👤 Malik Enes Alpaslan — Proje ve seri oluşturma uçlarında kullanılacak `require_brand_profile` bağımlılığı → `BRAND_PROFILE_REQUIRED` (409).
- [x] **T3.4 Frontend: Marka profili ekranı.** 👤 Malik Enes Alpaslan — İlk girişte profil yoksa buraya yönlendirme. Sektör/ton seçimi, yasaklı kelimeler için etiket girişi, karakter sayaçları.
- [x] **🧪 MT-03 — Marka profili oluşturma ve doğrulama mesajları**

### Faz 4 — Dış servis adaptörleri (hepsi mock / sandbox)

- [x] **T4.1 Adaptör arayüzleri ve fabrika (C-01, SRS 6.3).** 👤 Malik Enes Alpaslan — `ScriptGenerator`, `CaptionGenerator`, `TopicSuggester`, `SpeechSynthesizer`, `VisualProvider`, `PlatformPublisher`, `VideoComposer` arayüzleri (Protocol). Fabrika, yapılandırmaya göre uygulamayı seçer. Fabrika ileride **kullanıcı bazlı** seçim yapabilecek şekilde tasarlanır (v1.1, DECISIONS K-03). Hata enjeksiyonu (zaman aşımı, 5xx, geçersiz çıktı, yasaklı kelime) yapılandırma ve test fikstürüyle açılır.
- [x] **T4.2 Mock metin adaptörleri.** 👤 Malik Enes Alpaslan — `MockScriptGenerator` (konu + marka profilinden deterministik başlık ve 3–8 sahne; hedef süreye göre sahne sayısı/uzunluğu), `MockCaptionGenerator` (platform metin sınırına uygun açıklama + hashtag), `MockTopicSuggester` (içerik başlığından 5 deterministik konu, hariç tutulanları atlar). Aynı girdi → aynı çıktı testi.
- [x] **T4.3 Mock seslendirme (SRS 2.7).** 👤 Malik Enes Alpaslan — Kelime başına 0,4 sn süreli sessiz WAV (Python `wave` modülü). Süre doğrudan hesaplanabilir olmalı (test: 10 kelime → 4,0 sn).
- [x] **T4.4 Mock görsel.** 👤 Malik Enes Alpaslan — Pillow ile 1080×1920 PNG: görsel stile göre renk (REALISTIC / ILLUSTRATION / MINIMAL), ortada görsel tanımı metni. Türkçe karakterleri gösteren bir font (repoya lisansı uygun bir font eklenir veya sistem fontu).
- [x] **T4.5 Video birleştirici — gerçek FFmpeg (FR-08b–d).** 👤 Malik Enes Alpaslan — Sahne görüntüsü + sesi + gömülü altyazı (sahne anlatımı), son sahnede CTA metni; çıktı MP4 H.264 + AAC, 1080×1920, 30 fps. Gerçek süre `ffprobe` ile 0,1 sn hassasiyetle. Testler (ffmpeg gerektiren testler `@pytest.mark.ffmpeg`): çözünürlük, fps, codec, süre ≈ sahne sürelerinin toplamı.
- [x] **T4.6 Sandbox platform yayıncısı (FR-04, FR-12, X4).** 👤 Malik Enes Alpaslan — `authorize_url` / `exchange_code` / `upload`. Uygulama içinde sahte bir "platform onay sayfası" (`/sandbox/oauth/...`): kullanıcı "İzin ver"e basınca kod ile geri dönüş. `upload` senaryoları yapılandırılabilir: başarı (sahte gönderi kimliği + URL), geçici hata (5xx, 429, zaman aşımı), kalıcı hata (4xx); test için "sıradaki N çağrı şunu dönsün" kuyruğu.
- [x] **T4.7 Zaman aşımı ve hata eşleme (NFR-05d).** 👤 Malik Enes Alpaslan — Ortak sarmalayıcı: LLM 30 sn (FR-06d), platform 60 sn (BR-09). Zaman aşımı/5xx/geçersiz çıktı → tanımlı hata kodu; uygulama sonraki isteklere yanıt vermeye devam eder (test).

### Faz 5 — Video projesi ve senaryo

- [x] **T5.1 Proje ve sahne modelleri + durum makinesi (Şekil 2).** 👤 Malik Enes Alpaslan — `VideoProject`, `Scene`. Durum geçişleri tek bir yerde tanımlı; izin verilmeyen geçiş → `PROJECT_STATE_INVALID`. Durum geçiş testleri (tüm geçerli ve en az bir geçersiz geçiş).
- [x] **T5.2 Proje oluşturma (FR-05, BR-01, BR-02, BR-18).** 👤 Malik Enes Alpaslan — `POST /api/projects`. Testler: konu kırpma sonrası 9/10/500/501, 0/1/3/4 platform ve tekrar eden platform, süre 14/15/en küçük azami/+1 (ör. {YT, TT} → 60/61), tamsayı olmayan süre, ses–dil uyuşmazlığı, marka profili yokken `BRAND_PROFILE_REQUIRED`, geçerli istekte DRAFT.
- [x] **T5.3 AI ile senaryo üretimi (FR-06a–d, BR-13).** 👤 Malik Enes Alpaslan — `POST /api/projects/{id}/script`. Marka profili bağlam olarak gider. Çıktı doğrulama (başlık 1–100, 3–8 sahne, anlatım 1–300, görsel 1–200). Yasaklı kelimede en fazla 2 tekrar, sonra `AI_INVALID_OUTPUT`. Zaman aşımı/hata → `AI_SERVICE_UNAVAILABLE`. Hatada proje durumu ve önceki senaryo değişmez (test).
- [x] **T5.4 Kendi senaryosunu girme (FR-06e).** 👤 Malik Enes Alpaslan — `POST /api/projects/{id}/script/manual`. Paragraf bölme kuralları (yalnızca boşluk içeren satır = boş satır, ardışık boş satır tek ayırıcı, kırpma, görsel tanımı = ilk 200 karakter). Testler: metin 49/50/1600/1601, 2/3/8/9 paragraf, 300/301 karakterlik paragraf, yasaklı kelime.
- [x] **T5.5 Senaryo düzenleme (FR-07).** 👤 Malik Enes Alpaslan — `PUT /api/projects/{id}/script`. İzinli durumlar SCRIPT_READY/RENDERED/RENDER_FAILED; RENDERED/RENDER_FAILED → SCRIPT_READY, mevcut video geçersiz. (d) maddesi (aktif yayın kontrolü) yayın modeli olmadığı için burada yapılmaz; **T9.5**'te bağlanır.
- [x] **T5.6 Proje listeleme ve detay (FR-13a).** 👤 Malik Enes Alpaslan — `GET /api/projects` (durum, platform, tarih aralığı filtreleri; en yeniden eskiye; sayfa başı 20), `GET /api/projects/{id}`.
- [x] **T5.7 Frontend: Proje oluşturma, senaryo, düzenleme.** 👤 Malik Enes Alpaslan — Proje oluşturma formu (dil seçimine göre ses listesi filtrelenir), proje detay sayfası, "AI ile senaryo üret" / "Kendi senaryomu gir" seçenekleri, sahne düzenleyici (ekle, sil, sırala, karakter sayaçları), proje listesi.
- [x] **🧪 MT-04 — Proje oluşturma, AI senaryo, elle senaryo ve düzenleme**

### Faz 6 — Video üretimi (render) ve kota

- [x] **T6.1 Kota servisi (BR-03).** 👤 Malik Enes Alpaslan — Kullanım = bu takvim ayında (İstanbul, ayın 1'i 00:00) başlatılmış ve başarısız olmamış render işleri (elle + seri). Free 10 / Pro 100. `GET /api/me/quota`. Testler: 9/10/11. iş, başarısız işin sayılmaması, ay geçişi (31 Ocak 23:59 → 1 Şubat 00:00 İstanbul, UTC farkıyla).
- [x] **T6.2 Render işi (FR-08).** 👤 Malik Enes Alpaslan — `POST /api/projects/{id}/render`: durum kontrolü → kota kontrolü → `RenderJob` + proje RENDERING → arka plan işi. İş hattı: her sahne TTS + görsel → birleştirme → RENDERED + gerçek süre; herhangi bir hata veya 10 dk aşımı → RENDER_FAILED + neden. Bildirim: RENDER_SUCCEEDED / RENDER_FAILED.
- [x] **T6.3 Video servis etme.** 👤 Malik Enes Alpaslan — `GET /api/projects/{id}/video`: sahiplik kontrolü, tarayıcıda oynatılabilir (Range desteği), geçersiz video için 404/409.
- [x] **T6.4 Frontend: Render ve önizleme.** 👤 Malik Enes Alpaslan — "Videoyu oluştur" butonu, kota göstergesi (ör. 3/10), RENDERING sırasında durum takibi (periyodik sorgu), video oynatıcı, hata nedeni gösterimi, `QUOTA_EXCEEDED` mesajı.
- [x] **🧪 MT-05 — Video üretimi ve oynatma (ilk gerçek MP4!)**

### Faz 7 — Açıklama ve hashtag

- [x] **T7.1 Yayın metni doğrulayıcı (BR-07).** 👤 Malik Enes Alpaslan — Saf modül: açıklama ≥ 1, hashtag deseni `#` + 1–49 harf/rakam/alt çizgi (Türkçe harfler dâhil), 0–30 adet, büyük/küçük harf duyarsız tekrar yasağı, yayın metni = açıklama + boşluk + hashtag'ler ve platform azami uzunluğu (YT 100 / TT 2200 / IG 2200). Testler sınır değerlerle (99/100/101 karakter, 30/31 hashtag, 49/50 karakter hashtag).
- [x] **T7.2 Açıklama üretme ve kaydetme (FR-09).** 👤 Malik Enes Alpaslan — `POST /api/projects/{id}/captions/generate` (her hedef platform için), `PUT /api/projects/{id}/captions/{platform}`. BR-07 + BR-13; AI hatasında mevcut açıklamalar değişmez.
- [x] **T7.3 Frontend: Açıklama / hashtag düzenleyici.** 👤 Malik Enes Alpaslan — Platform sekmeleri, canlı karakter sayacı (platform sınırına göre), hashtag sayacı, "Öneri üret" butonu.
- [x] **T7.F1 — Düzelt D-002: açıklama kaydında onay mesajı görünmüyor.** 👤 Malik Enes Alpaslan — kayıt durumu düzenleyici bileşeninde tutulur; regresyon testi `captions.test.tsx` "D-002".
- [x] **🧪 MT-06 — Açıklama ve hashtag önerisi, düzenleme, sınır uyarıları**

### Faz 8 — Sosyal medya hesabı bağlama

- [x] **T8.1 Hesap bağlama (FR-04a–c, NFR-03b).** 👤 Malik Enes Alpaslan — `SocialAccount` modeli. `POST /api/social-accounts/connect` (state üretir, yetkilendirme URL'si döner), `GET /api/social-accounts/callback` (state doğrulama; uyuşmazlıkta bağlantı yok), belirteç AES-GCM ile şifreli + son geçerlilik. EXPIRED türetimi (Clock ile). `ACCOUNT_ALREADY_CONNECTED`; aynı kullanıcıya EXPIRED bağlıysa yeniden bağlama → belirteç güncellenir, ACTIVE. `GET /api/social-accounts` (belirteç asla yanıtta yok).
- [x] **T8.2 Hesap kaldırma (FR-04d).** 👤 Malik Enes Alpaslan — `DELETE /api/social-accounts/{id}`. Yayın iptali ve seri duraklatma kancaları; yayın ve seri modelleri henüz yoksa **T9.5** ve **T11.2**'de bağlanır.
- [x] **T8.3 Frontend: Sosyal hesaplar ekranı.** 👤 Malik Enes Alpaslan — Platform başına "Bağla" butonu → sandbox onay sayfası → geri dönüş, hesap listesi (platform, kullanıcı adı, ACTIVE/EXPIRED), kaldırma onay penceresi.
- [x] **T8.F1 — Düzelt D-003: OAuth kodu/state erişim logunda açık.** 👤 Malik Enes Alpaslan — `app/logging.py` URL sorgusundaki `code`/`state` maskelenir; regresyon testi `test_logging.py` "d003".
- [x] **🧪 MT-07 — Sosyal hesap bağlama (sandbox) ve kaldırma**

### Faz 9 — Elle yayın planlama

- [x] **T9.1 Planlı yayın modeli + durum makinesi (Şekil 3).** 👤 Malik Enes Alpaslan — `ScheduledPost`, `PublishAttempt`. Tüm durumlar (PENDING_APPROVAL, SCHEDULED, RETRY_WAIT, PUBLISHING, PUBLISHED, FAILED, CANCELLED, REJECTED, EXPIRED) ve izinli geçişler tek yerde; "aktif yayın" tanımı (SRS 1.3) yardımcı fonksiyon.
- [x] **T9.2 Yayın planlama (FR-10, SRS 5.3 karar tablosu).** 👤 Malik Enes Alpaslan — `POST /api/posts`. Önce sahiplik (404), sonra C1→C7 sırasıyla; ilk sağlanmayan koşulun kodu. Açıklama verilmezse kayıtlı açıklama, o da yoksa boş (→ C7 `CAPTION_INVALID`). Testler: **R1–R8 her kural için en az bir test** + sınırlar: BR-05 14/15 dk ve 43.200/43.201 dk, saniye bileşeni ≠ 0; BR-06 59/60 dk ve hariç tutulan durumlar; BR-04 süre sınırları.
- [x] **T9.3 İptal ve yeniden zamanlama (FR-11, BR-08).** 👤 Malik Enes Alpaslan — `POST /api/posts/{id}/cancel`, `PATCH /api/posts/{id}`. Planlanan − 5 dk sınırı (dâhil), SCHEDULED dışı → `POST_STATE_INVALID`, yeni zamanda BR-05/BR-06 (yayının kendisi hariç).
- [x] **T9.4 Yayın listeleme (FR-13a).** 👤 Malik Enes Alpaslan — `GET /api/posts`: durum, platform, seri, planlanan zaman aralığı filtreleri, sayfa başı 20.
- [x] **T9.5 Geriye dönük bağlantılar.** 👤 Malik Enes Alpaslan — FR-07d (`PROJECT_HAS_ACTIVE_POSTS`) ve FR-04d (hesap kaldırılınca PUBLISHING hariç aktif yayınlar CANCELLED + POST_CANCELLED_BY_SYSTEM bildirimi). Testler.
- [x] **T9.6 Frontend: Yayın planlama ve yaklaşan yayınlar.** 👤 Malik Enes Alpaslan — Proje sayfasından "Yayın planla" (hesap seçimi yalnızca hedef platformlardakiler, tarih-saat seçici İstanbul saatiyle, açıklama ön dolu), yayın listesi + filtreler, iptal / yeniden zamanla.
- [x] **T9.F1 — Düzelt D-004: aktif yayın reddinde "önce yayını iptal edin" yönlendirmesi (AC-05.4).** 👤 Malik Enes Alpaslan
- [x] **🧪 MT-08 — Yayın planlama kuralları, iptal ve yeniden zamanlama**

### Faz 10 — Otomatik yayınlama ve test modu

- [x] **T10.1 Test modu — saat (C-07b).** 👤 Malik Enes Alpaslan — `TEST_MODE=true` iken uygulama saati `FakeClock`'a dayanır ve `POST /api/test/clock/advance` (ADMIN) ile ileri alınır; kapalıyken tüm `/api/test/*` uçları 404. Frontend'de test modu açıksa yönetici ekranında "Saati ileri al" kutusu. Testler: kapalıyken 404, açıkken saat ilerler ve zamanlayıcı tetiklenir.
- [x] **T10.2 Otomatik yayınlama (FR-12, BR-09).** 👤 Malik Enes Alpaslan — Zamanlayıcı tick: vadesi gelmiş SCHEDULED ve bekleme süresi dolmuş RETRY_WAIT → PUBLISHING (atomik), deneme kaydı, yükleme. Başarı → PUBLISHED + platform kimliği/URL; geçici hata → RETRY_WAIT (+1 / +5 / +15 dk); kalıcı hata veya 4. başarısız deneme → FAILED. Eş zamanlı çift deneme yok.
- [x] **T10.3 Otomatik yayınlama testleri.** 👤 Malik Enes Alpaslan — `FakeClock` + sandbox senaryo kuyruğu ile: başarı; G,G,G,başarı; G,G,G,G → FAILED; kalıcı 4xx → FAILED; 429 geçici; zaman aşımı geçici; iki worker aynı anda → tek deneme. Bildirim: POST_PUBLISHED / POST_FAILED.
- [x] **T10.4 Frontend: Yayın durumu ayrıntısı.** 👤 Malik Enes Alpaslan — Yayın detayında deneme geçmişi (no, zaman, sonuç, hata kodu), yayınlandıysa platform bağlantısı.
- [x] **🧪 MT-09 — Zamanı gelen yayının otomatik paylaşılması ve yeniden deneme**

### Faz 11 — İçerik serisi ve konu kuyruğu

- [x] **T11.1 Seri modeli, oluşturma ve düzenleme (FR-16a, c; BR-14, BR-02, BR-18).** 👤 Malik Enes Alpaslan — `Series` modeli (series_id yayın filtresi T12.2'ye taşındı, K-46), `POST/GET /api/series`, `GET/PATCH /api/series/{id}`. Yeni seri PAUSED, onay modu varsayılan MANUAL_APPROVAL, hedef platform = sosyal hesabın platformu. Ayarlar yalnızca PAUSED'da değişir (`SERIES_STATE_INVALID`). Testler: 0/1/7 gün, saat biçimi, süre sınırları.
- [x] **T11.2 Seri durum işlemleri (FR-16b, d, e; Şekil 4).** 👤 Malik Enes Alpaslan — activate / pause / stop. Aktifleştirme kontrolleri sırasıyla: `QUEUE_EMPTY`, `ACCOUNT_NOT_AVAILABLE`, `SERIES_LIMIT_EXCEEDED` (Free 1 / Pro 5), aynı hesapta ortak günde < 60 dk → `SCHEDULE_CONFLICT`. STOPPED geri dönmez; durdurmada PENDING_APPROVAL ve SCHEDULED yayınlar CANCELLED. Sistem duraklatması `pause_reason` ile kaydedilir ve kendiliğinden ACTIVE olmaz. FR-04d bağlantısı: hesap kaldırılınca seriler PAUSED + SERIES_PAUSED_BY_SYSTEM.
- [x] **T11.3 Konu kuyruğu (FR-17a, BR-15, SRS 5.6).** 👤 Malik Enes Alpaslan — `GET/POST /api/series/{id}/topics`, `PATCH/DELETE /api/series/{id}/topics/{topicId}`. Kuyruk sırası, 99/100/101. konu (`QUEUE_FULL`), tekrar kuralı (QUEUED/IN_PROGRESS veya son 30 günde PUBLISHED; kırpılmış + harf duyarsız; 29/30/31. gün sınırı) → `TOPIC_DUPLICATE`, IN_PROGRESS silinemez/taşınamaz (`TOPIC_STATE_INVALID`), STOPPED serinin kuyruğu değişmez. Konu yaşam döngüsü **tek bir servis** olarak (SRS 5.6 tablosunun her satırı bir test).
- [x] **T11.4 AI konu önerisi (FR-17b).** 👤 Malik Enes Alpaslan — `POST /api/series/{id}/topics/suggest`: 5 öneri, kuyruktakiler ve tekrar sayılanlar hariç, kuyruğa otomatik eklenmez, AI hatasında `AI_SERVICE_UNAVAILABLE`.
- [x] **T11.5 Frontend: Seriler.** 👤 Malik Enes Alpaslan — Seri listesi (durum rozetleri, duraklatma nedeni), seri oluşturma/düzenleme formu (gün seçimi, saat, hesap, onay modu), aktifleştir/duraklat/durdur (durdurma için uyarı), konu kuyruğu (ekle, sil, yukarı/aşağı taşı), "Konu öner" → önerilerden seçerek ekleme.
- [x] **🧪 MT-10 — Seri kurma, konu kuyruğu, AI önerisi ve aktifleştirme kuralları**

### Faz 12 — Otomatik seri üretimi

- [x] **T12.1 Slot hesaplama (BR-14, BR-16, C-04).** 👤 Malik Enes Alpaslan — Seri günleri + saatinden İstanbul saatine göre slotlar; üretim zamanı = slot − 24 saat; aktifleştirme üretim zamanından sonraysa o slot atlanır. Saf fonksiyonlar; testler: hafta geçişi, ay/yıl geçişi, aktifleştirme sınırı.
- [x] **T12.2 Seri çalıştırması tetikleme (FR-18a, b; SRS 5.5).** 👤 Malik Enes Alpaslan — **Ayrıca seri durdurma kancası: `services/series.STOP_HOOKS`'a serinin PENDING_APPROVAL/SCHEDULED yayınlarını CANCELLED yapan kancayı ekle (FR-16d, K-47; konular 5.6'ya göre QUEUED).** **Ayrıca `GET /api/posts` için `series_id` filtresi ekle (FR-13a, K-40, K-46: yayın → proje.series_run_id → SeriesRun.series_id; başkasının serisi boş liste/404).** `SeriesRun` modeli; zamanlayıcı, üretim zamanı gelmiş her ACTIVE seri için **(seri, slot) başına tek** çalıştırma (benzersiz kısıt). Karar tablosu S1–S5: S1–S3 → SKIPPED + seri PAUSED + SERIES_PAUSED_BY_SYSTEM; S4 → SKIPPED, seri ACTIVE; S5 → üretim. Her kural için test.
- [x] **T12.3 Üretim hattı (FR-18c, d).** 👤 Malik Enes Alpaslan — Kuyruk başındaki konu → IN_PROGRESS → seri ayarları ve marka profiliyle proje → senaryo (FR-06) → render (FR-08, kota sayılır) → açıklama (başarısız/geçersizse hashtag'siz senaryo başlığı) → yayın (MANUAL_APPROVAL → PENDING_APPROVAL, AUTO_PUBLISH → SCHEDULED; C4–C7 uygulanır). Herhangi bir adım başarısız → çalıştırma SKIPPED + neden, konu kuyruğun **başına**, SERIES_RUN_SKIPPED bildirimi, seri ACTIVE kalır.
- [x] **T12.4 Konu yaşam döngüsü bağlantıları (SRS 5.6).** 👤 Malik Enes Alpaslan — Yayın PUBLISHED → konu PUBLISHED (+ zaman); EXPIRED/FAILED/CANCELLED → konu kuyruğun başına; REJECTED → REMOVED. Yayın durum değişikliklerinin tek bir olay noktasından konu servisini çağırması.
- [x] **T12.5 Test modu — sonraki slotu çalıştır (C-07a).** 👤 Malik Enes Alpaslan — `POST /api/test/series/{id}/run-next` (BUSINESS, sahiplik kontrollü, test modu kapalıyken 404). Frontend: test modu açıksa seri sayfasında "Sonraki slotu şimdi üret" butonu.
- [x] **T12.6 Çalıştırma geçmişi (FR-18e).** 👤 Malik Enes Alpaslan — `GET /api/series/{id}/runs` + frontend tablo (slot, konu, durum, neden, proje ve yayın bağlantıları).
- [x] **🧪 MT-11 — Serinin kendi kendine video üretmesi (test modu ile)**

### Faz 13 — Video onayı

- [x] **T13.1 Onay ve ret (FR-19a, b; BR-17).** 👤 Malik Enes Alpaslan — `POST /api/posts/{id}/approve` → SCHEDULED, `/reject` → REJECTED (konu REMOVED). Kontrol sırası: EXPIRED **veya** sunucu zamanı > planlanan − 60 dk → `APPROVAL_WINDOW_CLOSED`; değilse PENDING_APPROVAL olmayan → `POST_STATE_INVALID`. Sınır anında (tam −60 dk) kabul. Testler FakeClock ile.
- [x] **T13.2 Süre dolumu (FR-19c, d).** 👤 Malik Enes Alpaslan — Zamanlayıcı, süresi dolan PENDING_APPROVAL yayınları EXPIRED yapar (≤ 60 sn) + POST_EXPIRED bildirimi + konu kuyruğun başına. (Üretim tamamlanınca APPROVAL_REQUIRED bildirimi MT-11 hazırlığında eklendi.)
- [x] **T13.3 Frontend: Onay bekleyenler.** 👤 Malik Enes Alpaslan — Liste + detay: video oynatıcı, senaryo, yayın metni, planlanan zaman ve "onay için kalan süre"; Onayla / Reddet (ret için onay penceresi).
- [x] **🧪 MT-12 — Seri videosunu onaylama, reddetme ve süre dolumu** 👤 Malik Enes Alpaslan

### Faz 14 — Bildirimler ve pano

- [x] **T14.1 Bildirim API'si (FR-13b, c).** 👤 Malik Enes Alpaslan — `GET /api/notifications` (liste + okunmamış sayısı), `POST /api/notifications/{id}/read`. Dokuz bildirim tipinin hepsinin ilgili olaydan sonra ≤ 1 dk içinde oluştuğunu doğrulayan testler (her tip için bir test).
- [x] **T14.2 Frontend: Bildirimler ve pano.** 👤 Malik Enes Alpaslan — Üst çubukta okunmamış sayısı rozeti, bildirim listesi (ilgili kayda bağlantı, okundu işaretleme). Pano (SRS 6.1): projeler, seriler, onay bekleyen videolar, yaklaşan yayınlar, kota.
- [x] **🧪 MT-13 — Bildirimler ve pano** 👤 Malik Enes Alpaslan

### Faz 15 — Sistem yöneticisi

- [x] **T15.1 Hesap listeleme (FR-14a).** 👤 Malik Enes Alpaslan — `GET /api/admin/users?status=`: e-posta, işletme adı, plan, durum, bu ayki kota kullanımı, aktif seri sayısı.
- [x] **T15.2 Askıya alma, aktifleştirme, plan (FR-14b–d).** 👤 Malik Enes Alpaslan — `PATCH /api/admin/users/{id}`. Askıya alma: giriş engeli, mevcut belirteçler `ACCOUNT_SUSPENDED`, PENDING_APPROVAL/SCHEDULED/RETRY_WAIT → CANCELLED, ACTIVE seriler PAUSED; yeniden aktifleştirme bunları geri getirmez. `CANNOT_SUSPEND_SELF`. Plan değişikliği bir sonraki render'dan geçerli; düşürmede limit aşılıyorsa tüm ACTIVE seriler PAUSED + bildirim.
- [x] **T15.3 Frontend: Yönetim ekranı.** 👤 Malik Enes Alpaslan — Hesap tablosu + durum filtresi, askıya al / aktifleştir (onay penceresi), plan değiştir.
- [x] **🧪 MT-14 — Yönetici ile askıya alma ve plan değişikliği** 👤 Malik Enes Alpaslan

### Faz 16 — Fonksiyonel olmayan gereksinimler ve sağlamlaştırma

- [x] **T16.1 Yeniden başlatma dayanıklılığı (NFR-06).** 👤 Malik Enes Alpaslan — Başlangıç kurtarma kancası: RENDERING → RENDER_FAILED (kotadan düşülmez), PUBLISHING → FAILED (INTERRUPTED), RUNNING seri çalıştırması → SKIPPED (INTERRUPTED) + konu başa; her biri için bildirim. Test: süreci zorla sonlandırıp yeniden başlatan entegrasyon testi + önce/sonra kayıt karşılaştırması.
- [x] **T16.2 Erişim kontrol matrisi (NFR-04).** 👤 Malik Enes Alpaslan — FastAPI rota listesinden **otomatik üretilen** test: her korumalı uç nokta × {belirteçsiz, geçersiz, süresi dolmuş, çıkış yapılmış → 401; başka hesabın kaynağı → 404; rol uyuşmazlığı → 403}. Yeni eklenen bir uç nokta matrise girmezse test başarısız olur (kapsam %100).
- [x] **T16.3 Hassas veri testleri (NFR-03).** 👤 Malik Enes Alpaslan — DB'de düz metin parola/belirteç taraması = 0; tüm API yanıtlarında `password`, `password_hash`, `token` alanı yok; tam test koşusu sonrası `logs/` içinde bilinen test belirteci/parolası eşleşmesi = 0.
- [x] **T16.4 Girdi güvenliği ve hata dayanıklılığı (NFR-05).** 👤 Malik Enes Alpaslan — En az 10 SQL enjeksiyonu yükü × metin alanları (500 ve veri sızıntısı yok), beklenmeyen hatada yanıt gövdesi temiz, her adaptör için zaman aşımı/5xx/geçersiz çıktı enjeksiyonu → tanımlı kod + uygulama yanıt vermeye devam eder.
- [x] **T16.5 Referans test verisi (SRS 2.6).** 👤 Malik Enes Alpaslan — `tools/seed_reference.py`: 50 işletme, 1.000 proje, 100 seri, 2.000 planlı yayın (kurgusal).
- [x] **T16.6 Yük testi (NFR-01).** 👤 Malik Enes Alpaslan — Locust betiği: 20 sanal kullanıcı, 30 sn artış, 5 dk sabit; `GET /api/projects` ve `/api/projects/{id}`. Hedef p95 ≤ 2 sn, hata < %1. Sonuç `05_Dynamic_Testing/reports/`'a.
- [x] **T16.7 Render performansı (NFR-02).** 👤 Malik Enes Alpaslan — 6 sahneli ~60 sn video, 10 ardışık ölçüm, ≥ 9'u ≤ 120 sn. Ölçüm betiği (`tools/perf/`) + rapor `05_Dynamic_Testing/reports/`.
- [x] **T16.8 Zamanlayıcı zamanlılığı (NFR-08).** 👤 Malik Enes Alpaslan — 20 planlı yayın ve 10 slot; ilk deneme / çalıştırma başlangıcı − hedef ≤ 2 dk (%100). Ölçüm betiği (`tools/perf/`) + rapor `05_Dynamic_Testing/reports/`.
- [x] **T16.9 Bakım yapılabilirlik (NFR-09).** 👤 Malik Enes Alpaslan — Statement coverage ≥ %80, branch ≥ %70 (dışlananlar gerekçeli), radon CC ≤ 10 (aşanlar gerekçeli), ruff/bandit'te kritik bulgu yok. Rapor: `04_Static_Verification/Static_Analysis_Report.md`.
- [x] **🧪 MT-15 — Uçtan uca senaryo: "Elif'in Kahvecisi" bir haftası** 👤 Malik Enes Alpaslan

### Faz 17 — QA dokümanları ve v1.0 sürümü

> Ders yönergesinde istenen teslim belgeleri farklıysa kullanıcı bu fazı güncelleyebilir.

- [x] **T17.1 Test planı.** 👤 Malik Enes Alpaslan — `02_Test_Planning/Test_Plan.md`: kapsam, yaklaşım (seviyeler ve teknikler), ortam (SRS 2.6), giriş/çıkış ölçütleri, riskler.
- [x] **T17.2 İzlenebilirlik matrisi.** 👤 Malik Enes Alpaslan — `tools/traceability.py`: `@pytest.mark.req` etiketlerinden FR/NFR/BR → test listesi + sonuç tablosu üretir (`02_Test_Planning/Traceability.md`). Testi olmayan gereksinim kalmamalı (I/A doğrulamalılar gerekçeyle).
- [x] **T17.3 Test raporu.** 👤 Malik Enes Alpaslan — `05_Dynamic_Testing/Test_Report_v1.0.md`: test sayıları, geçen/kalan, coverage, performans sonuçları, manuel test sonuçları (`MANUAL_TESTS.md`'den), bilinen hatalar.
- [x] **T17.4 Kullanılabilirlik testi hazırlığı (NFR-07).** 👤 Malik Enes Alpaslan — Gözlem formu ve görev kartları (G1–G3), süre ölçüm tablosu: `06_Validation/Usability_Test.md`.
- [~] **T17.5 [KULLANICI] Kullanılabilirlik testi.** Geliştirici ekip dışından en az 3 kişiyle; sonuçlar forma işlenir, Claude rapora ekler. *Ertelendi (21.12.2026, CR-03): arayüz v2.0'da baştan yenileneceği için test yeni arayüzle T26.3'te yapılır.*
- [x] **T17.6 UAT paketi.** 👤 Malik Enes Alpaslan — `06_Validation/UAT_Guide.md`: bağımsız kabul ekibi için kurulum, test modu kullanımı, demo hesaplar, User_Stories §5'teki UAT senaryoları.
- [x] **🧪 MT-16 — v1.0 son kontrol: temiz kurulumdan çalıştırma** 👤 Malik Enes Alpaslan — 1. turda D-010 bulundu ve düzeltildi, 2. tur geçti; Release `v1.2.0`.
- [x] **T17.7 Sürüm etiketi.** 👤 Malik Enes Alpaslan — `v1.0`/`v1.1` 11–12.12.2026'da zaten atılmıştı; v2.0 öncesi güncel hâl **`v1.2.0`** (K-85). `08_Final_Assessment/Release_Notes.md` (v1.0, v1.1, v1.2.0), Release'i etiketten otomatik oluşturan `.github/workflows/release.yml`. Must gereksinimlerin tamamı karşılandı (Traceability); NFR-07 T26.3'e ertelendi.
- [x] **T17.8 Final değerlendirme raporu.** 👤 Malik Enes Alpaslan — Ders teslimindeki `VV_Summary_Report.md` + `Quality_Metrics_Report.md` ile karşılandı (K-85); v2.0 sonunda T26.4'te güncellenir.

### Faz 18 — v1.1: Kullanıcının kendi LLM anahtarı (değişiklik talebi)

> **Ertelendi (21.12.2026, CR-03, K-84):** v2.0 tüm yapay zekâ çağrılarını sunucu `.env`'indeki Google anahtarıyla yapar; kullanıcı başına anahtar ekranı v2.0 sonrasına bırakıldı ("API key koyma işini biraz geçe bırak"). Döngü bu fazı atlar.

- [~] **T18.1 Değişiklik talebi belgesi.** `07_Defect_Management/CR-01_Kullanici_LLM_Anahtari.md`: gerekçe, etkilenen gereksinimler (yeni FR önerisi, NFR-03 kapsamı, C-02 ile ilişki), etki analizi, kabul kriterleri, regresyon kapsamı. **Kullanıcı onayı alınmadan T18.2'ye geçilmez.**
- [~] **T18.2 Anahtar saklama.** `UserAIKey` modeli (AES-GCM şifreli), `GET/PUT/DELETE /api/me/ai-key`: kaydetmeden önce sağlayıcıya küçük bir doğrulama isteği, yanıtlarda yalnızca maskeli hâli (`sk-…a3F9`), loglarda asla.
- [~] **T18.3 Gerçek LLM adaptörleri.** Script/Caption/Topic arayüzlerinin gerçek uygulaması (sağlayıcı ve model seçimi bu görevde DECISIONS'a yazılır; Claude API kullanılacaksa `claude-api` becerisi okunur). Fabrika: anahtar varsa gerçek, yoksa mock. **LLM hatasında sessizce mock'a düşülmez** → `AI_SERVICE_UNAVAILABLE`. Testler HTTP katmanı taklit edilerek (ağa çıkmadan).
- [~] **T18.4 Frontend: Ayarlar → Yapay zekâ.** Sağlayıcı seçimi, anahtar girişi, doğrulama sonucu, maskeli gösterim, silme; hangi modda çalışıldığını gösteren rozet ("Demo içerik" / "Yapay zekâ").
- [~] **T18.5 Regresyon ve UAT düzeltmeleri.** v1.0 UAT'den gelen onaylı hatalar (`07_Defect_Management/Defect_Log.md`) burada alt görev olarak eklenir; tam `tools/check.sh` + ilgili manuel testlerin tekrarı.
- [~] **🧪 MT-17 [KULLANICI] — Kendi API anahtarıyla gerçek yapay zekâ senaryosu** (gerçek anahtarı yalnızca kullanıcı girer; Claude uygulamayı hazırlar ve bekler)
- [~] **T18.6 v1.1 sürümü.** Test raporu güncellemesi (`05_Dynamic_Testing/Test_Report_v1.1.md`, regresyon sonuçları), `08_Final_Assessment/Release_Notes.md` ve `Final_Report.md` güncellemesi, `git tag v1.1.0`, Release.

### Faz 19 — İsteğe bağlı gerçek demo modu: Gemini + Pixabay (CR-02)

Sunum demosu için `ADAPTER_MODE=real`: metin ve ses Gemini'den, görseller Pixabay'den (gerçek stok fotoğraf; Pexels yeni anahtar vermediği için K-76). Varsayılan `mock` kalır; otomatik testler ve UAT her zaman mock. Anahtarlar sunucu `.env`'inde (K-75); Faz 18'deki kullanıcı başına anahtar ekranının yerini tutmaz.

- [x] **T19.1 Karar ve değişiklik talebi.** `DECISIONS.md` K-75, `07_Defect_Management/CR-02_Gercek_Demo_Modu.md`. 👤 Malik Enes Alpaslan
- [x] **T19.2 HTTP katmanı + Gemini metin adaptörleri** (senaryo, açıklama, konu önerisi; JSON şemalı yanıt). Testler ağa çıkmaz (sahte HTTP istemcisi). 👤 Malik Enes Alpaslan
- [x] **T19.3 Gemini TTS + Pixabay görsel adaptörleri (ilk sürüm Pexels'ti, K-76 ile değişti)** (PCM → WAV; görsel arama ifadesi Gemini ile, foto 1080×1920'ye kırpılır). 👤 Malik Enes Alpaslan
- [x] **T19.4 `ADAPTER_MODE=real` bağlantısı** (`config.py` anahtar/model ayarları, eksik anahtarda açılışta `ConfigError`, `.env.example`). 👤 Malik Enes Alpaslan
- [x] **🧪 MT-18 [KULLANICI anahtarları] — Gerçek modda demo video** (kullanıcı `GEMINI_API_KEY`, `PIXABAY_API_KEY` değerlerini `.env`'e kendisi yazar; Claude uygulamayı gerçek modda başlatıp bir video üretir ve izler)

### v2.0 (CR-03) — Genel kurallar

> Ayrıntı ve gerekçe: `07_Defect_Management/CR-03_v2_Gercek_Servisler_ve_Yeni_Arayuz.md`, kararlar K-79…K-84. v2.0 işleri **T17.7 (v1.0 etiketi) bittikten sonra** başlar.
>
> - **Anahtarsız geliştirme:** Faz 20–24'teki hiçbir görev gerçek API anahtarı istemez. Gerçek adaptörler sahte HTTP istemcisiyle (`FakeHttp`) test edilir; testler ağa çıkmaz. Anahtar ve platform hesabı gerektiren her şey **Faz 25**'te toplanır (döngü orada durur).
> - **Tek sağlayıcı Google** (K-80): Gemini (metin + ses + video analizi), Google görsel modeli, Veo (klip), YouTube Data API — tek Google Cloud projesi, tek faturalama.
> - **Video başına < 1 $** (K-81): her render'dan önce maliyet tahmini; sınırı aşacak plan küçültülür (klip kısaltılır/kaldırılır), yine aşıyorsa render başlamaz.
> - **Mock'un yeni yeri** (K-82): mock/sandbox adaptörleri yalnızca otomatik testler, UAT test modu ve anahtarsız "deneme modu" içindir. Arayüz deneme modunda bunu açıkça gösterir.
> - Yeni gereksinimler SRS v2.0'dan (T20.2) okunur; testler `@pytest.mark.req("FR-2x")` ile etiketlenir.
> - Arayüz metinleri T21.1'deki **terimler sözlüğüne** uyar.
> - **Kalite çıtası** (CLAUDE.md §4.1): dümenden hiçbir şey yok, her ekran ekran görüntüsüyle kullanıcı gözüyle eleştirilir, her üretilen video/metin gerçekten incelenir; kalite kararları için kullanıcıya sorulmaz.

### Faz 20 — v2.0 hazırlık: gereksinimler ve kararlar (CR-03)

- [x] **T20.1 Değişiklik talebi ve kararlar.** `07_Defect_Management/CR-03_v2_Gercek_Servisler_ve_Yeni_Arayuz.md`, `DECISIONS.md` K-79…K-84, bu faz listesi. 👤 Malik Enes Alpaslan
- [x] **T20.2 SRS v2.0.** 👤 Malik Enes Alpaslan — `01_Requirements/src/SRS_v2.0.md` (v1.1 dosyası değişmedi). Yeni: FR-20…FR-25, NFR-10, NFR-11, BR-19…BR-23, C-08, C-09; değişen: C-01, NFR-02 (DENEME modu), NFR-07 (G4), 6.1–6.5, 5.5 notu; Ek A.4. Sayısal varsayımlar K-86.
- [x] **T20.3 İzlenebilirlik ve test planı güncellemesi.** 👤 Malik Enes Alpaslan — `traceability.py --v2` → `02_Test_Planning/Traceability_v2.0.md` (12 yeni madde testsiz, NFR-07/NFR-10 bekliyor); MT artık yalnızca "Geçti" sonucu varsa kanıt sayılıyor; `Test_Plan.md` Ek B.

### Faz 21 — Arayüz yenileme: herkesin anlayacağı AIVO

Hedef: hiç bilmeyen bir esnaf, yardım almadan marka bilgisini girip ilk videosunu üretebilmeli ve paylaşımını planlayabilmeli. İş kuralları ve API **değişmez**; yalnızca frontend.

- [x] **T21.1 Terimler sözlüğü ve bilgi mimarisi.** 👤 Malik Enes Alpaslan — `03_Application/UI_GLOSSARY.md` (yazım ilkeleri, 60+ terim, durum metinleri ve renkleri, menü/adresler, ana akışlar), K-87, MT-19 adımları `MANUAL_TESTS.md`'de.
- [x] **T21.2 Tasarım sistemi.** 👤 Malik Enes Alpaslan — `src/styles/` (belirteçler, açık tema, kontrast testi), `src/ui/` 9 bileşen + `EmptyState`, yan menü/üst çubuk/alt menü yerleşimi, v2 adresleri (`/videolar`, `/paylasimlar`, `/otomatik-planlar`, `/hesaplar`, `/markam`) ve eski adres yönlendirmeleri; K-88. 375/1440 px tarayıcıda kontrol edildi.
- [x] **T21.3 Giriş, kayıt ve ilk kurulum rehberi.** 👤 Malik Enes Alpaslan — `AuthShell` (tanıtım paneli + form), yeni ana sayfa (karşılama, `SetupGuide` 3 adım + ilerleme, Video hakkın / Kontrol bekleyenler / Yaklaşan paylaşımlar / Son videolar / Otomatik planlar kartları), durum etiketleri sözlüğe göre, `lib/statusTone.ts`; K-89. 375/1440 px tarayıcıda yeni hesapla denendi.
- [x] **T21.4 Marka ekranı.** 👤 Malik Enes Alpaslan — dört kartlı form, örnek cümleli ton seçimi, canlı özet, ilk kayıtta sıradaki adım önerisi, sözlüğe uygun sektör adları ve "sen" dilinde hata mesajları; K-90. 375/1024 px tarayıcıda denendi (1024 px'te sıkışma bulundu ve düzeltildi).
- [x] **T21.5 "Yeni video" sihirbazı ve video ayrıntısı.** Adımlar: Konu → Video metni (AI ile/kendim yazarım) → Oluştur (ilerleme çubuğu, tahmini süre) → İzle → Paylaşım yazısı → Paylaş/zamanla. Proje ayrıntısındaki paneller bu adımlara göre yeniden düzenlenir; her durum için "şimdi ne yapmalıyım?" yönlendirmesi. 👤 Malik Enes Alpaslan
- [x] **T21.6 Paylaşımlar, takvim ve kontrol ekranları.** Yayın listesi yerine haftalık takvim + liste görünümü; "Paylaşmadan önce kontrol et" (onay) kuyruğu kartlarla; deneme geçmişi sade dille. 👤 Malik Enes Alpaslan
- [x] **T21.7 Otomatik video planları (seriler) ve sıradaki konular.** Seri formu sade dille ("Her Pazartesi ve Perşembe 18:00'de, şu konulardan video üret"), konu kuyruğu sürükle-bırak yerine yukarı/aşağı düğmeleri, çalıştırma geçmişi zaman çizelgesi. 👤 Malik Enes Alpaslan
- [x] **T21.8 Bildirimler, hesaplar, yönetici ve hata metinleri.** Hata sözlüğündeki mesajların sadeleştirilmesi (kod aynı kalır), boş ekranlar, deneme modu şeridi ("Deneme modundasın: videolar örnek görsellerle üretilir"). 👤 Malik Enes Alpaslan
- [x] **🔍 T21.9 Öz denetim — arayüz.** Tüm ekranlar 375 px ve 1440 px'te ekran görüntüsüyle CLAUDE.md §4.1 listesine göre gözden geçirilir; kusurlar düzeltilir; kanıt `06_Validation/evidence/v2_ui/`. 👤 tigergetir — 11 kusur düzeltildi (K-95); kanıt ve tablo `06_Validation/evidence/v2_ui/README.md`.
- [x] **T21.F1 — Düzelt D-008: deneme izin sayfası herkese aynı örnek hesap adını öneriyor** (MT-19 1. tur; ikinci kullanıcı hesap bağlayamıyordu). 👤 tigergetir
- [x] **🧪 MT-19 — Yeni arayüz: ilk kez gelen kullanıcı** (deneme modunda; kayıt → rehber → marka → ilk video → zamanlanmış paylaşım; her ekranda terimler sözlüğüne uyum ve konsol hatası yok; adımlar T21.1'de `MANUAL_TESTS.md`'ye yazılır)

### Faz 22 — Gerçek yapay zekâ video hattı (Google, video başına < 1 $)

- [x] **T22.1 Model ve fiyat doğrulaması.** Google'ın resmi fiyat/model sayfalarından (ai.google.dev) güncel adlar ve fiyatlar: metin (Gemini Flash), TTS, görsel (Imagen 4 Fast veya Gemini Flash Image), Veo (Lite/Fast, 720p, sesli/sessiz). `.env.example`'a model adları, `app/pricing.py`'ye birim fiyat tablosu (ayar ile değiştirilebilir). 30 sn'lik örnek video maliyet hesabı DECISIONS'a. 👤 tigergetir — Imagen ve Veo 3.1 önizleme kapanmış → `gemini-3.1-flash-image` + `gemini-omni-1.2-flash`; `app/pricing.py`, `VIDEO_COST_LIMIT_USD` (0,10–5,00), 30 sn ≈ 0,78 $ (K-96).
- [x] **T22.2 Görsel adaptörü (Google).** `adapters/real/google_image.py`: sahne görsel tarifinden marka tonuna uygun istem, 9:16 üretim, 1080×1920'ye ölçekleme; güvenlik filtresi reddinde bir kez yumuşatılmış istemle tekrar; Pixabay yedek olarak kalır (K-80). Sahte HTTP testleri. 👤 tigergetir — `adapters/real/google_image.py` (`interactions` API, 9:16 1K, ret → 1 kez sade tanım); Pixabay çalışma anında yedek değil, yalnızca ayarla seçilir (K-97, kullanıcı gözden geçirmeli).
- [x] **T22.3 Açılış klibi adaptörü (Veo).** Yeni Protocol `VideoClipProvider` (`base.py`); uzun süren işlem (operation) sorgulama, zaman aşımı, indirme; 9:16, 720p, 4–8 sn. Sahte HTTP testleri (bekleyen → biten → hata). 👤 tigergetir — Veo kapandığı için Gemini Omni: `adapters/real/google_clip.py`, `base.VideoClipProvider` (URI teslimi + dosya sorgulama, K-98).
- [x] **T22.4 Hareket ve kurgu.** `FfmpegVideoComposer`: görsellere Ken Burns (yavaş yakınlaşma/kayma), sahne geçişleri (xfade), klibin videonun başına eklenmesi, altyazı stili yenileme (okunaklı kutu, kelime vurgusu yok). Render ölçümü (`tools/perf/run_render_benchmark.sh`) yeniden. 👤 tigergetir — Ken Burns (dönüşümlü yakınlaşma/uzaklaşma), 0,4 sn geçiş, sabit altyazı katmanı, sessiz açılış klibi (K-99); NFR-02 yeniden ölçüldü: 10/10, medyan 62 sn.
- [x] **T22.5 Maliyet tahmini ve sınırı.** `services/cost.py`: plan (sahne sayısı, klip süresi, TTS karakteri) → tahmini $; `VIDEO_COST_LIMIT_USD` (varsayılan 1.00); aşımda önce klip kısaltılır/kaldırılır, yine aşıyorsa `COST_LIMIT_EXCEEDED`. Gerçekleşen maliyet `RenderJob`'a yazılır (göç). Sınır değer ve karar tablosu testleri. 👤 tigergetir — `services/cost.py` (6 → 4 → klipsiz, eşit izinli), `start_render` sırası durum → maliyet → kota, göç 0015, hata katalog testleri SRS v2.0'a geçti (K-100, kullanıcı gözden geçirmeli).
- [x] **T22.6 Hattın bağlanması.** Fabrika: `ADAPTER_MODE=real` → Google adaptörleri; render servisi: senaryo → görseller (paralel, en fazla 3) → klip → ses → kurgu; ilerleme yüzdesi proje yanıtında (`render_progress`), frontend ilerleme çubuğu. Hata eşleme SRS 6.5'e. — *Kısmen yapıldı (22.12.2026, tigergetir): `GET /api/projects/{id}/cost-estimate` (K-101). Kalan: fabrika bağlantısı, render hattı, ilerleme yüzdesi, arayüz; görev sahipsiz.* 👤 Malik Enes Alpaslan
- [x] **T22.7 Daha iyi senaryo.** Gemini istemlerinin yenilenmesi: ilk 2 sn kanca cümlesi, sahne başına görsel tarifi (kamera açısı, ışık, marka renkleri), CTA; JSON şeması genişletmesi. Yasaklı kelime ve FR-06b kontrolleri aynen. 👤 Malik Enes Alpaslan
- [x] **🔍 T22.8 Öz denetim — video kalitesi.** Deneme modunda 3 farklı sektör için video üretilir, kareler çıkarılıp incelenir (kurgu, geçiş, altyazı okunurluğu, CTA); gerçek mod istemleri ve görsel tarifleri sahte HTTP kayıtları üzerinden okunup iyileştirilir. 👤 Malik Enes Alpaslan
- [~] **🧪 MT-20 — Video hattı deneme modunda** (anahtarsız: ilerleme çubuğu, maliyet tahmini gösterimi, sınır aşımı mesajı, hareketli/geçişli video oynatma) — *Ertelendi (22.12.2026, K-102): kullanıcı isteğiyle kapsamlı testler azaltıldı; T22.8 öz denetiminde tarayıcıda kısa kontrol yeterli.*

### Faz 23 — Gerçek sosyal medya yayını (YouTube + Instagram + TikTok)

- [x] **T23.1 Platform araştırması ve kararlar.** Resmi dokümanlardan: OAuth kapsamları, dönüş adresi kuralları (localhost/https; gerekirse yerel tünel), belirteç süreleri ve yenileme, yükleme yöntemi (YouTube resumable; Instagram Reels: yerel dosya yükleme mi herkese açık URL mi; TikTok `FILE_UPLOAD`), denetlenmemiş uygulama kısıtları, kota. Karar K-xx; Faz 25 için kullanıcı kurulum adımları taslağı `06_Validation/Platform_Setup.md`. 👤 Malik Enes Alpaslan
- [x] **T23.2 Ortak OAuth altyapısı.** `SocialAccount`'a yenileme belirteci, süre, kapsam alanları (şifreli; göç); `services/social_accounts` gerçek yetkilendirme adresi ve kod → belirteç değişimi; süresi dolmadan yenileme (tick görevi); yenileme başarısızsa hesap "Yeniden bağlan" durumuna ve bildirim. Sandbox akışı test modunda aynen kalır. 👤 Malik Enes Alpaslan
- [x] **T23.3 YouTube yayıncısı.** `adapters/real/youtube.py`: `videos.insert` resumable yükleme, başlık/açıklama/etiket, `#Shorts`, görünürlük; kota ve hata eşleme (BR-09 geçici/kalıcı). Sahte HTTP testleri. 👤 Malik Enes Alpaslan
- [x] **T23.4 Instagram Reels yayıncısı.** `adapters/real/instagram.py`: konteyner oluştur → işlenmesini bekle → yayınla; T23.1 kararına göre yükleme; hata eşleme. Sahte HTTP testleri. 👤 Malik Enes Alpaslan
- [x] **T23.5 TikTok yayıncısı.** `adapters/real/tiktok.py`: creator info → init → dosya yükleme → durum sorgulama; denetlenmemiş uygulamada görünürlük `SELF_ONLY` (arayüzde açıkça belirtilir). Sahte HTTP testleri. 👤 Malik Enes Alpaslan
- [x] **T23.6 Hesaplar ekranı.** Platform kartları ("YouTube hesabını bağla"), bağlı hesabın adı/resmi, durum (Bağlı / Yeniden bağlanmalı / Yalnızca gizli paylaşabilir), kaldırma; yayın ayrıntısında platformdaki videoya bağlantı. 👤 Malik Enes Alpaslan
- [x] **🔍 T23.7 Öz denetim — bağlantı ve yayın akışı.** Her platform için hata durumları (izin reddi, süresi dolmuş belirteç, kota, denetlenmemiş uygulama) arayüzde anlaşılır ve çözüm yolu gösteriyor mu; kusurlar düzeltilir. 👤 Malik Enes Alpaslan
- [~] **🧪 MT-21 — Hesap bağlama ve yayın akışı (test modu, sandbox)** (anahtarsız: yeni ekranlarla bağlama, yeniden bağlanma uyarısı, zamanlanmış yayının sandbox'a gitmesi) — *Ertelendi (22.12.2026, K-102): kullanıcı isteğiyle kapsamlı testler azaltıldı; T23.7 öz denetiminde tarayıcıda kısa kontrol yeterli.*

### Faz 24 — Trend ajanı: YouTube'da markana uygun popüler videolar

Ajan hattı (arka plan işi, her adım ayrı ve test edilebilir): **Araştırmacı** (marka profilinden arama ifadeleri) → **Toplayıcı** (YouTube Data API: kısa videolar, son 30 gün, Türkiye/Türkçe, izlenme/gün sıralaması) → **Analist** (Gemini videoyu YouTube bağlantısından izler: konu, ilk 3 sn kancası, format, neden tuttu) → **Uyarlayıcı** (markaya özgü video fikirleri: başlık, kanca, sahne taslağı) → **Denetçi** (yasaklı kelime, marka tonu, kopya değil "benzer" olma kuralı).

- [x] **T24.1 Veri modeli ve kurallar.** `TrendReport` (marka, durum, tarih), `TrendVideo` (YouTube kimliği, başlık, kanal, izlenme, yayın tarihi, analiz JSON), `TrendIdea` (başlık, kanca, sahne taslağı, kaynak videolar, durum); göç; günlük rapor sınırı ve önbellek (aynı gün tekrar istenirse API'ye çıkılmaz). Kurallar `rules/trends.py`. 👤 Malik Enes Alpaslan
- [x] **T24.2 YouTube arama adaptörü.** `adapters/real/youtube_search.py` (`search.list` + `videos.list`, API anahtarıyla; kota hesabı: rapor başına ≤ 600 birim); mock karşılığı (sabit örnek videolar). Sahte HTTP testleri. 👤 Malik Enes Alpaslan
- [x] **T24.3 Video analiz adaptörü.** Gemini'ye YouTube URL'si (`file_data`) + JSON şemalı analiz istemi; erişilemeyen/çok uzun videoda atla. Mock karşılığı. 👤 Malik Enes Alpaslan
- [x] **T24.4 Ajan hattı servisi.** `services/trends.py`: beş adım, her adımın çıktısı DB'de; adım hatasında rapor `FAILED` + anlaşılır neden; arka plan işi + ilerleme. Denetçi kuralları için karar tablosu testleri. 👤 Malik Enes Alpaslan
- [x] **T24.5 Fikirden üretime.** "Bu fikirle video oluştur" → yeni video (senaryo istemine fikir + kaynak analiz eklenir); "Otomatik plana ekle" → seri konu kuyruğuna (BR-15 kuralları). İsteğe bağlı: seri ayarı "konuları trend fikirlerinden doldur". 👤 Malik Enes Alpaslan
- [x] **T24.6 Fikirler ekranı.** "Fikirler" sayfası: "Trendleri tara" düğmesi, ilerleme, kaynak video kartları (küçük resim, izlenme, neden tuttu), fikir kartları ve eylem düğmeleri; YouTube videosu yeni sekmede açılır. 👤 Malik Enes Alpaslan
- [x] **🔍 T24.7 Öz denetim — trend fikirleri.** 3 farklı marka profiliyle (kafe, butik, kuaför) fikirler okunur: markaya uygun, uygulanabilir, kopya değil, Türkçesi doğal mı; istemler iyileştirilir.
- [~] **🧪 MT-22 — Trend fikirleri (deneme modu)** (anahtarsız, mock kaynakla: tara → fikirler → fikirden video → otomatik plana ekle) — *Ertelendi (22.12.2026, K-102): kullanıcı isteğiyle kapsamlı testler azaltıldı; T24.7 öz denetiminde tarayıcıda kısa kontrol yeterli.*

### Faz 25 — Anahtarlar, hesaplar ve gerçek uçtan uca testler [KULLANICI]

> Döngü bu fazda durur: her madde kullanıcının bir işlem yapmasını gerektirir. Claude adımları `06_Validation/Platform_Setup.md`'ye göre tek tek anlatır, kullanıcı tamamlayınca testi kendisi yürütür. Anahtarları yalnızca kullanıcı `.env`'e yazar.

- [x] **T25.1 [KULLANICI] Google Cloud kurulumu.** Proje, faturalama (bütçe uyarısı önerilir: aylık 10 $), Gemini API anahtarı (`GEMINI_API_KEY`), YouTube Data API v3 etkinleştirme + API anahtarı (`YOUTUBE_API_KEY`), OAuth istemcisi (`YOUTUBE_CLIENT_ID/SECRET`), test kullanıcısı olarak kendi Google hesabı.
- [x] **🧪 MT-23 [KULLANICI anahtarları] — Gerçek yapay zekâ videosu** 👤 Malik Enes Alpaslan (gerçek modda 30 sn'lik video; görsel kalitesi, klip, ses, altyazı; gerçekleşen maliyet < 1 $)
- [x] **🧪 MT-24 [KULLANICI anahtarları] — Gerçek trend raporu** 👤 Malik Enes Alpaslan (markaya uygun gerçek YouTube Shorts listesi, analizler, fikirler, fikirden gerçek video)
- [x] **🔍 T25.1b Öz denetim — gerçek çıktılar.** 👤 Malik Enes Alpaslan MT-23/24'te üretilen gerçek videolar ve fikirler §4.1/3'e göre incelenir; "paylaşılmaya utanılmayacak" düzeyde değilse istem/kurgu/model ayarı düzeltilip yeniden üretilir (maliyet sınırı içinde).
- [x] **T25.2 [KULLANICI] Platform uygulamaları.** YouTube kanalı; Instagram İşletme/İçerik Üreticisi hesabı + Facebook sayfası + Meta geliştirici uygulaması; TikTok geliştirici uygulaması (Content Posting API). İstemci kimlikleri `.env`'e. İnceleme/denetim başvuruları (sonuçları beklenmez).
- [x] **🧪 MT-25 [KULLANICI hesapları] — Gerçek yayın: YouTube ve Instagram** (YouTube: gizli/herkese açık, Instagram Reels; TikTok K-121 ile kapsam dışı; zamanlanmış yayın, belirteç yenileme, hesap kaldırma)

### Faz 26 — v2.0 kalite güvencesi ve sürüm

- [~] **T26.1 Regresyon ve statik analiz.** Tam `tools/check.sh`, v1.0 MT'lerinden yeni arayüzle değişenlerin güncellenip yeniden yürütülmesi (MT-04…MT-15 seçili), `04_Static_Verification/` raporu güncellemesi. — *Ertelendi (22.12.2026, K-102): v1.0 MT'lerinin yeniden yürütülmesi yok; yalnızca `tools/check.sh` (T26.4 öncesi) ve statik analiz raporunun güncellenmesi T26.4'e eklendi.*
- [~] **T26.2 Performans.** Gerçek servislerle render süresi ve maliyet ölçümü (5 video), trend raporu süresi; `05_Dynamic_Testing/reports/`. — *Ertelendi (22.12.2026, K-102): 5 gerçek videolu ölçüm yok; gerçek maliyet/süre MT-23'teki tek videoyla raporlanır.*
- [~] **T26.3 [KULLANICI] Kullanılabilirlik testi (yeni arayüz).** *Ertelendi (23.12.2026): kullanıcı kararı — gerçek kişilerle test yapılmayacak; uygulamanın kullanıcının bilgisayarında çalışması yeterli (K-124).* T17.5'in yerine: ekip dışından en az 3 kişi, `06_Validation/Usability_Test.md` görev kartları yeni terimlerle güncellenir.
- [x] **T26.4 v2.0 sürümü.** 👤 Malik Enes Alpaslan (K-102: önce tam `tools/check.sh` ve `04_Static_Verification/` raporu güncellemesi) `05_Dynamic_Testing/Test_Report_v2.0.md`, izlenebilirlik matrisi, `Release_Notes.md`, `Final_Report.md` güncellemesi, `git tag v2.0.0`, GitHub Release (kullanıcı onayıyla).

## 4. Oturum günlüğü

### 25.12.2026 — Malik Enes Alpaslan (Claude, macOS)
- Proje kapatıldı: `.env`'deki API anahtarları silindi, mod `mock`. README proje tanıtımı olarak yeniden yazıldı.
- CI: süre sınırı 20 → 40 dk (testler sınıra takılıyordu); gizli bilgi taramasındaki yanlış alarm düzeltildi (sunumdaki gömülü videonun base64 metni `AKIA…` kalıbına uyuyordu).

### 23.12.2026 — Malik Enes Alpaslan (Claude, macOS)
- T25.2 tamamlandı (Instagram birleşik giriş, K-122; TikTok kapsam dışı, K-121); 🧪 MT-25 geçti: YouTube Shorts ve Instagram Reels'e gerçek zamanlanmış yayın.
- D-014 düzeltildi (`#Shorts` eklenirken etiket kesilmesi). T26.3 kullanıcı kararıyla ertelendi (K-124).
- T26.4: statik analiz v2.0, `Test_Report_v2.0.md`, `Traceability_v2.0.md`, sürüm notları, V&V/kalite raporları, öğretici `02_Test_Planning/Test_Rehberi.md`; `v2.0.0` etiketi ve GitHub Release.

### 22.12.2026 — Malik Enes Alpaslan (Claude, /loop, macOS)
- T24.2–T24.7 bitti: YouTube arama ve video analiz adaptörleri, trend ajan hattı, fikirden video / otomatik plan, Fikirler ekranı, öz denetim (K-114…K-119).
- Tam check.sh yeşil: 2446 test, ≈ 11 dk (paralel).

### 21–22.12.2026 — tigergetir (Claude, /loop, Windows 11)
- İlk Windows kurulumu: uv/FFmpeg winget ile, `.env`; `check.sh`/`dev.sh`/render ölçüm betiği Windows'ta çalışır (macOS davranışı aynı). Tam `check.sh` burada paralel pytest ile ≈ 10 dk.
- Biten: 🔍 T21.9 (11 kusur, K-95), T21.F1 (D-008), 🧪 MT-19 (2. turda geçti), T22.1 (Imagen/Veo kapanmış → Nano Banana + Gemini Omni, K-96), T22.2 (K-97), T22.3 (K-98), T22.4 (hareketli kurgu, NFR-02 10/10, K-99), T22.5 (K-100), T22.6 kısmi (K-101).
- Kullanıcı isteği (00:40): kapsamlı test görevleri ertelendi (MT-20/21/22, T26.1, T26.2 → [~]) ve check.sh pytest paralel (pytest-xdist) — K-102.
- Gözden geçirilecek: K-97, K-100, K-101, K-102 (VARSAYIM / kapsam).

### 21.12.2026 — Malik Enes Alpaslan (Claude)
- v2.0 planlandı: CR-03 (yeni arayüz, Google ile gerçek video hattı < 1 $/video, üç platforma gerçek yayın, YouTube trend ajanı), K-79…K-84, Faz 20–26 görevleri.
- Yeni işaret `- [~]` (ertelendi, döngü atlar): T17.5 ve Faz 18. MT-16, T17.7'nin önüne alındı.
- /loop: MT-16 temiz kurulumda D-010 bulundu (`dev.sh` .env ile TEST_MODE'u eziyordu) → düzeltildi, MT-16 geçti. `v1.0`/`v1.1` zaten varmış → `v1.2.0` + otomatik Release iş akışı (K-85).

### 15.12.2026 — Malik Enes Alpaslan (Claude)
- Faz 19 (CR-02, K-75): isteğe bağlı gerçek demo modu — Gemini metin + TTS, Pixabay görsel adaptörleri (Pexels anahtar vermiyor → K-76); varsayılan mock, testler ağa çıkmaz.
- D-009 düzeltildi (onay testleri saat sabitlendi).
- Gemini 503 ("Yapay zekâ servisine ulaşılamıyor") → yeniden deneme + yedek model (K-78).
- MT-18 geçti: gerçek modda demo video (Gemini + Pixabay). Yol üstünde: metin modeli `gemini-3.5-flash-lite`, Pixabay için User-Agent, Türkçe karakter istemi (K-77).

<!-- En yeni kayıt en üstte. Biçim: ### GG.AA.YYYY — Ad · Görevler: ... · Not: ... -->

### 13.12.2026 — Malik Enes Alpaslan (Claude)
- **D-007 düzeltildi:** `.gitattributes` (LF), Windows için `tools/dev.ps1`, README / Kurulum rehberi / UAT kılavuzunda sanal makinesiz Windows kurulumu. `dev.ps1` Windows'ta doğrulanmayı bekliyor.

### 11.12.2026 (3) — Malik Enes Alpaslan (Claude, /loop)
- **Faz 13–16:** 🧪 MT-12, T14.1 bildirim API'si, T14.2 bildirimler + pano, 🧪 MT-13, T15.1–T15.3 yönetici (liste, askıya alma/plan, ekran), 🧪 MT-14, T16.1 yeniden başlatma (SIGKILL testi), T16.2 erişim matrisi, T16.3 hassas veri, T16.4 girdi güvenliği, T16.5 referans verisi, T16.6 yük testi (geçti). Hepsi push'lu; kontroller yeşil (1991 test, kapsam %100).
- **Devir:** Oturum burada durduruldu; ekip arkadaşı sıradaki görevden (`GELISTIRME.md` §1) `/loop kaldığın yerden devam et` ile sürdürecek. Çalışma klasörü temiz.
- **Tuzaklar:** (1) Commit'i `check.sh | grep` zincirine bağlama — grep'in çıkış kodu döner; `check.sh > log; echo EXIT=$?` kullan. (2) Kayıt adımlarını `git stash && pull && stash pop` zincirine bağlama — değişiklik yalnız yeni dosyadaysa stash boş kalır, zincir kırılır. (3) İki oturumlu MT'lerde Chrome eklentisi yoksa yerleşik tarayıcıda `http://localhost:5173` ve `http://[::1]:5173` ayrı kökenlerdir.
- Gözden geçirilecek kararlar: K-52…K-70.

### 11.12.2026 (2) — Malik Enes Alpaslan (Claude, /loop)
- **Faz 10–13:** T11.3–T11.5 konu kuyruğu/AI önerisi/seri ekranları, 🧪 MT-10 (geçti); T12.1–T12.6 seri çalıştırma, üretim hattı, konu yaşam döngüsü, test modu run-next, çalıştırma geçmişi, 🧪 MT-11 (geçti); T13.1 onay/ret, T13.2 süre dolumu, T13.3 onay bekleyenler ekranı.
- Devir: MT-12 de bu oturumda yürütüldü (geçti); sıradaki T14.1. Çalışma klasörü temiz, her şey push'lu (son commit 42ce3d2).
- Not: T13.2 commit'i (4be1295) tam kontroller bitmeden push'landı; ardından aynı kodla `tools/check.sh` yeniden koşuldu, tümü yeşil (1736 test). Kontrol sonucu belli olmadan commit atılmamalı (`check.sh | grep` zinciri grep'in çıkış kodunu döndürür). Kayıt adımlarını `&&` ile `git stash`/`pull`'a bağlama: değişiklik yalnızca yeni dosyadaysa stash boş kalır ve zincir kırılır (T14.1, T16.3'te kayıt ayrı commit'le tamamlandı).
- Gözden geçirilecek kararlar: K-48…K-59.

### 11.12.2026 — Malik Enes Alpaslan (Claude, /loop)
- **Faz 9:** T9.2 yayın planlama (SRS 5.3 karar tablosu), T9.3 iptal/yeniden zamanlama, T9.4 listeleme, T9.5 geriye dönük bağlantılar (FR-07d, FR-04d), T9.6 yayın ekranları, 🧪 MT-08 (geçti).
- Ek bulgu D-004 (AC-05.4 yönlendirme) düzeltildi; tarayıcı doğrulaması bekliyor (§2).
- Gözden geçirilecek kararlar: K-38 (SRS çelişkisi: 5.3 C7 ↔ BR-13 kodu), K-39…K-41.

### 10.12.2026 (6) — Malik Enes Alpaslan (Claude, /loop)
- **Faz 3 tamamlandı:** T3.2 yasaklı kelime denetleyicisi, T3.3 profil zorunluluğu, T3.4 marka profili ekranı, 🧪 MT-03 (ilk denemede geçti).
- **Faz 4 tamamlandı:** adaptör arayüzleri/fabrika/hata enjeksiyonu, mock senaryo/açıklama/konu, mock ses ve görsel, gerçek FFmpeg birleştirici, sandbox platform + onay sayfası, zaman aşımı sarmalayıcısı.
- Gözden geçirilecek varsayımlar: K-19…K-24. Claude in Chrome T4.6'da bağlı değildi; yerleşik tarayıcı kullanıldı.

### 10.12.2026 (5) — Malik Enes Alpaslan (Claude, /loop)
- **Faz 2 tamamlandı:** T2.1 kullanıcı + create-admin, T2.2 kayıt, T2.3 giriş/çıkış/kilit, T2.4 yetkilendirme + NFR-04 erişim matrisi, T2.5 ekranlar, T2.6 demo veri, 🧪 MT-02 (2. denemede geçti).
- İlk hata kaydı D-001 (geçersiz belirteçle /kayit → /giris) MT-02'de bulundu, T2.F1'de düzeltildi ve doğrulandı.
- Gözden geçirilecek varsayımlar: K-15 (kayıt yanıtı), K-16 (BR-10 ayrıntıları), K-17 (/api/auth/me).

### 10.12.2026 (4) — Malik Enes Alpaslan (Claude, /loop)
- T0.8 Chrome bağlandı; **Faz 1 tamamlandı**: T1.2 veritabanı, T1.3 saat, T1.4 hata kataloğu, T1.5 maskeli loglama, T1.6 kriptografi, T1.7 arka plan işleri, T1.8 bildirimler, T1.9 frontend iskeleti.
- Gözden geçirilecek varsayımlar: K-13 (405→404), K-14 (uzun parola ön özetleme). Not: küçük düzeltmeler dahil her commit'ten önce `tools/check.sh` (1068ee4'te atlanınca CI kırıldı).

### 10.12.2026 (3) — Malik Enes Alpaslan
- Repo aşama numaralı klasör yapısına taşındı (K-10): kod `03_Application/`, betikler `tools/`, TASKS + PROGRESS → `GELISTIRME.md`; 02/04/05/06/07/08 klasörleri ve `Defect_Log.md` açıldı; T17.8 (final rapor) eklendi.
- `config.ROOT_DIR` yeni yapıya göre düzeltildi; tüm kontroller yeşil, uygulama yeni yerinden açılıyor.

### 10.12.2026 (2) — Malik Enes Alpaslan
- Faz 0 bitti: T0.1–T0.7, MT-01 geçti. CI yeşil.
- GitHub token'ına `workflow` izni eklendi (CI dosyası push edilebiliyor).

### 10.12.2026 — Malik Enes Alpaslan
- Gereksinimler okundu; teknoloji (FastAPI + React), mock stratejisi ve v1.1 değişiklik talebi kararlaştırıldı.
- Repo oluşturuldu, ilk commit yüklendi.
- Proje hafızası kuruldu: `CLAUDE.md`, `GELISTIRME.md`, `ARCHITECTURE.md`, `TESTING.md`, `MANUAL_TESTS.md`, `DECISIONS.md`, `PROGRESS.md`. 👤 Malik Enes Alpaslan
