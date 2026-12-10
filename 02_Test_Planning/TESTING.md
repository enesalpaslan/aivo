# AIVO — Test ve Doğrulama Kuralları

Bu bir doğrulama ve geçerleme dersi projesidir: **testler ürünün kendisi kadar önemlidir.** Her test, hangi gereksinimi doğruladığını söyler ve SRS'teki sınırları birebir kullanır.

## 1. Test seviyeleri

| Seviye | Klasör | Ne test edilir | Hız |
|---|---|---|---|
| Birim | `03_Application/backend/tests/unit/` | `rules/` saf fonksiyonları, durum makineleri, servisler (bellek içi SQLite) | ms |
| API | `03_Application/backend/tests/api/` | Uç noktalar HTTP üzerinden (FastAPI TestClient): kod, gövde, hata biçimi, yetki | ms |
| Entegrasyon | `03_Application/backend/tests/integration/` | Worker, zamanlayıcı + FakeClock, gerçek FFmpeg, yeniden başlatma | sn |
| Güvenlik | `03_Application/backend/tests/security/` | NFR-03/04/05: erişim matrisi, sızıntı taramaları, enjeksiyon | sn |
| Frontend | `03_Application/frontend/src/**/*.test.tsx` | Form doğrulama, hata gösterimi, kritik bileşenler (Vitest + Testing Library) | ms |
| Performans | `tools/perf/` | NFR-01, NFR-02, NFR-08 — **check.sh'ta çalışmaz**, Faz 16'da elle koşulur | dk |
| Tarayıcı kabul (🧪) | `06_Validation/MANUAL_TESTS.md` | Uçtan uca kullanıcı senaryoları; **Claude, Claude in Chrome ile kendisi yürütür** (CLAUDE.md §5), kanıt `06_Validation/evidence/` | dk |
| Erişim matrisi (NFR-04) | `backend/tests/api/test_access_matrix.py` | OpenAPI'deki **her** uç nokta `PUBLIC` veya `ROLES` tablosunda olmalı; her korumalı uç nokta için belirteçsiz → 401, yanlış rol → 403 otomatik denenir. Başka hesabın kaynağı → 404 testi her kaynak uç noktasının kendi testinde yazılır. | sn |

## 2. Test tasarım teknikleri (hangi kural için hangisi)

| Teknik | Kullanıldığı yerler |
|---|---|
| **Sınır değer analizi** | Her sayısal/uzunluk sınırı: BR-01, BR-02, BR-03, BR-05, BR-06, BR-07, BR-08, BR-10, BR-11, BR-12, BR-15, BR-17, FR-01, FR-06. Kural: sınırın bir altı, sınır, bir üstü (ör. 9/10/11). |
| **Denklik sınıfları** | Enum alanlar (sektör, ton, ses, platform, dil), e-posta biçimi, hashtag deseni, ses–dil eşleşmesi (BR-18). |
| **Karar tablosu** | SRS 5.3 (R1–R8) ve 5.5 (S1–S5): her sütun en az bir test; ayrıca koşul **sırası** testi (birden fazla koşul bozukken ilk koşulun kodu döner). |
| **Durum geçişi** | Şekil 2 (proje), Şekil 3 (yayın), Şekil 4 (seri), SRS 5.6 (konu): her geçerli geçiş + temsilî geçersiz geçişler. |
| **Hata enjeksiyonu** | Tüm adaptörler: zaman aşımı, 5xx, 429, 4xx, geçersiz çıktı, yasaklı kelime (NFR-05d, BR-09, BR-13). |
| **Zaman yolculuğu** | FakeClock ile: kilit süresi, onay penceresi, slot üretimi, yeniden deneme beklemeleri, ay dönümü. |

Test adları ne doğruladığını söyler: `test_br05_schedule_at_14_minutes_is_rejected`, `test_dt53_r6_conflict_with_pending_approval_post`.

## 3. Gereksinim etiketi (izlenebilirlik)

Her test fonksiyonu doğruladığı madde(ler)le etiketlenir:

```python
@pytest.mark.req("FR-10", "BR-05")
def test_br05_schedule_at_exactly_15_minutes_is_accepted(client, clock, ...):
    ...
```

- `pyproject.toml`'da `req` işareti kayıtlıdır; etiketsiz test `tools/check.sh` tarafından uyarı olarak raporlanır.
- `tools/traceability.py` bu etiketlerden `02_Test_Planning/Traceability.md` üretir (T17.2). Hedef: her FR/NFR/BR en az bir teste bağlı.
- Frontend testlerinde aynı amaçla `describe("FR-15 ...")` adlandırması kullanılır.

## 4. `tools/check.sh` — otomatik kontroller

Görev kapatmadan önce **zorunlu**. Sırasıyla (biri başarısız olsa da hepsi çalışır, sonunda özet basılır):

1. `ruff check` + `ruff format --check` (backend)
2. `mypy app` (backend)
3. `bandit -r app -ll` (orta ve üstü bulgu = hata)
4. `pytest` + coverage: statement ≥ %80, branch ≥ %70 (NFR-09; Faz 6'ya kadar eşik uyarı, sonrasında hata)
5. `radon cc app -n C` — CC > 10 fonksiyon listesi (gerekçe `03_Application/DECISIONS.md`'de yoksa hata)
6. Etiketsiz test taraması (uyarı)
7. Frontend: `oxlint`, `prettier --check`, `tsc -b`, `vitest run`, `vite build`
8. Gizli bilgi taraması: izlenen dosyalarda anahtar/token kalıpları (`sk-`, `ghp_`, `BEGIN PRIVATE KEY`, `.env` dosyası)

FFmpeg gerektiren testler `@pytest.mark.ffmpeg` ile işaretlidir; ffmpeg yoksa atlanır **ve check.sh bunu kırmızı uyarı olarak gösterir** (CI'da ffmpeg kurulu olduğu için orada çalışır).

## 5. "Bitti" tanımı (her görev)

- [ ] İlgili SRS maddeleri okundu; sınırlar ve hata kodları birebir uygulandı.
- [ ] Kurallar için testler yazıldı (yukarıdaki tekniklere göre) ve `@pytest.mark.req` ile etiketlendi.
- [ ] `tools/check.sh` yeşil.
- [ ] UI değiştiyse: Claude uygulamayı çalıştırıp ekranı tarayıcıda açtı, mutlu yolu ve en az bir hata yolunu denedi, konsolda hata yok.
- [ ] `GELISTIRME.md` (§1 durum, §3 görev işareti) güncellendi; hata bulunduysa `07_Defect_Management/Defect_Log.md`.
- [ ] Tek commit (`<tip>: T<id> <özet>`) ve push.

## 6. Test yazım kuralları

- Testler birbirinden bağımsızdır; her test kendi verisini fikstürlerle kurar (fabrika fonksiyonları: `make_user`, `make_brand_profile`, `make_rendered_project`, `make_series` …).
- Zamana bağlı her test `FakeClock` kullanır; `sleep` yasak.
- Dış ağ yok. Mock/sandbox adaptörler ve hata enjektörü kullanılır.
- Bir hata düzeltildiğinde önce hatayı yeniden üreten test yazılır (regresyon testi), sonra düzeltilir.
- Başarısız bir testi geçirmek için testi gevşetmek yasaktır; test SRS'e göre yanlışsa bu `DECISIONS.md`'ye gerekçesiyle yazılır.
