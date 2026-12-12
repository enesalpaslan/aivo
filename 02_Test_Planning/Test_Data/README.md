# Test_Data — test verisi

Tüm test verisi **kurgusaldır**; gerçek kişisel veri, parola, belirteç veya sosyal medya hesabı yoktur (yönerge §8.1).

| Veri | Nerede / nasıl üretilir | Kullanıldığı testler |
|---|---|---|
| Otomatik test verisi | Her test kendi verisini kurar: fikstürler `03_Application/backend/tests/conftest.py`, fabrikalar `tests/factories.py`; arayüzde `03_Application/frontend/src/test/fetchMock.ts` (`RENDERED_PROJECT`, `BUSINESS_USER`, `MODA_PROFILE`…) | Unit, Integration |
| Sınır değer / denklik sınıfı tabloları | Testlerin `@pytest.mark.parametrize` tabloları (ör. BR-11 parola 7/8/64/65 karakter, BR-05 14/15 dk, BR-06 59/60 dk) | Unit (`Unit_Test_Report.md` §3) |
| Demo hesaplar | `tools/seed_demo.py` → yönetici `admin@aivo.test`, işletme `elif@kahveci.test`; parolalar `.env.example`'daki `DEMO_*` (yalnızca yerel) | Sistem testleri (MT), UAT |
| Kabul kriterleri işletmesi | "Moda Kahve" profili (`01_Requirements/src/User_Stories.md` §1) | UAT (`06_Validation/UAT_Guide.md` §3) |
| Kullanılabilirlik verisi | "Köşe Kahvecisi" görev kartları (`06_Validation/Usability_Test.md` §6) | UX-01 |
| Referans veri (SRS 2.6) | `tools/seed_reference.py` → 50 işletme (`isletme01…50@referans.test`), 1.000 proje, 100 seri, 2.000 planlı yayın; deterministik, BR-05/06/14'e uygun (`tests/unit/test_reference_data.py`) | PT-01, PT-02, PT-03 |
| SQL enjeksiyonu yükleri | 12 yük, `backend/tests/security/test_input_robustness.py` (`SQLI`) | ST-03 |
| Mock adaptör çıktıları | Deterministik: TTS kelime başına 0,4 sn, senaryo/konu/görsel tohumlu üretim (`app/adapters/mock/`) | Tümü |

Yeniden üretmek:

```bash
cd 03_Application/backend
uv run alembic upgrade head
uv run python ../../tools/seed_demo.py        # demo hesaplar
uv run python ../../tools/seed_reference.py   # referans veri (performans)
```
