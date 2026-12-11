# Statik Analiz ve Bakım Yapılabilirlik Raporu (NFR-09)

- **Tarih:** 11.12.2026 · **Görev:** T16.9 · **Kod:** `main`, T16.8 sonrası (`a283c3d` + bu rapor)
- **Sonuç:** **Geçti.** (a) kapsam eşikleri aşıldı, (b) CC > 10 fonksiyon yok, (c) kritik/blocker açık bulgu yok.
- **Yeniden üretme:** `tools/check.sh` (tüm kontroller, her görevde koşar). Arayüz kapsamı ayrıca: `cd 03_Application/frontend && npm run test:coverage`.

## NFR-09 ölçütleri

| Ölçüt | Hedef | Backend (Python) | Frontend (TypeScript/React) | Sonuç |
|---|---|---|---|---|
| (a) Statement coverage | ≥ %80 | **%100,0** (4.382 / 4.382) | **%96,8** (1.298 / 1.341) | Geçti |
| (a) Branch coverage | ≥ %70 | **%100,0** (682 / 682) | **%92,9** (1.050 / 1.130) | Geçti |
| (b) Fonksiyon başına CC | ≤ 10 | En yüksek 10; > 10 olan **0** (611 blok, ortalama 2,24) | oxlint varsayılan kuralları | Geçti |
| (c) Kritik/blocker bulgu | 0 | ruff 0, mypy (strict) 0, bandit orta/yüksek 0 | oxlint 0, tsc 0 | Geçti |

Testler: backend 1.993 (pytest), frontend 235 (Vitest) — hepsi geçti.

## Araçlar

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

## (a) Kapsam dışlamaları ve gerekçeleri

| Dışlanan | Yer | Gerekçe |
|---|---|---|
| `app/cli.py` | `pyproject.toml` `[tool.coverage.run] omit` | Etkileşimli komut satırı (yönetici oluşturma); girdi istemi ve çıktı biçimlemesi içerir, iş kuralı `services/users.py`'dedir ve orada %100 test edilir (`02_Test_Planning/TESTING.md` §4). |
| `app/deps.py:50` (1 satır) | `# pragma: no cover` | Oturum kaydı varken kullanıcının olmaması veritabanı kısıtıyla imkânsız (oturum kullanıcıyla birlikte CASCADE silinir); savunma amaçlı dal. |
| `migrations/` | kapsam kaynağı yalnızca `app` | NFR-09 gereği migration hariç; doğruluğu `tests/integration/test_migrations.py` (upgrade/downgrade, model ile şema eşitliği) sınar. |
| Test kodu (`tests/`, `src/**/*.test.*`, `src/test/**`) | kapsam ayarları | NFR-09 gereği test kodu hariç. |
| `src/main.tsx` (ve varsa `*.d.ts`) | `vite.config.ts` `coverage.exclude` | Uygulamayı DOM'a bağlayan 14 satırlık giriş noktası (ve tip bildirimleri); çalıştırılabilir iş mantığı yok. |
| Ölçüm ve veri betikleri (`tools/`) | kapsam kaynağı dışında | Uygulama kodu değil; geliştirici araçları (`seed_demo`, `seed_reference`, yük/performans betikleri). `seed_reference`'ın mantığı `app/reference_data.py`'dedir ve %100 test edilir. |

Arayüzde kapsamı en düşük dosyalar (hepsi eşiğin üstünde): `PostsPage.tsx` %79,1 satır / %94,3 dal, `SeriesFormPage.tsx` %88,2 / %83,8, `SchedulePostPanel.tsx` %89,8 / %92,6, `ApprovalDetailPage.tsx` %92,9 / %79,4. Kapsanmayan satırlar çoğunlukla yükleme/hata ara durumları ve sayfalama düğmeleridir; davranışları tarayıcı kabul testlerinde (MT-08, MT-12, MT-13) denenmiştir.

## (b) Karmaşıklık

`radon cc app -s`: 611 blok; ortalama A (2,24). CC > 10 olan fonksiyon yoktur; `tools/check.sh` her koşuda bunu denetler ve gerekçesiz bir aşımı hata sayar (`03_Application/backend/.radon-allow` boştur). Sınırda (CC = 10) olan dört fonksiyon:

| Fonksiyon | CC | Not |
|---|---|---|
| `services/posts.py:list_posts` | 10 | FR-13a'nın beş isteğe bağlı filtresi (durum, platform, seri, tarih aralığı) — her filtre bir dal. |
| `rules/script.py:edited_script` | 10 | FR-06c düzenleme doğrulaması: başlık ve sahne alanlarının ayrı ayrı denetimi. |
| `config.py:load_platform_profiles` | 10 | Platform profil dosyasının alan alan doğrulaması (başlangıçta bir kez). |
| `adapters/mock/text.py:generate_script` | 10 | Mock senaryo üreticisi: hata enjeksiyonu türlerinin dalları. |

## (c) Statik analiz bulguları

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
