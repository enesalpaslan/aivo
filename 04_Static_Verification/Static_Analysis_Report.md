# Statik Analiz ve Bakım Yapılabilirlik Raporu (NFR-09)

- **Güncel sürüm:** v2.0 (23.12.2026, T26.4) · **Kod:** v1.0 = `11aca35`, v1.1 = `3295ee6`, v2.0 = `v2.0.0` etiketi
- **Sonuç (v2.0):** **Geçti.** (a) kapsam eşikleri aşıldı, (b) CC > 10 fonksiyon yok, (c) kritik/blocker açık bulgu yok.
- **Yeniden üretme:** `tools/check.sh` (tüm kontroller, her görevde koşar). Arayüz kapsamı ayrıca: `cd 03_Application/frontend && npm run test:coverage`.

## v2.0 ölçümleri (23.12.2026)

v2.0 (CR-03) ile kod tabanı büyüdü: gerçek Google video hattı (Gemini metin/ses/görsel/klip), YouTube ve Instagram gerçek yayın adaptörleri, OAuth akışları, trend ajanı ve yeni arayüz. Aynı araçlar ve aynı eşiklerle ölçüldü.

| Ölçüt | Hedef | Backend (Python) | Frontend (TypeScript/React) | Sonuç |
|---|---|---|---|---|
| (a) Statement coverage | ≥ %80 | **%99,4** (6.629 / 6.679, ölçüm anına göre ±) | **%96,0** (1.757 / 1.830) | Geçti |
| (a) Branch coverage | ≥ %70 | **%97,0** (1.029 / 1.064) | **%92,0** (1.592 / 1.731) | Geçti |
| (b) Fonksiyon başına CC | ≤ 10 | En yüksek 10; > 10 olan **0** (961 blok, ortalama 2,42 — A) | oxlint varsayılan kuralları | Geçti |
| (c) Kritik/blocker bulgu | 0 | ruff 0, mypy (strict, 123 dosya) 0, bandit orta/yüksek 0 | oxlint 0, tsc 0 | Geçti |

Testler: backend **2.456** (pytest, `pytest-xdist` ile paralel ≈ 12 dk), frontend **346** (Vitest, 27 dosya) — hepsi geçti. Arayüz ek kapsam: fonksiyon %94,3 (673 / 714), satır %96,7 (1.552 / 1.605).

Backend kapsamı %100'den %99,4'e indi: kapsanmayan satırların neredeyse tamamı gerçek dış servis adaptörlerinde (`adapters/real/`) yalnızca gerçek ağda oluşan nadir hata dallarıdır (ör. Google işinin beklenmedik biçimde dönmesi). Testler ağa çıkmadığından (C-01) bu dallar sahte HTTP istemcisiyle sınandı; sınanamayanlar gerçek modda tarayıcı kabul testlerinde (MT-18, MT-23, MT-24, MT-25) çalıştırıldı.

### v1.1 → v2.0 karşılaştırması (backend `app/`)

| Ölçüt | Araç | v1.1 | v2.0 | Değişim |
|---|---|---|---|---|
| LOC / SLOC / LLOC | radon raw 6.0.1 | 8.940 / 6.491 / 5.534 | 13.819 / 10.256 / 8.383 | +%55 / +%58 / +%51 |
| Yorum + docstring satırı | radon raw | 230 + 458 | 404 + 657 (+478 tek satır) | artış |
| Kaynak dosya | mypy | 101 | 123 | +22 |
| Kod bloğu / ortalama CC | radon cc | 611 / 2,24 | 961 / 2,42 | ≈ (A sınıfı korundu) |
| En yüksek CC / CC > 10 | radon cc | 10 / 0 | 10 / 0 | — |
| Maintainability Index (ortalama / en düşük) | radon mi | 73,7 / 41,0 | 69,3 / 22,8 | düşüş, hâlâ A (> 20) |
| Güvenlik (yüksek / orta / düşük) | bandit 1.9.4 | 0 / 0 / 10 | 0 / 0 / 12 | +2 düşük (yanlış alarm) |
| Otomatik test (backend / frontend) | pytest / Vitest | 1.998 / 235 | 2.456 / 346 | +458 / +111 |

Arayüz (`frontend/src`, test hariç): 8.554 satır (v1.1: 5.706); testler 4.766 satır (v1.1: 3.320).

### v2.0'da sınırda (CC = 10) olan fonksiyonlar

| Fonksiyon | Not |
|---|---|
| `config.py:load_platform_profiles` | Platform profil dosyasının alan alan doğrulaması. |
| `adapters/real/composer.py:_graph` | FFmpeg filtre grafiği: sahne, geçiş, altyazı ve açılış klibi dalları. |
| `adapters/real/gemini.py:generate_script` | Gemini yanıtının doğrulanması ve hata türlerinin eşlenmesi. |
| `adapters/real/google_clip.py:_video_item` | Klip işinin dönen biçimlerinden videonun çıkarılması. |
| `rules/script.py:edited_script` | FR-06c düzenleme doğrulaması. |
| `services/render.py:run_render` | Render hattının adımları (görsel, ses, klip, kurgu, maliyet). |
| `services/posts.py:list_posts` | FR-13a'nın beş isteğe bağlı filtresi. |

`.radon-allow` boş (yalnızca açıklama satırı); hiçbir aşım muaf tutulmadı. Geliştirme sırasında yakalanan son aşım: `config.py:Settings._real_mode_needs_keys` (CC 11, T25.2) — platform anahtarı denetimleri `_check_platform_keys` yardımcısına ayrılarak düzeltildi.

### En düşük MI

`adapters/real/gemini.py` MI 22,8: istem şablonları ve yanıt şeması uzun düz metin içerir; mantık küçük fonksiyonlara bölünmüştür (en yüksek CC 10). A sınıfı eşiğinin (20) üstünde olduğundan işlem gerekmedi; izleniyor.

### bandit düşük bulguları (12, hepsi incelendi)

| Kural | Sayı | Yer | Değerlendirme |
|---|---|---|---|
| B105 hardcoded_password_string | 7 | `adapters/real/oauth.py:99, 238`, `adapters/sandbox/publisher.py:30`, `cli.py:21, 24`, `seed.py:44`, `services/users.py:20` | Yanlış alarm: OAuth uç nokta adresleri / `grant_type` değerleri, alan adları ve sandbox'ın gizli olmayan sahte öneki. Gerçek anahtarlar yalnızca `.env`'de (gizli bilgi taraması `check.sh`'ta koşar). |
| B101 assert_used | 4 | `errors.py:134, 139, 145`, `routers/testing.py:43` | Tip daraltma; doğrulama/yetki kontrolü değil. |
| B311 random | 1 | `adapters/mock/text.py:378` | Mock üreticinin tohumlu rastgeleliği; güvenlik amaçlı değil. |

---

## v1.0 / v1.1 raporu (11–12.12.2026, tarihsel kayıt)

### NFR-09 ölçütleri

| Ölçüt | Hedef | Backend (Python) | Frontend (TypeScript/React) | Sonuç |
|---|---|---|---|---|
| (a) Statement coverage | ≥ %80 | **%100,0** (4.382 / 4.382) | **%96,8** (1.298 / 1.341) | Geçti |
| (a) Branch coverage | ≥ %70 | **%100,0** (682 / 682) | **%92,9** (1.050 / 1.130) | Geçti |
| (b) Fonksiyon başına CC | ≤ 10 | En yüksek 10; > 10 olan **0** (611 blok, ortalama 2,24) | oxlint varsayılan kuralları | Geçti |
| (c) Kritik/blocker bulgu | 0 | ruff 0, mypy (strict) 0, bandit orta/yüksek 0 | oxlint 0, tsc 0 | Geçti |

Testler: backend 1.993 (pytest), frontend 235 (Vitest) — hepsi geçti.

### Araçlar

| Araç | Sürüm | Kapsam |
|---|---|---|
| coverage.py (pytest-cov) | 7.18.0 | `03_Application/backend/app` — satır + dal |
| @vitest/coverage-v8 | 5.1.2 | `03_Application/frontend/src` — satır + dal |
| radon | 6.0.1 | `radon cc app` — fonksiyon/metot başına cyclomatic complexity |
| ruff | 0.17.6 | lint + biçim (`app`, `tests`) |
| mypy | 2.4.1 | `strict = true` (`app`) |
| bandit | 1.9.4 | güvenlik taraması (`app`) |
| oxlint | 1.97.0 | arayüz lint |
| TypeScript (tsc) | 7.0.2 | arayüz tip denetimi (`tsc -b`) |

### (a) Kapsam dışlamaları ve gerekçeleri

| Dışlanan | Yer | Gerekçe |
|---|---|---|
| `app/cli.py` | `pyproject.toml` `[tool.coverage.run] omit` | Etkileşimli komut satırı (yönetici oluşturma); girdi istemi ve çıktı biçimlemesi içerir, iş kuralı `services/users.py`'dedir ve orada %100 test edilir (`02_Test_Planning/TESTING.md` §4). |
| `app/deps.py:50` (1 satır) | `# pragma: no cover` | Oturum kaydı varken kullanıcının olmaması veritabanı kısıtıyla imkânsız (oturum kullanıcıyla birlikte CASCADE silinir); savunma amaçlı dal. |
| `migrations/` | kapsam kaynağı yalnızca `app` | NFR-09 gereği migration hariç; doğruluğu `tests/integration/test_migrations.py` (upgrade/downgrade, model ile şema eşitliği) sınar. |
| Test kodu (`tests/`, `src/**/*.test.*`, `src/test/**`) | kapsam ayarları | NFR-09 gereği test kodu hariç. |
| `src/main.tsx` (ve varsa `*.d.ts`) | `vite.config.ts` `coverage.exclude` | Uygulamayı DOM'a bağlayan 14 satırlık giriş noktası (ve tip bildirimleri); çalıştırılabilir iş mantığı yok. |
| Ölçüm ve veri betikleri (`tools/`) | kapsam kaynağı dışında | Uygulama kodu değil; geliştirici araçları (`seed_demo`, `seed_reference`, yük/performans betikleri). `seed_reference`'ın mantığı `app/reference_data.py`'dedir ve %100 test edilir. |

Arayüzde kapsamı en düşük dosyalar (hepsi eşiğin üstünde): `PostsPage.tsx` %79,1 satır / %94,3 dal, `SeriesFormPage.tsx` %88,2 / %83,8, `SchedulePostPanel.tsx` %89,8 / %92,6, `ApprovalDetailPage.tsx` %92,9 / %79,4. Kapsanmayan satırlar çoğunlukla yükleme/hata ara durumları ve sayfalama düğmeleridir; davranışları tarayıcı kabul testlerinde (MT-08, MT-12, MT-13) denenmiştir.

### (b) Karmaşıklık

`radon cc app -s`: 611 blok; ortalama A (2,24). CC > 10 olan fonksiyon yoktur; `tools/check.sh` her koşuda bunu denetler ve gerekçesiz bir aşımı hata sayar (`03_Application/backend/.radon-allow` boştur). Sınırda (CC = 10) olan dört fonksiyon:

| Fonksiyon | CC | Not |
|---|---|---|
| `services/posts.py:list_posts` | 10 | FR-13a'nın beş isteğe bağlı filtresi (durum, platform, seri, tarih aralığı) — her filtre bir dal. |
| `rules/script.py:edited_script` | 10 | FR-06c düzenleme doğrulaması: başlık ve sahne alanlarının ayrı ayrı denetimi. |
| `config.py:load_platform_profiles` | 10 | Platform profil dosyasının alan alan doğrulaması (başlangıçta bir kez). |
| `adapters/mock/text.py:generate_script` | 10 | Mock senaryo üreticisi: hata enjeksiyonu türlerinin dalları. |

### (c) Statik analiz bulguları

- **ruff:** 0 bulgu (`app` ve `tests`; biçim denetimi de temiz).
- **mypy (strict):** 0 hata, 101 kaynak dosya.
- **bandit:** yüksek 0, orta 0, **düşük 10** — hepsi incelendi, gerçek açık değil:

| Kural | Sayı | Yer | Değerlendirme |
|---|---|---|---|
| B105 hardcoded_password_string | 5 | `cli.py:21, 24`, `seed.py:44`, `services/users.py:20`, `adapters/sandbox/publisher.py:30` | Yanlış alarm: "password" bir alan adı/etiket (hata sözlüğü anahtarı) veya sandbox'ın gizli olmayan sahte belirteç öneki (`sbx-tok.`). Kodda parola veya anahtar yok (NFR-03; gizli bilgi taraması da `check.sh`'ta koşar). |
| B101 assert_used | 4 | `errors.py:130, 135, 141`, `routers/testing.py:43` | Tip daraltma: FastAPI hata işleyicileri yalnızca kayıtlı oldukları istisna türüyle çağrılır; test modu yönlendiricisi yalnızca `FakeClock` ile eklenir. Doğrulama veya yetki kontrolü değildir. |
| B311 blacklist (random) | 1 | `adapters/mock/text.py:206` | Mock metin üreticisinin deterministik tohumlu rastgeleliği; güvenlik amaçlı kullanılmaz. |

- **oxlint / tsc:** 0 bulgu.

Ayrıca sürekli doğrulama: her görev `tools/check.sh` yeşil olmadan kapatılmaz (lint, tip, güvenlik, test, kapsam, karmaşıklık, arayüz derlemesi, gizli bilgi taraması).

### Ek ölçütler ve önce–sonra karşılaştırması (v1.0 → v1.1)

Aynı araçlar ve aynı ayarlarla (`pyproject.toml`) iki sürümde ölçüldü (12.12.2026). Backend `app/` kapsamında:

| Ölçüt | Araç | v1.0 (`11aca35`) | v1.1 (`3295ee6`) | Değişim |
|---|---|---|---|---|
| LOC / SLOC / LLOC | radon raw 6.0.1 | 8.932 / 6.483 / 5.525 | 8.940 / 6.491 / 5.534 | +8 / +8 / +9 (D-006 düzeltmesi) |
| Yorum + docstring satırı | radon raw | 227 + 458 | 230 + 458 | +3 |
| Ortalama cyclomatic complexity | radon cc | 2,239 (A) | 2,242 (A) | ≈ |
| En yüksek CC / CC > 10 | radon cc | 10 / 0 | 10 / 0 | — |
| Maintainability Index (ortalama / en düşük, 101 dosya) | radon mi | 73,7 / 41,0 | 73,7 / 41,0 | — |
| Kod tekrarı (≥ 6 benzer satır blok) | pylint 4.2.0 `duplicate-code` | 1 | 1 | — |
| Lint bulgusu | ruff 0.17.6 | 0 | 0 | — |
| Tip hatası | mypy 2.4.1 (strict) | 0 | 0 | — |
| Güvenlik bulgusu (yüksek / orta / düşük) | bandit 1.9.4 | 0 / 0 / 10 | 0 / 0 / 10 | — |
| Statement / branch coverage | coverage.py 7.18 | %100 (4.375) / %100 (682) | %100 (4.382) / %100 (682) | +7 deyim kapsandı |
| Otomatik test sayısı (backend) | pytest | 1.991 | 1.998 | +7 (D-005, D-006 regresyon + araç testleri) |

Arayüz (`frontend/src`, test hariç): 5.706 satır TypeScript/TSX; oxlint ve tsc 0 bulgu; testler 3.320 satır.

#### Bulguların önceliklendirilmesi ve kararlar

| Öncelik | Bulgu | Araç | Karar |
|---|---|---|---|
| Düşük | `routers/admin.py` `AccountOut` ile `services/admin_users.py` `AccountRow` aynı 9 alanı tekrarlıyor (R0801) | pylint | Kabul edildi: biri API yanıt şeması (pydantic), diğeri servis katmanı veri nesnesi; katman ayrımı (`ARCHITECTURE.md`) bilerek korunuyor. |
| Düşük | bandit B105 ×5, B101 ×4, B311 ×1 | bandit | Yanlış alarm (yukarıda §(c) gerekçeli); kod satırlarında `noqa` açıklamalı. |
| Bilgi | En düşük MI 41,0 (büyük ama düz yapılı modüller) | radon mi | MI > 20 (A sınıfı) eşiğinin üstünde; işlem gerekmedi. |

#### Geliştirme sürecinde statik analizle yakalanıp düzeltilen sorunlar

Statik analiz her commit'te `tools/check.sh` ve CI ile zorunlu çalıştığından bulgular çoğunlukla commit'ten önce düzeltildi. Kayda geçen örnek:

| Commit | Araç | Bulgu | Düzeltme |
|---|---|---|---|
| `1068ee4` (10.12.2026) | ruff (E501, format) | `tests/unit/test_security.py:109` satır uzunluğu 107 > 100; CI kırmızı (https://github.com/enesalpaslan/aivo/actions/runs/48591742850) | `fa657c8`: satır bölündü; ruff 0 bulgu, CI yeşil |

Ayrıntı: `05_Dynamic_Testing/CI_Report.md`.
