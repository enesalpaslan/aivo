# AIVO — Continuous Integration (CI) Raporu

| Alan | Değer |
|---|---|
| Araç | GitHub Actions |
| Yapılandırma | `.github/workflows/ci.yml` |
| Tetikleyici | `main`'e her push ve her Pull Request |
| Çalışma ortamı | ubuntu-latest; FFmpeg + DejaVu fontu kurulur; uv (Python 3.12), Node 24 |
| Çalıştırılan | `tools/check.sh` — ruff (lint + biçim), mypy, bandit, pytest + coverage (statement ≥ %80, branch ≥ %70), radon (CC ≤ 10), etiketsiz test taraması, oxlint, prettier, tsc, Vitest, vite build, gizli bilgi taraması |
| Çalışma listesi | https://github.com/enesalpaslan/aivo/actions |

Birim, entegrasyon ve güvenlik testlerinin tamamı (backend 1.998, arayüz 235) ve statik analiz her push'ta otomatik çalışır; kapsam çıktısı CI günlüğünde basılır ve eşiğin altında kalırsa çalışma başarısız olur. Continuous Deployment kullanılmaz.

## Çalışma istatistiği (12.12.2026)

GitHub Actions API'sine göre son 100 çalışmanın sonuçları: 30 başarılı, 1 başarısız, 68 iptal (aynı dala art arda push yapıldığında önceki çalışma `concurrency: cancel-in-progress` ile iptal edilir), 1 sürüyordu. Tüm zamanlarda 6 başarısız çalışma vardır: 2'si kod kaynaklı (aynı satır, art arda iki commit), 4'ü altyapı kaynaklı (aşağıda).

## Başarılı çalışma örneği

| Alan | Değer |
|---|---|
| Commit | `adff4d3` — "docs: birim, entegrasyon ve sistem test raporları; yönerge eksik analizi" |
| Bağlantı | https://github.com/enesalpaslan/aivo/actions/runs/49013453284 |
| Sonuç | Tüm adımlar başarılı: statik analiz temiz, 1.998 + 235 test geçti, kapsam %100 / %100 |

## Başarısız çalışma örnekleri (doğal, kontrollü değil)

### 1. Kod kaynaklı: satır uzunluğu (ruff)

| Alan | Değer |
|---|---|
| Commit | `1068ee4` — "test: T1.6 bozuk base64 dolgusu için şifre çözme testi" (10.12.2026) |
| Bağlantı | https://github.com/enesalpaslan/aivo/actions/runs/48591742850 |
| Başarısız adım | "Kontroller" (`tools/check.sh`) — çıkış kodu 1 |
| Neden | `tests/unit/test_security.py:109` satırı 107 karakter (sınır 100): ruff E501 ve `ruff format --check`. Yerelde aynı dosya sürümü ve aynı ayarlarla yeniden üretildi: `E501 Line too long (107 > 100)`. Geliştirici yerel kontrolü çalıştırmadan commit atmıştı. |
| Sonraki çalışma | `cea2c05` de kırmızı (aynı dosya değişmemişti) |
| Düzeltme | `fa657c8` — satır bölündü ("test_security.py satır uzunluğu düzeltildi"); CI yeşil |
| Ders | Commit'ten önce `tools/check.sh` zorunlu tutuldu; CI, yerelde atlanan kontrolü yakaladı. |

### 2. Altyapı kaynaklı: FFmpeg kurulumu

| Alan | Değer |
|---|---|
| Çalışmalar | `5368811` (https://github.com/enesalpaslan/aivo/actions/runs/48767759970), `882f7ce`, `c7a1a20`, `a98839d` |
| Başarısız adım | "FFmpeg kur" (`apt-get install ffmpeg`) — kod adımlarına gelinmeden |
| Neden | Ubuntu paket deposundan indirme hatası (geçici ağ/ayna sorunu); kodla ilgisi yok. Aynı yapılandırmayla sonraki çalışmalar başarılı. |
| Karar | Kalan risk olarak not edildi; yeniden deneme veya önbellek eklenmesi ileriki iyileştirme. |
