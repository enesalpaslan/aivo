# AIVO Test Rehberi — Ders konuları ve projede uygulanışı

| Alan | Değer |
|---|---|
| Sürüm | v2.0.0 · 23.12.2026 |
| Kime | Yazılım Doğrulama ve Geçerleme dersine çalışan ve AIVO'yu anlatacak ekip üyeleri |
| Kaynak dersler | Hafta 1 (V&V), Hafta 2 (Hata yönetimi), Hafta 3 (Test seviyeleri ve türleri), Hafta 4 (Kod kalitesi ve statik analiz), Hafta 6 (Kara kutu), Hafta 7 (GUI testi), Hafta 8 (Beyaz kutu) |
| Sayılar | 2.456 backend + 346 arayüz testi = **2.802 otomatik test**, hepsi geçiyor · 21 tarayıcı kabul testi (MT) geçti, 4'ü ertelendi (MT-17, 20, 21, 22) · 14 hata kaydı, hepsi düzeltildi |

## Bu belge nasıl okunur?

Her hafta üç parçadan oluşur:

- 📘 **Derste ne anlatıldı:** Ders notlarının kendi cümlelerimizle özeti. Sınava çalışırken bu kısım yeter.
- 🛠 **AIVO'da nerede uyguladık:** Aynı kavramın projedeki karşılığı: hangi dosya, hangi test, hangi sayı, hangi hata.
- ✍ **Kendini dene:** Kısa sorular. Cevaplar belgenin sonunda.

Kod örnekleri kısaltılmıştır; tam hâli belirtilen dosyadadır. Yollar repo köküne göredir. Backend testleri `03_Application/backend/tests/` altındadır, kısaca `tests/` diye yazıldı.

**AIVO tek paragrafta:** Kafe, butik, kuaför gibi küçük işletmeler için marka profiline göre yapay zekâyla kısa dikey video üreten ve bu videoyu YouTube Shorts ile Instagram Reels'e zamanlanmış olarak yayınlayan web uygulaması. Backend Python (FastAPI), arayüz React, testler pytest ve Vitest ile yazıldı. Gereksinimler `01_Requirements/src/SRS.md` dosyasındadır: FR fonksiyonel gereksinim, NFR fonksiyonel olmayan gereksinim, BR iş kuralı demektir.

## İçindekiler

1. [Hafta 1 — Doğrulama ve geçerleme (V&V)](#hafta-1--doğrulama-ve-geçerleme-vv)
2. [Hafta 2 — Hata yönetimi](#hafta-2--hata-yönetimi)
3. [Hafta 3 — Test seviyeleri ve test türleri](#hafta-3--test-seviyeleri-ve-test-türleri)
4. [Hafta 4 — Kod kalitesi, metrikler ve statik analiz](#hafta-4--kod-kalitesi-metrikler-ve-statik-analiz)
5. [Hafta 6 — Kara kutu testi](#hafta-6--kara-kutu-testi)
6. [Hafta 7 — GUI (arayüz) testi](#hafta-7--gui-arayüz-testi)
7. [Hafta 8 — Beyaz kutu testi ve kapsam](#hafta-8--beyaz-kutu-testi-ve-kapsam)
8. [Ek A — Derste adı geçmeyen ama testi mümkün kılan teknikler](#ek-a--derste-adı-geçmeyen-ama-testi-mümkün-kılan-teknikler)
9. [Ek B — Hafta ↔ kanıt eşleştirme tablosu](#ek-b--hafta--kanıt-eşleştirme-tablosu)
10. [Ek C — Çalışma soruları ve cevapları](#ek-c--çalışma-soruları-ve-cevapları)
11. [Ek D — Projeden çıkan dersler](#ek-d--projeden-çıkan-dersler)
12. [Ek E — Sözlük](#ek-e--sözlük)

---

## Hafta 1 — Doğrulama ve geçerleme (V&V)

### 📘 Derste ne anlatıldı

**İki soru, iki kavram:**

| | Doğrulama (Verification) | Geçerleme (Validation) |
|---|---|---|
| Sorduğu soru | **Ürünü doğru mu inşa ediyoruz?** Yazılım, şartnameye ve tasarıma uyuyor mu? | **Doğru ürünü mü inşa ediyoruz?** Yazılım, kullanıcının gerçek ihtiyacını karşılıyor mu? |
| Kime göre | Belgeye göre (gereksinim, tasarım) | Kullanıcıya göre |
| Tipik yöntem | **Statik:** kod çalıştırılmaz. İnceleme (inspection), gözden geçirme (review), adım adım anlatım (walkthrough), masa başı kontrol (desk-check) | **Dinamik:** kod çalıştırılır. Kara kutu, beyaz kutu, birim, entegrasyon, kabul testleri |
| Ne zaman | Her aşamanın sonunda, kod yazılmadan önce bile | Çalışan bir yazılım ortaya çıktıkça |

Akılda kalsın diye: doğrulama "tarife uydum mu?", geçerleme "yemek lezzetli oldu mu?" sorusudur. Tarife harfiyen uyup kimsenin beğenmediği bir yemek yapmak mümkündür. Bu yüzden ikisi birlikte yapılır.

**Statik yöntemler:**
- **İnceleme (inspection):** Resmî süreç. Roller (yazar, moderatör, okuyucu, kayıtçı) ve kontrol listesi vardır, bulgular kaydedilir.
- **Gözden geçirme (review):** Daha serbest. Bir meslektaş belgeyi veya kodu okuyup yorum yapar.
- **Walkthrough:** Yazar, ekibe ürününü adım adım anlatır; dinleyenler sorular sorarak hata arar.
- **Desk-check:** Geliştirici kendi kodunu kâğıt üzerinde, elle değer vererek izler.

**V-modeli (ek bilgi, ders notunda yok):** Sol kolda yukarıdan aşağı geliştirme aşamaları, sağ kolda aşağıdan yukarı her aşamanın karşılığı olan test seviyesi yer alır:

```
Gereksinimler ─────────────────────────── Kabul testi
   Sistem tasarımı ─────────────────── Sistem testi
      Mimari tasarım ─────────── Entegrasyon testi
         Modül tasarımı ─── Birim testi
                    Kodlama
```

Ana fikir: her aşamanın testi **o aşamada planlanır**. Örneğin kabul testleri, gereksinimler yazılırken tasarlanır.

### 🛠 AIVO'da nerede uyguladık

**Doğrulama (statik) örnekleri:**

| Ders kavramı | AIVO'daki karşılığı | Kanıt |
|---|---|---|
| Gereksinim gözden geçirme | SRS üç taslaktan geçerek onaylandı (v0.1 → v1.0 → v1.1); her turda bulgular kaydedildi | `01_Requirements/Requirements_Review.pdf`, `01_Requirements/Review_Evidence/` |
| Kod gözden geçirme | Ekip arkadaşının değişikliği GitHub Pull Request üzerinden kontrol listesiyle incelendi (doğruluk, okunabilirlik, tekrar, güvenlik…) | `04_Static_Verification/Code_Review_Report.md` (PR #1, 7 madde) |
| Otomatik statik analiz | Her görevde ruff, mypy, bandit, radon, oxlint, tsc | `04_Static_Verification/Static_Analysis_Report.md` (Hafta 4'e bakın) |
| Desk-check'in otomatik hâli | mypy tip denetimi: kodu çalıştırmadan "metin bekleyen yere sayı gidiyor" gibi hataları bulur | `tools/check.sh` adım 2 |

**Geçerleme (dinamik) örnekleri:**

| Ders kavramı | AIVO'daki karşılığı | Kanıt |
|---|---|---|
| Birim / entegrasyon testi | 2.456 pytest + 346 Vitest testi | `05_Dynamic_Testing/Test_Report_v2.0.md` |
| Kabul testi | 21 tarayıcı kabul testi (MT): uygulama gerçek tarayıcıda bir esnaf gibi kullanıldı | `06_Validation/MANUAL_TESTS.md` |
| Gerçek kullanımda geçerleme | MT-25'te iki video **gerçekten** YouTube ve Instagram'da herkese açık yayınlandı | `06_Validation/evidence/` |

**V-modeli AIVO'da:**

| Sol kol (geliştirme) | AIVO belgesi | Sağ kol (test) | AIVO testi |
|---|---|---|---|
| Gereksinimler | `SRS.md`, `User_Stories.md` | Kabul testi | Geçen 21 MT (`MANUAL_TESTS.md`), UAT kılavuzu (`06_Validation/UAT_Guide.md`) |
| Sistem tasarımı | `Use_Case_Specs.md` | Sistem testi | MT'lerin uçtan uca akışları, `05_Dynamic_Testing/System_Test_Report.md` |
| Mimari tasarım | `03_Application/ARCHITECTURE.md` (katmanlar, adaptörler) | Entegrasyon testi | `tests/api/`, `tests/integration/` |
| Modül tasarımı | Servis ve kural modülleri | Birim testi | `tests/unit/` |

V-modelinin "testi önceden planla" fikrini şöyle uyguladık: MT adımları ve beklenen sonuçları, özellik yazılmadan önce `MANUAL_TESTS.md`'ye yazıldı. Her görevde de kod yazılmadan önce o kuralın testleri yazıldı (test-first).

**Doğrulama ile geçerleme arasındaki farkı gösteren gerçek bir örnek:** v1.1'de backend kapsamı %100'dü ve bütün testler geçiyordu. Yani "şartnameye uygunuz" diyorduk (doğrulama). Ama tarayıcıda gerçek kullanıcı gibi denenince 4 hata çıktı. Örneğin D-002: açıklama kaydedilince "kaydedildi" mesajı görünmüyordu. Kural doğru çalışıyordu, ama kullanıcı işinin bittiğini anlayamıyordu. Bunu ancak geçerleme yakalayabilirdi.

### ✍ Kendini dene

1. AIVO'da SRS'in gözden geçirilmesi doğrulama mıdır, geçerleme mi? Neden?
2. MT-25'in (gerçek yayın) V-modelindeki yeri neresidir?

---

## Hafta 2 — Hata yönetimi

### 📘 Derste ne anlatıldı

**Üç kelime, üç ayrı şey** (IEEE 610.12 ve IEEE 1044):

| Terim | Anlamı | Nerede oluşur |
|---|---|---|
| **Error (hata, yanılgı)** | İnsanın yaptığı yanlış: yanlış anlama, yanlış düşünme | Kafada |
| **Defect / fault / bug (kusur)** | Bu yanlışın ürüne (koda, belgeye) yansımış hâli | Kodda veya belgede |
| **Failure (arıza)** | Kusurlu kod çalışınca sistemin beklenenden farklı davranması | Çalışma anında, kullanıcının gözü önünde |

Zincir şöyledir: error → defect → failure. Her kusur arızaya dönüşmez; kusurlu satır hiç çalışmazsa arıza görülmez.

**Yaşam döngüsüne göre hatalar:** gereksinim hatası (eksik veya çelişkili kural), tasarım hatası, kodlama hatası, test hatası (yanlış yazılmış test), dağıtım ve kurulum hatası.

**Hata türleri:**
- **Sözdizimi (syntax):** Kod derlenmez veya çalışmaz.
- **Mantık (logic):** Kod çalışır ama yanlış sonuç verir; `<` yerine `<=` yazmak gibi.
- **Zamanlama / yarış durumu (timing / race condition):** Sonuç, olayların sırasına veya saatine bağlıdır.
- **Gereksinim hatası:** Kod şartnameye uyar, ama şartname yanlıştır.

**Maliyet (Boehm):** Hatayı ne kadar geç bulursak düzeltmesi o kadar pahalıdır. Gereksinim aşamasında 1 birimse, kodlamada yaklaşık 10, testte 100, canlıda 1000 birime çıkar.

**Ders örnekleri:**
- **Ariane 5:** 64 bitlik sayının 16 bite sığmaması sonucu roket düştü.
- **Therac-25:** Yarış durumu yüzünden hastalara aşırı dozda radyasyon verildi.
- **Mars Climate Orbiter:** Bir ekip metrik, diğeri İngiliz ölçü birimi kullandı; uydu kayboldu.
- **CrowdStrike (2024):** Hatalı bir güncelleme dünya çapında milyonlarca bilgisayarı çökertti.

**Hata yönetim süreci (IEEE 1044-2009):**

```
Tespit → Kayıt → Sınıflandırma (önem / öncelik) → Atama → Düzeltme ve doğrulama → Kapanış
                                                                      └──(tekrar ederse)── Yeniden açma
```

- **Önem (severity):** Hatanın sisteme verdiği zararın büyüklüğü (Kritik, Yüksek, Orta, Düşük).
- **Öncelik (priority):** Ne kadar acil düzeltilmesi gerektiği. İkisi farklı olabilir. Örneğin logoda yazım hatası düşük önemlidir ama yüksek önceliklidir.

**Araçlar:** Jira, GitHub Issues, Bugzilla. Jira'daki tipik akış: To Do → In Progress → Review → Testing → Done.

**İyi uygulamalar:**
- **Metrikler:** hata yoğunluğu (hata sayısı / KLOC), ortalama düzeltme süresi (MTTR), yeniden açılma oranı.
- **Kök neden analizi:** "Neden oldu?" sorusunu belirtiye değil, asıl sebebe ulaşana kadar sormak.
- **Önleme:** Aynı türden hatanın bir daha olmaması için süreci değiştirmek.

### 🛠 AIVO'da nerede uyguladık

**Error → defect → failure, gerçek bir AIVO hatasında (D-014):**

| Aşama | D-014'teki karşılığı |
|---|---|
| **Error** | Geliştirici, "YouTube açıklamasına `#Shorts` eklenmeli ve metin 100 karakteri geçmemeli" kuralını, sığmazsa kullanıcının metnini kesmek gerektiği şeklinde yorumladı. |
| **Defect** | `app/adapters/real/youtube.py` içindeki `shorts_caption` fonksiyonu, metni son kelime sınırında kesiyordu. |
| **Failure** | MT-25'te gerçek yayında kullanıcının son etiketi `#Salep` YouTube'daki açıklamada yoktu. |

**Süreç adımları ve `07_Defect_Management/Defect_Log.md` sütunları:**

| IEEE 1044 adımı | Defect_Log'daki karşılığı |
|---|---|
| Tespit | "Bulan" ve "Kaynak" sütunları (MT-25, öz denetim, ölçüm günlüğü, test…) |
| Kayıt | Kimlik (D-001…D-014), tarih, açıklama, **yeniden üretme adımları** |
| Sınıflandırma | "Önem" sütunu (Kritik/Yüksek/Orta/Düşük) ve "İlgili gereksinim" (ör. FR-22, BR-07) |
| Atama | İki kişilik ekip: bulan kişi veya görev sahibi düzeltir; görev listesine `T<faz>.F<n> — Düzelt D-xxx` maddesi eklenir (`GELISTIRME.md`) |
| Düzeltme ve doğrulama | "Düzelten commit" sütunu, düzeltmeyle birlikte yazılan regresyon testi, MT'nin baştan tekrarı |
| Kapanış | Durum: **Açık → Düzeltildi → Doğrulandı** (Jira'daki To Do → In Progress → Done akışının sadeleştirilmiş hâli) |

Öncelik için ayrı bir sütun açmadık. Kural basitti: kabul testinde (MT) bulunan hata, o MT geçmeden sonraki göreve geçilmesini engeller, yani önceliği her zaman en yüksektir.

Hata kayıtlarını Jira yerine repodaki Markdown tablosunda ve `07_Defect_Management/Bug_Report.xlsx`'te tuttuk. Kod incelemesi ise GitHub Pull Request üzerinden yapıldı.

**Hata türlerine AIVO'dan örnekler:**

| Ders türü | AIVO örneği |
|---|---|
| Mantık hatası | D-014 (metni kesme mantığı), D-004 (hata mesajında eksik bilgi) |
| Zamanlama hatası | **D-009:** 5 test, gerçek saatten başlayan sahte saat kullanıyordu. Onay penceresi yayından 60 dk önce kapandığı için testler günün yalnızca belirli saatlerinde (≈ 17:00'den sonra) kırılıyordu. |
| Gereksinim / veri hatası | **D-005:** Demo verisi, SRS'teki listede olmayan sektör değerleri (`BEAUTY`, `SERVICES`) yazıyordu; seri üretimi çöküyordu. |
| Güvenlik hatası | **D-003 (Yüksek):** Sunucu günlüğü, OAuth geri dönüş adresindeki gizli `code` değerini açık yazıyordu. |
| Kurulum / dağıtım hatası | **D-007:** Windows'ta satır sonu dönüşümü (CRLF) yüzünden betikler çalışmıyordu. **D-010:** `TEST_MODE=true` komutu `.env` tarafından eziliyordu. |
| Ağ / dış servis hatası | **D-013 (Yüksek):** Gemini bağlantıyı yanıt vermeden kapatınca yeniden deneme yapılmıyordu. |

**Metrikler (v2.0):**

| Metrik | Değer | Nerede |
|---|---|---|
| Toplam hata | 14 (D-001…D-014) | `Defect_Log.md` |
| Kapanma oranı | 14/14 = %100 | `08_Final_Assessment/Quality_Metrics_Report.md` |
| Hata yoğunluğu | 0,74 hata / KLOC (18,81 KLOC) | aynı rapor |
| Yeniden açılan hata | 0 | aynı rapor |

**Boehm'in maliyet fikri AIVO'da:** Hataların neredeyse hepsini canlıya çıkmadan, MT'lerde ve öz denetimlerde yakaladık. D-014 ise canlıda (MT-25'teki gerçek yayında) bulundu. O yayından etiketin düştüğü açıklama artık geri alınamaz; aynı hata MT'den önce bir birim testinde yakalansaydı birkaç satırlık bir düzeltme yeterdi. "Geç bulunan hata pahalıdır" fikrinin küçük ama gerçek bir örneği budur.

**Kök neden analizi örneği (D-013):** Belirti "trend raporu beklenmeyen hata ile başarısız oldu" idi. İlk akla gelen "Gemini çöktü" olurdu. Asıl neden ise şuydu: HTTP istemcimiz `RemoteDisconnected` hatasını geçici ağ hatası olarak tanımıyordu, bu yüzden yeniden deneme hiç devreye girmiyordu. Düzeltme belirtiye değil (raporu elle tekrar çalıştırmak) nedene yapıldı: hata sınıflandırması düzeltildi ve bunu sınayan test eklendi.

**Önleme örnekleri:**
- D-009'dan sonra kural konuldu: testlerde sahte saatin başlangıcı da sabitlenir.
- D-007'den sonra `.gitattributes` eklendi.
- D-003'ten sonra günlükte gizli bilgi arayan `tests/unit/test_logging.py` kalıcı oldu.

**Düzeltmenin sırası:** Önce hatayı yeniden üreten test yazılır (test kırmızı, hata kanıtlandı), sonra kod düzeltilir (test yeşil). D-014 için bu test `tests/unit/test_youtube_uploader.py::test_shorts_tag_is_added_within_br07_limit` oldu. Kalıcı test, aynı hatanın bir daha dönmesini engeller (regresyon testi).

**Değişiklik talebi:** Onaylı gereksinimler doğrudan değiştirilmedi. Değişiklikler talep belgeleriyle yapıldı: CR-01 (hata düzeltmeleri), CR-02 (gerçek demo modu), CR-03 (v2.0). Belgeler `07_Defect_Management/` altındadır.

### ✍ Kendini dene

3. D-003'te error, defect ve failure nedir?
4. Bir hatanın önemi düşük ama önceliği yüksek olabilir mi? AIVO'dan bir örnek verin.

---

## Hafta 3 — Test seviyeleri ve test türleri

### 📘 Derste ne anlatıldı

**Test seviyeleri (IEEE 829):**

| Seviye | Neyi sınar | Kim yapar | Örnek araç |
|---|---|---|---|
| **Birim (unit)** | Tek fonksiyon veya sınıf, yalıtılmış | Geliştirici | pytest, unittest, JUnit |
| **Entegrasyon** | Parçaların birbiriyle konuşması, arayüz uyuşmazlıkları | Geliştirici / test ekibi | API testleri |
| **Sistem** | Bütün sistem, gereksinimlere göre | Test ekibi | Selenium |
| **Kabul (acceptance)** | Kullanıcı ihtiyacı karşılanıyor mu | Müşteri / kullanıcı | Cucumber (BDD) |

**pytest'in temelleri:** Test dosyaları ve fonksiyonları `test_` ile başlar; beklenen sonuç `assert` ile yazılır; beklenen hata `pytest.raises` ile sınanır.

**Entegrasyon stratejileri:**
- **Big-bang:** Her şeyi aynı anda birleştirmek. Hata çıkınca yerini bulmak zordur.
- **Artımlı (incremental):** Parça parça eklemek.
  - **Yukarıdan aşağı (top-down):** Önce üst modüller yazılır, alttakiler yerine **stub** (sahte alt modül) konur.
  - **Aşağıdan yukarı (bottom-up):** Önce alt modüller yazılır, üstleri **driver** (çağıran sahte kod) ile sınanır.

Tipik entegrasyon hataları: parametre sırası veya tipi uyuşmazlığı, birim uyuşmazlığı, beklenmeyen hata biçimi.

**Kabul testi:**
- **Alfa testi:** Geliştirici ortamında, gerçek kullanıcı veya temsilcisiyle yapılır.
- **Beta testi:** Gerçek kullanıcıların kendi ortamında yapılır.
- **ATDD / BDD:** Kabul kriterleri test yazılmadan önce "Diyelim ki… Ne zaman… O hâlde…" (Given / When / Then) diliyle yazılır.

**Test türleri:**
- **Fonksiyonel:** Sistem *ne* yapıyor? Doğru sonucu veriyor mu?
- **Fonksiyonel olmayan:** *Nasıl* yapıyor? Performans, yük, güvenlik, kullanılabilirlik.

**Test piramidi:** Tabanda çok sayıda hızlı ve ucuz birim testi, ortada daha az entegrasyon testi, tepede az sayıda yavaş ve pahalı uçtan uca (UI) test bulunur.

### 🛠 AIVO'da nerede uyguladık

**Seviyeler:**

| Seviye | AIVO'da | Klasör / dosya | Araç |
|---|---|---|---|
| Birim | İş kuralları, durum makineleri, adaptörler | `tests/unit/` (ör. `test_rules_caption.py`, `test_post_states.py`, `test_youtube_uploader.py`) | pytest |
| Entegrasyon (API) | HTTP isteği atıp yanıt kodu, gövde ve hata biçimini kontrol etmek | `tests/api/` (ör. `test_social_callback_api.py`, `test_access_matrix.py`) | pytest + FastAPI TestClient |
| Entegrasyon (bileşen) | Veritabanı göçleri, süreç yeniden başlatıldığında işlerin kaldığı yerden devamı | `tests/integration/test_migrations.py`, `tests/integration/test_restart.py` | pytest |
| Arayüz bileşen | React ekranlarının davranışı | `03_Application/frontend/src/**/*.test.tsx` (19 dosya) | Vitest + Testing Library |
| Sistem | Uygulamanın tamamı, gerçek tarayıcıda | MT'ler, `05_Dynamic_Testing/System_Test_Report.md` | Claude'un tarayıcısı |
| Kabul | Kullanıcı senaryoları | `06_Validation/MANUAL_TESTS.md`, `UAT_Guide.md`, `UAT_Report.md` | — |

Piramit AIVO'da da tabandan tepeye doğru daralır: binlerce birim/API testi, 346 arayüz bileşen testi ve 21 tarayıcı kabul testi.

**pytest örneği:**

```python
# tests/unit/test_rules_caption.py
@pytest.mark.req("BR-07")
@pytest.mark.parametrize("tag", ["#a", "#" + "a" * 49, "#kahve_2026", "#İstanbul", ...])
def test_valid_hashtags(tag: str) -> None:
    assert is_valid_hashtag(tag)
```

Okunuşu: "BR-07 kuralı için bu listedeki her etiket geçerli sayılmalı." `parametrize`, aynı testi her girdi için ayrı ayrı çalıştırır.

**`pytest.raises` örneği** (beklenen hata):

```python
# tests/unit/test_post_states.py
def test_every_other_pair_is_rejected(pair):
    with pytest.raises(AppError):
        next_status(*pair)
```

**Entegrasyon stratejisi: artımlı.** Big-bang yapmadık. Proje 26 faza bölündü; her fazda bir parça eklendi ve eklenen parçanın testleri bütün eski testlerle birlikte koştu. Strateji büyük ölçüde **yukarıdan aşağı** idi: üst katmanlar (API, servisler) önce yazıldı; video üretimi, sosyal medya ve yapay zekâ gibi dış servislerin yerine **mock/sandbox adaptörler** (dersteki stub'ın karşılığı) kondu. Gerçek Google, YouTube ve Instagram adaptörleri v2.0'da (Faz 20–25) tek tek takıldı.

**Entegrasyonda yakalanan arayüz uyuşmazlığı örnekleri:**
- **D-012:** Render işi gerçekleşen maliyeti kaydediyordu, ama proje yanıtında bu alan yoktu. Arayüz de bu yüzden maliyeti gösteremiyordu.
- **D-011:** Video yeniden üretildiğinde aynı adres kullanıldığı için tarayıcı eski videoyu önbellekten gösteriyordu.

İkisi de parçalar tek başına doğru çalışırken ancak birleşince ortaya çıktı.

**Kabul testi:**
- **Alfa testine benzeyen:** MT'ler. Geliştirme ortamında, kullanıcı gibi davranan Claude tarafından yürütüldü. Google ve Meta giriş ekranlarını gerçek kullanıcı doldurdu.
- **Beta / gerçek kullanıcıyla kullanılabilirlik testi:** v2.0'da yapılmadı ve bilinçli olarak ertelendi (karar K-124). Bu yüzden NFR-07 izlenebilirlik matrisinde "bekliyor" görünür.
- **ATDD'ye benzeyen:** Kullanıcı hikâyelerindeki kabul kriterleri (`01_Requirements/src/User_Stories.md`, AC-xx.y) ve MT'lerin "adım / beklenen" tabloları özellikten önce yazıldı. Cucumber kullanmadık; kriterler Türkçe tablo olarak yazıldı.

**Fonksiyonel olmayan testler:**

| Tür | Gereksinim | Ne yaptık | Sonuç |
|---|---|---|---|
| Yük | NFR-01 | Locust ile 20 sanal kullanıcı, 5 dakika (`tools/loadtest/locustfile.py`) | p95 14 ms, 0 hata (hedef ≤ 2 sn) |
| Performans (süre) | NFR-02 | 10 render ölçümü (`tools/perf/render_benchmark.py`) | 10/10 ≤ 120 sn |
| Zamanlılık | NFR-08 | 20 yayın + 10 seri slotu tam vaktinde mi (`tools/perf/scheduler_timeliness.py`) | gecikme 3–4 sn (hedef ≤ 2 dk) |
| Güvenlik: erişim | NFR-04 | Uygulamadaki **her** uç noktaya kimliksiz, süresi dolmuş, yanlış rol, başkasının kaynağı ile istek | `tests/api/test_access_matrix.py` |
| Güvenlik: gizli veri | NFR-03 | Veritabanı, API yanıtları ve günlüklerde açık parola, token veya kod aranır | `tests/security/test_sensitive_data.py` |
| Güvenlik: girdi | NFR-05 | 12 SQL enjeksiyonu yükü, bozuk girdiler, dış servis hataları | `tests/security/test_input_robustness.py` |
| Maliyet (v2.0) | FR-21 | Gerçek Google servisleriyle video başına ücret | 0,64 $ (hedef < 1 $) |
| Kullanılabilirlik | NFR-07 | v1'de hazırlandı (`06_Validation/Usability_Test.md`); v2.0'da gerçek kişilerle yapılmadı | Bekliyor (K-124) |

**p95 nedir?** İsteklerin %95'i bu süreden kısa sürmüştür. Ortalama yerine kullanılır, çünkü ortalama birkaç çok yavaş isteği gizleyebilir.

### ✍ Kendini dene

5. AIVO'da mock adaptörler, dersteki hangi entegrasyon kavramına karşılık gelir?
6. NFR-07 neden "bekliyor" durumunda? Bu, hangi kabul testi türünün yapılmadığını gösterir?

---

## Hafta 4 — Kod kalitesi, metrikler ve statik analiz

### 📘 Derste ne anlatıldı

**Kalitenin dört bakış açısı:**
- **Kullanımdaki kalite:** Kullanıcının deneyimi.
- **Dış kalite:** Çalışan sistemin davranışı.
- **İç kalite:** Kodun yapısı.
- **Süreç kalitesi:** Yazılımın nasıl üretildiği.

İç kalite kötüyse dış kalite zamanla bozulur.

**Kod kokuları (code smells)**, yani "burada bir sorun olabilir" işaretleri:
- **Uzun metot (long method):** Bir fonksiyon çok iş yapıyor.
- **Büyük sınıf (large class):** Bir sınıf her şeyi biliyor.
- **Özellik kıskançlığı (feature envy):** Bir metot, kendi sınıfından çok başka sınıfın verisini kullanıyor.
- **Geçici alan (temporary field):** Yalnızca bazen dolu olan nesne alanları.
- **İlkel takıntısı (primitive obsession):** Her şeyi düz metin veya sayı olarak taşımak (ör. durumu `"published"` metni olarak tutmak).

**Kötü kalıplar (anti-patterns):**
- **Altın çekiç (golden hammer):** Her soruna aynı aleti uygulamak.
- **Kopyala-yapıştır:** Aynı kodu çoğaltmak.
- **İsviçre çakısı (Swiss army knife):** Her işi yapmaya çalışan aşırı geniş arayüz.

**Metrikler:**

| Metrik | Anlamı | Yorum |
|---|---|---|
| **LoC** | Satır sayısı: fiziksel (boşluk ve yorum dâhil) ve mantıksal (çalışan ifadeler) | Büyüklük ölçüsü; hata yoğunluğunun paydasıdır |
| **Cyclomatic complexity (McCabe)** | Bağımsız yol sayısı. Kontrol akış grafiğinde **M = E − N + 2P** (E kenar, N düğüm, P bileşen sayısı). Pratikte M = karar sayısı + 1 | ≤ 10 iyi kabul edilir; o fonksiyonu tam sınamak için en az M test gerekir |
| **CBO** (nesneler arası bağımlılık) | Bir sınıfın kaç sınıfa bağlı olduğu | Düşük olması istenir |
| **Uyum (cohesion, LCOM)** | Sınıfın metotları aynı veriyle mi çalışıyor? | Yüksek uyum istenir |
| **Kod tekrarı oranı** | Kopyalanmış blokların oranı | Düşük olması istenir |
| **Maintainability Index (MI)** | Satır sayısı, karmaşıklık ve Halstead hacminden hesaplanan bakım kolaylığı puanı | Dersteki ölçekte 80–100 iyi |

**Statik analiz:** Kod çalıştırılmadan incelenir. Araçlar önce kodu **soyut sözdizimi ağacına (AST)** çevirir, sonra bu ağaç üzerinde çeşitli analizler yapar:
- **Sözcüksel (lexical):** Yazım ve kalıp kontrolü.
- **Veri akışı:** Atanmamış değişken kullanımı, kullanılmayan değişken.
- **Kontrol akışı:** Erişilemeyen kod, sonsuz döngü.
- **Güvenlik:** Gömülü parola, enjeksiyon.
- **Tip analizi.**

**Araçlar:** SonarQube, PMD, ESLint, SpotBugs, Pylint, Flake8, Bandit.

**Nereye entegre edilir:**
- IDE'de anında uyarı.
- Derleme (build) aşamasında.
- CI'da **kalite kapısı (quality gate):** eşiği aşan değişiklik birleştirilemez.
- Kod incelemesinde.

### 🛠 AIVO'da nerede uyguladık

**Araçlar ve dersteki karşılıkları:**

| AIVO aracı | Dersteki karşılığı | Analiz türü | v2.0 sonucu |
|---|---|---|---|
| **ruff** | Flake8 / Pylint | Sözcüksel, veri akışı (kullanılmayan değişken ve import), hatalı kalıplar, biçim | 0 bulgu |
| **mypy (strict)** | Tip analizi | Tip | 123 dosyada 0 hata |
| **bandit** | Bandit | Güvenlik | Yüksek/orta 0; düşük 12, hepsi tek tek incelendi (yanlış alarm) |
| **radon** | SonarQube'un karmaşıklık ölçümü | CC ve MI | CC > 10 yok; 961 blok, ortalama 2,42 |
| **pylint `duplicate-code`** | Kod tekrarı oranı | Tekrar | 1 bulgu, gerekçesiyle kabul edildi |
| **oxlint** | ESLint | Arayüz (TypeScript/React) kod hataları | 0 |
| **tsc** | Tip analizi (arayüz) | Tip | 0 |
| **prettier** | Biçim denetimi | Sözcüksel | temiz |
| **Gizli bilgi taraması** | Güvenlik analizi | Repoya API anahtarı veya token kaçmış mı | temiz |

Ayrıntılı rapor: `04_Static_Verification/Static_Analysis_Report.md`.

**Metrikler (v2.0, backend):**

| Metrik | Değer |
|---|---|
| LOC (fiziksel) | 13.819 |
| SLOC (kaynak satırı) | 10.256 |
| LLOC (mantıksal satır) | 8.383 |
| Ortalama CC | 2,42 (en yüksek 10) |
| MI ortalaması / en düşük | 69,3 / 22,8 (`gemini.py`) |
| Kod tekrarı | 1 blok |
| Hata yoğunluğu | 0,74 / KLOC |

**MI ölçeği hakkında not:** Derste 80–100 "iyi" diye verilen ölçek ile radon'un ölçeği farklıdır. Radon puanı farklı normalize eder ve 20'nin üstünü "A" (bakımı kolay) sayar. AIVO'nun 69,3'lük ortalaması radon ölçeğinde A'dır. Rapor yazarken hangi ölçeğin kullanıldığını belirtmek gerekir.

**CBO ve LCOM** için ayrı bir araç çalıştırmadık. Bunların yerine mimari kural koyduk: katmanlar (router → servis → depo/adaptör) yalnızca bir alt katmana bağımlı olabilir, dış servisler yalnızca adaptör arayüzleri üzerinden çağrılır (`ARCHITECTURE.md`). Bu kural bağımlılığı düşük, uyumu yüksek tutmayı amaçlar.

**Kod kokusunu yakalayıp düzelttiğimiz gerçek örnek (uzun metot):** T25.2'de Instagram'ın yeni giriş yöntemi eklenirken `Settings._real_mode_needs_keys` fonksiyonuna yeni kontroller eklendi ve fonksiyonun karmaşıklığı 11'e çıktı. Radon kalite kapısını kırmızıya çevirdi, görev kapatılamadı. Platform kontrolleri ayrı bir yardımcı fonksiyona (`_check_platform_keys`) taşındı ve CC tekrar 10'un altına indi. Bu, dersteki "uzun metodu böl" (extract method) çözümünün aynısıdır.

**Kod tekrarı kararı:** Pylint, `routers/admin.py`'deki `AccountOut` ile `services/admin_users.py`'deki `AccountRow`'un aynı 9 alanı tekrarladığını buldu. Bu bulguyu düzeltmeyip kabul ettik, çünkü biri API yanıt şeması, diğeri servis katmanının veri nesnesi. Birleştirmek katman ayrımını bozardı. Ders notu: her uyarıyı körü körüne düzeltmek değil, gerekçesini yazmak da kalite işidir.

**İlkel takıntısından kaçınma:** Yayın, proje ve seri durumları düz metin olarak değil, `enum` olarak tanımlandı (ör. `PostStatus.PUBLISHED`). mypy de yanlış durum adı yazılırsa kod çalışmadan hatayı yakalar.

**Yanlış alarm (false positive):** Aracın uyardığı ama gerçekte sorun olmayan durumdur. Örneğin bandit, kodda `"password"` kelimesini görünce "parola gömülmüş" sanar; oysa bu bir form alanının adıdır. 12 düşük bulgunun her biri incelendi ve gerekçesi rapora yazıldı.

**Kalite kapısı (quality gate): `tools/check.sh`.** SonarQube'un "kapıdan geçemeyen kod birleştirilemez" fikrini tek bir betikle uyguladık. **Yeşil olmadan hiçbir görev kapatılmadı.**

| Sıra | Kontrol | Kırmızı olma koşulu |
|---|---|---|
| 1 | ruff lint + biçim | herhangi bir bulgu |
| 2 | mypy (strict) | herhangi bir tip hatası |
| 3 | bandit | orta veya yüksek bulgu |
| 4 | pytest + kapsam | bir test kırılırsa veya satır < %80 / dal < %70 |
| 5 | radon | gerekçesiz CC > 10 |
| 6 | etiketsiz test taraması | gereksinim etiketi olmayan test |
| 7 | arayüz: oxlint, prettier, tsc, Vitest, vite build | herhangi bir hata |
| 8 | gizli bilgi taraması | anahtar veya token kalıbı |

**CI:** Her `git push`'ta GitHub Actions aynı kontrolleri temiz bir Linux makinesinde çalıştırır (`.github/workflows/ci.yml`, rapor `05_Dynamic_Testing/CI_Report.md`). Böylece "benim bilgisayarımda çalışıyordu" sorunu yakalanır.

### ✍ Kendini dene

7. `shorts_caption` fonksiyonunun CC değeri kaçtır? (Hafta 8'deki koda bakın.)
8. Bandit'in "parola gömülü" uyarısı her zaman gerçek bir güvenlik açığı mıdır?

---

## Hafta 6 — Kara kutu testi

### 📘 Derste ne anlatıldı

**Kara kutu:** Kodun içine bakılmaz. Yalnızca girdi ve beklenen çıktı gereksinimden çıkarılır. Bir test durumu (test case) şunlardan oluşur: kimlik, ön koşul, girdi, beklenen çıktı, gerçekleşen çıktı, sonuç.

**1. Denklik sınıfı bölümleme (ECP):** Sistemin aynı şekilde davranması beklenen girdiler bir sınıf oluşturur. Her sınıftan bir temsilci yeterlidir.
Ders örneği: "Yaş 18–65 arası kabul". Üç sınıf vardır: < 18, 18–65 ve > 65. Temsilci olarak 10, 35 ve 70 seçilir.

**2. Sınır değer analizi (BVA):** Hatalar en çok sınırlarda olur (bir fazla / bir eksik, off-by-one; `<` yerine `<=` yazmak gibi). Her sınırın bir altı, kendisi ve bir üstü denenir.
Ders örneği: 17, 18, 19 ve 64, 65, 66.

**3. Karar tablosu:** Sonucu birden çok koşulun **birleşimi** belirliyorsa koşullar satırlara, kurallar sütunlara yazılır. Her sütun en az bir testle sınanır.
Ders örneği: e-ticarette indirim. İki koşul vardır: müşteri premium mu, sepet 200 TL'yi geçiyor mu? İki koşul 4 kural üretir, her kurala bir test yazılır.

**4. Durum geçişi testi:** Sistem sonlu durum makinesi (FSM) olarak modellenir: durumlar, olaylar ve geçişler.
Ders örneği: giriş ekranı. Sistem "oturum kapalı" durumundayken doğru bilgilerle giriş yapılırsa "oturum açık" durumuna geçer; yanlış bilgide "oturum kapalı" kalır. Test edilecekler: her izinli geçiş, izinsiz geçişlerin reddedilmesi ve son durumlar.

**5. Kullanım durumu (use case) testi:** Kullanım durumundaki ana akış ve alternatif / hata akışlarının her biri bir test senaryosu olur.

**Ödev örneği (koltuk atama):** Bilet numarası 1001–1150, sıra 1–25, koltuk 1–6. **Tek hata varsayımı** (single fault assumption): her testte yalnızca bir girdi geçersiz yapılır, diğerleri geçerli ve nominal değerde tutulur. Böylece bir test başarısız olursa nedeni kesin bilinir.

Bu ödeve ECP ve BVA'nın nasıl uygulanacağına kısa bir örnek:

| Girdi | Geçerli sınıf | Geçersiz sınıflar | BVA değerleri |
|---|---|---|---|
| Bilet no | 1001–1150 | < 1001, > 1150 | 1000, 1001, 1002, 1149, 1150, 1151 |
| Sıra | 1–25 | < 1, > 25 | 0, 1, 2, 24, 25, 26 |
| Koltuk | 1–6 | < 1, > 6 | 0, 1, 2, 5, 6, 7 |

Tek hata varsayımıyla bir test örneği: (bilet 1000, sıra 13, koltuk 3). Burada yalnızca bilet sınırın dışındadır.

### 🛠 AIVO'da nerede uyguladık

AIVO'daki iş kurallarının neredeyse hepsi kara kutu teknikleriyle, SRS'ten çıkarılarak test edildi. Testler kod yazılmadan önce yazıldı; kodun içine bakmadan SRS'teki sayılar, hata kodları ve tablolar birebir teste döküldü.

#### ECP — hashtag kuralı (BR-07)

| Sınıf | Temsilci | Beklenen |
|---|---|---|
| Geçerli, Türkçe karakterli | `#çayğüşöı` | ✓ |
| `#` yok | `kahve` | ✗ |
| Çift `#` | `##kahve` | ✗ |
| Boşluk içeriyor | `#kahve sever` | ✗ |
| Tire içeriyor | `#kahve-sever` | ✗ |
| Metin değil | `None`, `5`, `["#a"]` | ✗ (`test_non_string_hashtag_is_invalid`) |

Dosya: `tests/unit/test_rules_caption.py`.

ECP'yi şu yerlerde de kullandık:
- Platform hata kodları: 401 → kalıcı hata sınıfı; 429 ve 5xx → geçici hata sınıfı (`tests/unit/test_youtube_uploader.py::test_errors_are_classified`).
- Sektör, ton ve ses seçimleri.
- E-posta biçimi.
- Ses ve dil eşleşmesi (BR-18).

#### BVA — yayın zamanlama penceresi (BR-05)

Kural: "Yayın en erken 15 dakika, en geç 30 gün (43.200 dk) sonrasına planlanabilir." Dersteki 17/18/19 örneğinin birebir karşılığı:

```python
# tests/unit/test_post_scheduling.py
@pytest.mark.req("BR-05")
@pytest.mark.parametrize(("minutes", "ok"), [
    (-60, False),     # geçmiş (geçersiz sınıf)
    (14, False),      # alt sınırın bir altı
    (15, True),       # alt sınır
    (43_200, True),   # üst sınır
    (43_201, False),  # üst sınırın bir üstü
])
def test_r5_window(w, minutes, ok): ...
```

Başka BVA örnekleri:
- **Video süresi (BR-04):** Instagram Reels için 14,9 sn ✗ · 15,0 ✓ · 90,0 ✓ · 90,1 ✗. YouTube Shorts için 60,0 ✓ · 60,1 ✗ (`test_r4_duration`).
- **Hashtag uzunluğu:** `#` + 49 karakter ✓, `#` + 50 karakter ✗.
- **Açıklama uzunluğu (D-014 testi):** 92 karakterlik metin + " #Shorts" = tam 100 karakter ✓ (sınır).
- **Hesap geçerlilik süresi:** Sürenin bittiği andan −1 sn, 0 sn ve +1 sn (`test_r2_account_expiry_boundary`).
- Parola uzunluğu (FR-01), aylık kota (BR-02), onay penceresi (BR-17).

#### Karar tablosu — yayın planlama (SRS 5.3, R1–R8)

| Kural | Koşul | Sonuç (hata kodu) | Test (`tests/unit/test_post_scheduling.py`) |
|---|---|---|---|
| R1 | Video üretilmemiş | `VIDEO_NOT_RENDERED` | `test_r1_video_not_rendered` |
| R2 | Hesabın süresi dolmuş | `ACCOUNT_NOT_AVAILABLE` | `test_r2_account_expiry_boundary` |
| R3 | Proje bu platformu hedeflemiyor | `PLATFORM_NOT_TARGETED` | `test_r3_platform_not_targeted` |
| R4 | Süre platform sınırının dışında | `DURATION_OUT_OF_RANGE` | `test_r4_duration` |
| R5 | Zaman penceresi dışında | BR-05 kodu | `test_r5_window` |
| R6 | Aynı hesapta çakışan yayın | BR-06 kodu | `test_r6_conflict_boundaries` |
| R8 | Her şey uygun | `SCHEDULED` | `test_r8_accepted_as_scheduled` |

Dersin ötesinde bir ek: **koşul sırası testi.** Birden çok koşul aynı anda bozuksa hangi hatanın döneceği de SRS'te yazılıdır. `test_r3_platform_not_targeted`'da süre de zaman penceresi de bozuktur. SRS'e göre önce R3 kontrol edildiği için `PLATFORM_NOT_TARGETED` dönmelidir.

İkinci karar tablosu: SRS 5.5, seri slotları (S1–S5) → `tests/unit/test_rules_slots.py`.

#### Durum geçişi — yayın durumları (SRS Şekil 3)

```
SCHEDULED ──yayın başladı──▶ PUBLISHING ──yüklendi──▶ PUBLISHED
    │                            │
    └─iptal──▶ CANCELLED         ├─geçici hata──▶ RETRY_WAIT ──▶ PUBLISHING
                                 └─kalıcı hata──▶ FAILED
```

```python
# tests/unit/test_post_states.py
EXPECTED = {(S.SCHEDULED, E.PUBLISH_STARTED): S.PUBLISHING, ...}   # diyagramın birebir kopyası

def test_allowed_transitions(pair, target):          # 1) her izinli geçiş doğru hedefe gidiyor mu
    assert next_status(*pair) is target

INVALID = [p for p in product(S, E) if p not in EXPECTED]
def test_every_other_pair_is_rejected(pair):         # 2) geri kalan TÜM durum × olay çiftleri reddediliyor mu
    with pytest.raises(AppError):
        next_status(*pair)
```

`product(S, E)` her durum × her olay çiftini üretir. Diyagramda olmayan her çift otomatik olarak "reddedilmeli" testine dönüşür. Bu yöntemle hem izinsiz geçişler hem de son durumlardan (PUBLISHED, CANCELLED, FAILED) çıkış denemeleri unutulmadan sınanır. Dersteki giriş ekranı FSM'sinin daha büyük bir örneği budur.

Diğer durum makineleri:
- Proje durumları (Şekil 2): `tests/unit/test_project_states.py`.
- Seri durumları (Şekil 4): `tests/unit/test_rules_series_states.py`.
- Giriş kilidi: art arda 5 yanlış paroladan sonra hesap 15 dakika kilitlenir (FR-02, BR-10). Dersteki oturum açık / oturum kapalı örneğine bir "kilitli" durumu eklenmiş hâlidir.

#### Kullanım durumu testi

`01_Requirements/src/Use_Case_Specs.md`'deki her kullanım durumunun ana akışı ve alternatif akışları MT adımlarına dönüştürüldü. Örneğin UC-01 (sosyal hesap bağlama) için:
- **Ana akış:** İzin ver → hesap bağlandı.
- **Alternatif akış:** Vazgeç → hesap bağlanmadı.
- **Hata akışı:** Aynı platform hesabı başka bir kullanıcıya bağlıysa → `ACCOUNT_ALREADY_CONNECTED` hatası.

Bu akışlar MT-07'de ve `tests/api/test_social_callback_api.py`'de sınandı.

#### Tek hata varsayımı AIVO'da

Testlerimizde her test **tek bir** koşulu bozar, diğerleri geçerli kalır. Bunu kolaylaştıran `tests/factories.py`'dir: her şeyi geçerli değerlerle üretir, test yalnızca bozmak istediği alanı değiştirir. Örneğin `test_r1_video_not_rendered`'da yalnızca video eksiktir; hesap, platform ve zaman geçerlidir. Bu ilkenin bilinçli olarak çiğnendiği tek yer koşul sırası testleridir (R3 testi), çünkü orada amaç zaten iki hatanın aynı anda olmasıdır.

#### Hata tahmini (error guessing)

Derste adı geçmeyen ama kara kutu ailesinden bir teknik daha kullandık: deneyime dayanarak "burada ne ters gidebilir?" diye düşünüp o durumu bilerek oluşturmak.
- Dış servislerin zaman aşımı, 5xx, 429 ve bozuk yanıt vermesi: `tests/security/test_input_robustness.py` (`test_text_adapter_faults`, `test_media_adapter_faults`).
- Gemini'nin bağlantıyı yanıt vermeden kapatması: D-013 gerçek kullanımda bulundu, sonra teste dönüştürüldü.

### ✍ Kendini dene

9. BR-05 için BVA değerleri neden 14, 15, 43.200 ve 43.201'dir?
10. `test_post_states.py`'de `INVALID` listesi neden elle yazılmamış da `product` ile üretilmiş?

---

## Hafta 7 — GUI (arayüz) testi

### 📘 Derste ne anlatıldı

**GUI testi**, kullanıcının gördüğü ve dokunduğu her şeyi sınar: girdiler, butonlar, formlar, açılır listeler, modal ve uyarı pencereleri, sayfalar arası gezinme ve dinamik içerik.

**Elle test ile otomatik test:**
- **Elle (manuel):** Esnektir, görsel sorunları ve kullanılabilirliği görür. Ama yavaştır ve tekrarlaması zordur.
- **Otomatik:** Hızlıdır ve her değişiklikte tekrarlanabilir (regresyon). Ama kurulumu zahmetlidir ve ekran değişince testler kırılabilir.

**Araçlar:** Selenium, Playwright, Cypress (web); Appium (mobil); UFT (ticari).

**İyi uygulamalar:**
- **Açık bekleme (explicit wait):** Sabit `sleep` yerine "öğe görünene kadar bekle". Sabit bekleme ya gereksiz yavaşlatır ya da yetmez.
- **Kararlı seçiciler:** Sayfa düzenine bağlı CSS yolları yerine kararlı kimlikler veya `data-*` öznitelikleri kullanılır. Böylece tasarım değişse de test kırılmaz.
- **Doğrulama ifadeleri (assertion):** Her adımdan sonra beklenen durum kontrol edilir.
- **Regresyon:** GUI testleri her değişiklikte yeniden koşulur.
- **Çapraz tarayıcı:** Farklı tarayıcı ve ekran boyutlarında denenir.

**Playwright form örneği (dersteki fikir):** Sayfaya git → alanları doldur → gönder butonuna bas → başarı mesajının göründüğünü doğrula.

### 🛠 AIVO'da nerede uyguladık

AIVO'da GUI testi iki katmanda yapıldı:

| Katman | Ne | Araç | Nerede |
|---|---|---|---|
| **Otomatik bileşen testleri** | Her ekranın davranışı: butonlar, formlar, hata mesajları, modallar | Vitest + Testing Library | `03_Application/frontend/src/**/*.test.tsx` (19 dosya, 346 test) |
| **Uçtan uca tarayıcı testleri** | Uygulamanın tamamı, gerçek tarayıcıda, kullanıcı gibi | Claude'un yerleşik tarayıcısı (otomasyonla yürütülen elle test) | Geçen 21 MT, `06_Validation/MANUAL_TESTS.md` |

**Dersteki iyi uygulamaların AIVO kodundaki karşılıkları:**

| Ders uygulaması | AIVO'daki karşılığı | Kullanım sayısı (arayüz testlerinde) |
|---|---|---|
| Kararlı seçici | Erişilebilirlik rolü ve etiketiyle seçim: `getByRole('button', { name: 'Vazgeç' })`, `getByLabelText(...)`. Düzen değişse de buton adı değişmedikçe test kırılmaz. Gerektiğinde `data-testid` | `getByRole` 191, `getByLabelText` 86, `getByTestId` 38 |
| Açık bekleme | `findByRole` / `findByText`: öğe görünene kadar bekler (Playwright'ın `waitFor`'unun karşılığı) | `findByRole` 107, `findByText` 78 |
| Gerçek kullanıcı etkileşimi | `userEvent.click`, `userEvent.type` (tıklama ve klavye olaylarını gerçeğe yakın üretir) | 141 |
| Assertion | `expect(...).toBeInTheDocument()`, `toHaveTextContent(...)` | her testte |

Kararlı seçici kuralı mimari belgede de yazılıdır: önemli butonlar, form alanları ve durum metinleri erişilebilir bir ad taşır (`ARCHITECTURE.md` §9).

**Modal testi örneği** (dersteki "modals/alerts" senaryosu):

```ts
// frontend/src/pages/social-accounts/socialAccounts.test.tsx
const dialog = screen.getByRole('dialog', { name: 'Hesap bağlantısı kaldırılsın mı?' })
expect(dialog).toHaveTextContent('paylaşımlar iptal edilir')
await user.click(within(dialog).getByRole('button', { name: 'Vazgeç' }))
// ardından: sunucuya hiçbir silme isteği gitmediği doğrulanır
```

**Tasarım kararı: tarayıcının kendi `alert` / `confirm` pencereleri yasak.** Bunlar otomasyon araçlarını kilitler (Selenium ve Playwright'ta da ayrıca ele alınmaları gerekir). Bu yüzden bütün onaylar uygulama içi bir modal bileşeniyle yapıldı (`frontend/src/components/ConfirmDialog.tsx`, `ARCHITECTURE.md` §9). Bu bir **test edilebilirlik için tasarım** örneğidir.

**Dersteki senaryoların AIVO karşılıkları:**

| Ders senaryosu | AIVO örneği |
|---|---|
| Girdi doğrulama | Kayıt formunda geçersiz e-posta veya kısa parola → alanın altında hata mesajı |
| Form gönderme | Marka profili, proje oluşturma, açıklama kaydetme. D-002: "kaydedildi" mesajının görünmemesi MT'de yakalandı |
| Açılır liste | Sektör, ton, ses ve platform seçimleri |
| Modal | Hesap kaldırma, seriyi yeniden başlatma onayları (`series.test.tsx`) |
| Gezinme | Eski adreslerin yenilerine yönlendirilmesi (`components/legacyRedirect.test.tsx`), oturum açmadan korumalı sayfaya gidilince giriş sayfasına yönlendirme (`auth/auth.test.tsx`) |
| Dinamik içerik | Video üretimi sırasında ilerleme çubuğu ve maliyet kartı; deneme modu bandı (`components/demoModeBanner.test.tsx`) |

**Uçtan uca tarayıcı testleri (MT) nasıl yürütüldü:**
1. Uygulama başlatıldı.
2. Tarayıcıda yeni bir sekme açıldı.
3. `MANUAL_TESTS.md`'deki her adım uygulandı.
4. Her adımdan sonra sayfa okundu ve beklenen sonuçla karşılaştırıldı.
5. Tarayıcı konsolunda hata olup olmadığına bakıldı.
6. Gerekiyorsa veritabanı veya API durumu `curl` ile doğrulandı.
7. Sonuç tablosuna her adım için gözlem ve kanıt (ekran görüntüsü, video kareleri) yazıldı: `06_Validation/evidence/`.

Bu, dersteki elle test ile otomatik testin arasında bir yöntemdir: adımlar önceden yazılıdır ve bir yapay zekâ ajanı tarafından tekrarlanabilir biçimde yürütülür. Ama göz gerektiren yargılar da yapılır (ekran anlaşılır mı, düzen bozuk mu).

| MT | Ne denendi | Sonuç |
|---|---|---|
| MT-01…MT-15 | v1.0'ın bütün akışları (kayıt, proje, video, planlama, seri, onay, yönetici, bir haftalık kullanım) | Geçti |
| MT-16 | Temiz bilgisayara sıfırdan kurulum | 2. denemede geçti (D-010) |
| MT-18 | Gerçek demo modu | Geçti |
| MT-19 | Yeni arayüzü ilk kez gören kullanıcı | 2. denemede geçti (D-008) |
| MT-23 | Gerçek yapay zekâyla video (Google) | Geçti, video başına 0,64 $ |
| MT-24 | Gerçek YouTube trend raporu → fikirden video | 2. turda geçti (D-013) |
| MT-25 | YouTube ve Instagram'a gerçek zamanlanmış yayın | Geçti |
| MT-17, 20, 21, 22 | v1.1 ve v2.0 ara kontrolleri | Ertelendi; 21 geçen teste dâhil değil |

**Çapraz tarayıcı / ekran boyutu:** Her v2.0 fazının sonundaki öz denetimde (🔍) ekranlar dar (375 px, telefon) ve geniş ekranda açılıp kontrol edildi. Kontrol listesi şuydu:
- Hiç bilmeyen bir esnaf ne yapacağını 5 saniyede anlıyor mu?
- Terimler `03_Application/UI_GLOSSARY.md`'deki sözlüğe uyuyor mu?
- Boş, yükleniyor ve hata durumları tasarlanmış mı?
- Konsolda hata var mı?

Farklı tarayıcı motorlarında (Firefox, Safari) sistematik test yapılmadı. Bu, projenin bilinen bir sınırıdır.

**Çıktının kendisine bakmak:** Video üreten ekranlarda yalnızca "video hazır" yazısına değil, videonun kendisine bakıldı. Videodan kareler çıkarılıp incelendi. T25.1b'de iki kusur bu yolla bulundu: sahne geçişinde altyazıların üst üste binmesi ve kapanış cümlesinin tekrarlanması.

**GUI testinin değeri, AIVO'dan kanıtla:** v1.0 hatalarının 4'ünü ve v2.0 hatalarının çoğunu birim testleri değil, tarayıcı testleri buldu (D-001 oturum durumu, D-002 görünmeyen mesaj, D-011 önbellek, D-012 ekranda görünmeyen maliyet).

### ✍ Kendini dene

11. `getByRole('button', { name: 'Vazgeç' })` neden `div > button:nth-child(2)` gibi bir CSS seçiciden daha iyidir?
12. AIVO'da `window.confirm` kullanılmamasının test ile ilgisi nedir?

---

## Hafta 8 — Beyaz kutu testi ve kapsam

### 📘 Derste ne anlatıldı

**Beyaz kutu:** Kodun iç yapısı bilinerek test tasarlanır. Amaç, kodun belirli parçalarının testlerle çalıştırıldığından emin olmaktır. Bunun ölçüsü **kapsam (coverage)**'dır.

**Kapsam kriterleri (zayıftan güçlüye):**

| Kriter | Şart | Not |
|---|---|---|
| **İfade (statement)** | Her satır en az bir kez çalışmalı | En zayıf kriter |
| **Karar / dal (decision / branch)** | Her `if`'in hem doğru hem yanlış yolu çalışmalı | Dal kapsamı tamsa ifade kapsamı da tamdır (branch ⇒ statement) |
| **Koşul (condition)** | Bileşik koşuldaki her alt koşul (`a and b`'deki `a` ve `b`) hem doğru hem yanlış olmalı | Karar kapsamını garanti etmez |
| **MC/DC** | Her alt koşulun, diğerleri sabitken kararın sonucunu **tek başına** değiştirdiği gösterilmeli | Havacılık standardı DO-178C'nin en kritik seviyede istediği kriter; n koşul için yaklaşık n + 1 test |
| **Yol (path)** | Baştan sona olası her yol çalışmalı | Döngüler yüzünden yol sayısı patlar (kombinatoryal patlama); pratikte tam uygulanamaz |

**Örnek:** `if a and b:` için:
- Karar kapsamı 2 test ister (bir doğru, bir yanlış).
- MC/DC 3 test ister: (D, D) → doğru; (Y, D) → yanlış, burada `a`'nın etkisi gösterilir; (D, Y) → yanlış, burada `b`'nin etkisi gösterilir.

**Araçlar:** coverage.py ve pytest-cov (Python), JaCoCo (Java), gcov (C/C++).

```bash
coverage run --branch -m pytest     # dal ölçümüyle çalıştır
coverage report -m                  # eksik satırları listele
coverage html                       # renkli HTML rapor
```

### 🛠 AIVO'da nerede uyguladık

**Ölçüm ayarı:** Dal ölçümü her zaman açıktır:

```toml
# 03_Application/backend/pyproject.toml
[tool.coverage.run]
source = ["app"]
branch = true
omit = ["app/cli.py"]  # etkileşimli komut satırı; gerekçe TESTING.md §4
```

`tools/check.sh` testleri `pytest -n auto --cov` ile koşar (pytest-cov, `-n auto` paralel çalıştırma) ve eşiklerin altında kalınırsa kırmızı verir.

**Hedef ve gerçekleşen (NFR-09):**

| | Hedef | Backend | Arayüz |
|---|---|---|---|
| İfade (satır) | ≥ %80 | **%99,4** | %96,0 |
| Dal | ≥ %70 | **%97,0** | %92,0 |

HTML rapor: `05_Dynamic_Testing/Coverage_Report/`.

**Kapsanmayan satırlar nerede?** Ağırlıklı olarak gerçek dış servis adaptörlerinin nadir hata dallarındadır (Google, YouTube ve Instagram'ın bazı beklenmedik yanıtları). Testler ağa çıkmadığı için bu dallar ancak sahte HTTP yanıtlarıyla sınanabilir; en olası hata yolları sınandı, geri kalanı MT'lerde gerçek servisle denendi.

**Kapsam ve CC'yi bir arada gösteren küçük örnek:** D-014 düzeltmesinden sonraki `shorts_caption` fonksiyonu:

```python
# app/adapters/real/youtube.py
def shorts_caption(caption: str, limit: int) -> str:
    text = caption.strip()
    if SHORTS_TAG.lower() in text.lower():   # karar 1
        return text
    if not text:                              # karar 2
        return SHORTS_TAG
    with_tag = f"{text} {SHORTS_TAG}"
    return with_tag if len(with_tag) <= limit else text   # karar 3
```

- **CC** = 3 karar + 1 = **4**. Yani fonksiyonu tam sınamak için en az 4 bağımsız yol gerekir.
- `test_shorts_tag_is_added_within_br07_limit` bu 4 yolun hepsini çalıştırır:

| Test girdisi | Karar 1 | Karar 2 | Karar 3 | Sonuç |
|---|---|---|---|---|
| `"Merhaba #shorts"` | D | — | — | metin aynen döner |
| `""` | Y | D | — | `#Shorts` |
| `"Merhaba"` | Y | Y | D (sığar) | `Merhaba #Shorts` |
| `"kelime " * 15` | Y | Y | Y (sığmaz) | metin kesilmeden döner |

- Böylece ifade kapsamı %100, dal kapsamı %100 ve bu fonksiyonda yol kapsamı da %100 olur. Fonksiyonda döngü olmadığı için yol sayısı CC'ye eşittir.
- Ek olarak `"a" * 92` girdisi, `<= limit` koşulunu tam sınırda (100 karakter) sınar. Bu bir kara kutu (BVA) tekniğidir. İki yaklaşım birbirini tamamlar: beyaz kutu "her yol çalıştı mı?", kara kutu "sınırda doğru mu?" diye sorar.

**Koşul ve MC/DC:** AIVO'da ölçülmedi. coverage.py yalnızca ifade ve dal kapsamını ölçer; Python için yaygın bir MC/DC aracı yoktur. Ayrıca AIVO havacılık gibi güvenlik-kritik bir sistem değildir. Bunun yerine bileşik koşulların her alt koşulu, karar tablosu testleriyle **ayrı ayrı** bozuldu. Örneğin yayın planlamada R1–R6'nın her biri tek başına bozulup sonucun değiştiği gösterildi (tek hata varsayımı). Bu, MC/DC'nin "her koşulun bağımsız etkisini göster" fikrine yakındır.

**Yol kapsamı:** Ölçülmedi, çünkü döngülü fonksiyonlarda pratikte imkânsızdır. Bunun yerine karmaşıklığı sınırladık: CC ≤ 10 kuralı sayesinde her fonksiyonun bağımsız yol sayısı küçük kaldı (ortalama 2,42).

**Kritik ders: %100 kapsam hatasızlık demek değildir.** v1.1'de backend kapsamı **%100**'dü, yine de 9 hata bulundu. Hiçbirini birim testleri yakalamadı; tarayıcı testleri, ölçüm günlükleri ve başka bir işletim sisteminde kurulum yakaladı. Kapsam "kod çalıştı" der, "kod doğru davrandı" demez. Üç örnek:
- **D-009:** Kod %100 kapsanıyordu, ama testler günün belli saatlerinde kırılıyordu. Kapsam zamanı ölçmez.
- **D-014:** Kesme satırı kapsanıyordu, ama kesmenin kendisi yanlıştı (gereksinim yorumu hatası).
- **D-013:** Hata sınıflandırma dalı kapsanıyordu, ama `RemoteDisconnected` hiç düşünülmemiş bir girdiydi. Kapsam, yazılmamış kodu ölçemez.

### ✍ Kendini dene

13. Dal kapsamı %100 ise ifade kapsamı da %100 müdür? Tersi doğru mu?
14. `if a and b:` için MC/DC'yi sağlayan 3 testi yazın.

---

## Ek A — Derste adı geçmeyen ama testi mümkün kılan teknikler

Bu teknikler belirli bir haftaya ait değildir, ama yukarıdaki testlerin hepsini mümkün kıldılar.

### A.1. Sahte servisler (mock, sandbox, fake HTTP)

**Sorun:** Video üretmek Google'a para ödetir, yayın gerçek hesaba gider, internet yavaş veya kopuk olabilir. Bu yüzden testler **asla ağa çıkmaz** (proje kuralı C-01).

**Çözüm:** Dış servisler bir arayüzün (adaptörün) arkasındadır. Testte gerçek adaptörün yerine sahtesi konur. Hafta 3'teki "stub" fikrinin uygulamasıdır.

| Tür | Anlamı | AIVO'da |
|---|---|---|
| Mock adaptör | Gerçeğin yerine geçen, her seferinde aynı çıktıyı veren sürüm | `app/adapters/mock/` (metin, görsel, ses); deneme modu da bunu kullanır |
| Sandbox | Gerçek platform gibi davranan yerel taklit | `app/adapters/sandbox/` (sahte YouTube/Instagram izin sayfası ve yayın) |
| Fake HTTP | Gerçek adaptör kodunu çalıştırır, ama ağ yerine önceden hazırlanmış yanıtlar verir | `FakeHttp` (`tests/unit/test_real_adapters.py`), `test_youtube_uploader.py`, `test_instagram_uploader.py` |

### A.2. Sahte saat (FakeClock)

**Sorun:** "Onay 60 dakika içinde verilmezse süre dolar" kuralını test etmek için gerçekten 60 dakika beklemek olmaz.

**Çözüm:** Kod hiçbir zaman `datetime.now()` çağırmaz (kural C-06); saati dışarıdan alır (`app/clock.py`). Testte sahte saat verilir ve zaman elle ileri alınır:

```python
clock = FakeClock(datetime(2027, 1, 10, 9, 0, tzinfo=UTC))
clock.advance(timedelta(minutes=61))   # 61 dakika "geçti", anında
```

Sahte saatle sınanan kurallar:
- Giriş kilidinin süresi.
- Onay penceresi (BR-17).
- Seri slotlarının üretimi.
- Yeniden deneme beklemeleri (BR-09).
- Ay dönümünde kotanın sıfırlanması.
- YouTube belirtecinin süresi bitmeden 10 dakika önce yenilenmesi (BR-23).

Hafta 2'deki zamanlama hatası (D-009) da bu konuyla ilgilidir: başlangıç saati de sabitlenmelidir.

### A.3. Fabrikalar

`tests/factories.py`, her test için kısa yoldan geçerli kullanıcı, marka, proje ve hesap üretir. Her test kendi temiz veritabanını kurar. Bu sayede testler birbirini etkilemez ve paralel koşabilir (`pytest-xdist`). Fabrikalar, Hafta 6'daki tek hata varsayımını da kolaylaştırır.

### A.4. İzlenebilirlik (traceability)

Amaç: her gereksinimin hangi testlerle doğrulandığını bilmek ve testi olmayan gereksinim bırakmamak.

1. Her backend testi doğruladığı gereksinimle etiketlenir: `@pytest.mark.req("FR-10", "BR-05")`. Arayüz testlerinde aynı iş `describe('... (FR-04, MT-07)')` adıyla yapılır.
2. `tools/check.sh`, etiketsiz test kalmadığını denetler.
3. `tools/traceability/traceability.py` testleri gerçekten çalıştırır, etiketleri ve sonuçları toplar, MT sonuçlarını ekler ve matrisi **otomatik üretir**:
   - `02_Test_Planning/Traceability.md` (SRS v1.1)
   - `02_Test_Planning/Traceability_v2.0.md` (v2.0)

v2.0 sonucu: 59 gereksinimden 57'si karşılandı. Testi olmayan gereksinim yok. Bekleyen 2 gereksinim:
- **NFR-07:** Kullanılabilirlik (K-124).
- **NFR-10:** Gerçek modda sistematik maliyet ve süre ölçümü (K-102). MT-23'te tek bir gözlem var.

```bash
cd 03_Application/backend && uv run python ../../tools/traceability/traceability.py --v2
```

---

## Ek B — Hafta ↔ kanıt eşleştirme tablosu

| Hafta | Konu | AIVO'daki ana kanıt |
|---|---|---|
| 1 | Doğrulama (statik) | `01_Requirements/Requirements_Review.pdf`, `04_Static_Verification/Code_Review_Report.md` |
| 1 | Geçerleme (dinamik) | `05_Dynamic_Testing/Test_Report_v2.0.md`, `06_Validation/MANUAL_TESTS.md` |
| 1 | V-modeli | SRS → MT, Use_Case_Specs → sistem testi, ARCHITECTURE → `tests/api` ve `tests/integration`, modüller → `tests/unit` |
| 2 | Hata kaydı ve yaşam döngüsü | `07_Defect_Management/Defect_Log.md`, `Bug_Report.xlsx` |
| 2 | Regresyon ve değişiklik talebi | `07_Defect_Management/Regression_Test_Report.md`, `CR-02_…`, `CR-03_…` |
| 2 | Metrikler | `08_Final_Assessment/Quality_Metrics_Report.md` |
| 3 | Birim / API / entegrasyon | `tests/unit/`, `tests/api/`, `tests/integration/` |
| 3 | Sistem / kabul | `05_Dynamic_Testing/System_Test_Report.md`, `06_Validation/UAT_Guide.md`, `UAT_Report.md` |
| 3 | Fonksiyonel olmayan | `tools/loadtest/`, `tools/perf/`, `tests/security/`, `05_Dynamic_Testing/reports/` |
| 4 | Statik analiz ve metrikler | `04_Static_Verification/Static_Analysis_Report.md` |
| 4 | Kalite kapısı ve CI | `tools/check.sh`, `.github/workflows/ci.yml`, `05_Dynamic_Testing/CI_Report.md` |
| 6 | ECP / BVA | `tests/unit/test_rules_caption.py`, `tests/unit/test_post_scheduling.py` |
| 6 | Karar tablosu | `tests/unit/test_post_scheduling.py` (R1–R8), `tests/unit/test_rules_slots.py` (S1–S5) |
| 6 | Durum geçişi | `tests/unit/test_post_states.py`, `test_project_states.py`, `test_rules_series_states.py` |
| 6 | Kullanım durumu | `01_Requirements/src/Use_Case_Specs.md` → MT adımları |
| 7 | GUI otomatik | `03_Application/frontend/src/**/*.test.tsx` |
| 7 | GUI uçtan uca | `06_Validation/MANUAL_TESTS.md`, `06_Validation/evidence/` |
| 8 | Kapsam | `pyproject.toml` (`branch = true`), `05_Dynamic_Testing/Coverage_Report/` |
| Ek | İzlenebilirlik | `02_Test_Planning/Traceability_v2.0.md` |

---

## Ek C — Çalışma soruları ve cevapları

1. **Doğrulamadır.** Kod çalıştırılmadan bir belge incelenir ve "şartname doğru ve tutarlı yazıldı mı?" diye bakılır. Bu statik bir yöntemdir.
2. **Kabul testidir** (V-modelinin en üst sağ köşesi). Gereksinimlerin karşılığıdır, çünkü "esnaf videosunu gerçekten yayınlayabiliyor mu?" sorusunu cevaplar.
3. **Error:** Günlüğe isteğin tam adresini yazmanın güvenli olduğunu düşünmek. **Defect:** Erişim günlüğünün sorgu dizesini (`code`, `state`) filtrelemeden yazması. **Failure:** `logs/app.log` dosyasında gizli OAuth kodunun açıkça görünmesi.
4. **Evet.** Önem, zararın büyüklüğüdür; öncelik, aciliyettir. Örneğin D-002 ("kaydedildi" mesajı görünmüyor) önemce Düşük'tü, ama MT-06'yı geçirmeyi engellediği için hemen düzeltildi. Bu da yüksek öncelik demektir.
5. **Stub'a** karşılık gelir; strateji yukarıdan aşağı artımlı entegrasyondur. Üst katmanlar gerçek, alttaki dış servisler sahtedir. Gerçek adaptörler sonradan birer birer takıldı.
6. Gerçek kişilerle kullanılabilirlik testi yapılmadı (K-124). Bu, **beta testi / kullanıcı kabul testinin** gerçek kullanıcılarla yapılmadığını gösterir. MT'ler alfa testine benzer.
7. **4.** Fonksiyonda 3 karar var (iki `if` ve bir koşullu ifade); CC = 3 + 1.
8. **Hayır.** Bu bir yanlış alarm (false positive) olabilir. Örneğin `"password"` bir alan adıdır. Her uyarı incelenmeli ve gerekçesi yazılmalıdır.
9. Alt sınır 15'tir: bir altı 14, kendisi 15. Üst sınır 43.200'dür: kendisi 43.200, bir üstü 43.201. Off-by-one hataları tam bu değerlerde ortaya çıkar.
10. Elle yazılsaydı bir çift unutulabilirdi. Bütün durum × olay çiftlerini üretip izinli olanları çıkarmak, eksiksiz bir "geçersiz geçiş" listesi verir. Diyagrama yeni bir durum eklenince liste kendiliğinden büyür.
11. Kullanıcının gördüğü şeye (rol ve ad) bağlıdır. Sayfa düzeni, renkler veya butonun sırası değişse de buton adı aynı kaldıkça test kırılmaz. Ayrıca ekran okuyucu kullananlar için erişilebilirliği de dolaylı olarak test eder.
12. Tarayıcının kendi pencereleri otomasyon araçlarını kilitler ve test içinde kontrol edilemez. Uygulama içi modal ise sıradan bir sayfa öğesidir: `getByRole('dialog')` ile bulunur, içeriği doğrulanır, butonlarına tıklanır.
13. **Evet**, dal kapsamı tamsa her satır en az bir dalda çalışmış olur. **Tersi doğru değildir.** Örneğin `else`'i olmayan bir `if`'te koşul hep doğruyken bütün satırlar çalışır ama "yanlış" dalı hiç denenmemiştir.
14. (a = D, b = D) → doğru; (a = Y, b = D) → yanlış, burada `a`'nın etkisi gösterilir; (a = D, b = Y) → yanlış, burada `b`'nin etkisi gösterilir.

---

## Ek D — Projeden çıkan dersler

1. **Yüksek kapsam hatasızlık demek değildir** (Hafta 8). %100 kapsamla bile hatalar çıktı; farklı test türleri farklı hataları buluyor.
2. **Geçerleme olmadan doğrulama eksik kalır** (Hafta 1). Kurallar doğru çalışırken kullanıcı işinin bittiğini anlayamayabilir (D-002).
3. **Sahte servis gerçeğin yerini tutmaz** (Hafta 3). Gerçek ağ bağlantıyı koparır (D-013), tarayıcı önbellek tutar (D-011), platform giriş yöntemini değiştirir (Instagram, K-122). Gerçek modda uçtan uca test şarttır.
4. **Zaman da bir test girdisidir** (Hafta 2, zamanlama hataları). Dışarıdan verilen saat, zamana bağlı her kuralı saniyesine kadar test edilebilir kıldı.
5. **Çıktının kendisine bak** (Hafta 7). "Video üretildi" testi geçse de karelere bakınca altyazı çakışması görüldü.
6. **Kalite kapısı disiplin sağlar** (Hafta 4). `check.sh` kırmızıyken görev kapatılmadığı için sorunlar ana dala ulaşmadan yakalandı.
7. **Farklı ortam, farklı hata** (Hafta 2, kurulum hataları). Windows'ta yapılan kurulum denemesi, geliştiricinin Mac'inde görünmeyen üç sorunu buldu (D-007, D-008, D-009).

---

## Ek E — Sözlük

| Terim | Kısa anlamı | Hafta |
|---|---|---|
| Verification / Validation | Ürünü doğru mu inşa ediyoruz? / Doğru ürünü mü inşa ediyoruz? | 1 |
| Inspection / Review / Walkthrough / Desk-check | Statik inceleme türleri | 1 |
| V-modeli | Her geliştirme aşamasının karşısına bir test seviyesi koyan model | 1 |
| Error / Defect / Failure | İnsan yanılgısı / koddaki kusur / çalışırken görülen arıza | 2 |
| Severity / Priority | Hatanın önemi / aciliyeti | 2 |
| Hata yoğunluğu | Hata sayısı / KLOC | 2 |
| Kök neden analizi | Belirtiyi değil, asıl nedeni bulmak | 2 |
| Regresyon | Değişiklikten sonra eskiden çalışan bir şeyin bozulması | 2 |
| Stub / Driver | Alt modülün yerine geçen sahte kod / üst modülün yerine geçen çağırıcı | 3 |
| Alfa / Beta testi | Geliştirici ortamında / kullanıcının ortamında kabul testi | 3 |
| Test piramidi | Çok birim, az entegrasyon, en az UI testi | 3 |
| p95 | İsteklerin %95'inin altında kaldığı süre | 3 |
| Code smell | "Burada sorun olabilir" işareti | 4 |
| CC (McCabe) | Bağımsız yol sayısı, M = E − N + 2P | 4 |
| MI | Bakım kolaylığı puanı | 4 |
| AST | Soyut sözdizimi ağacı; statik analizin üzerinde çalıştığı yapı | 4 |
| Quality gate | Eşiği aşan değişikliği durduran otomatik kapı (AIVO'da `check.sh`) | 4 |
| False positive | Aracın yanlış alarmı | 4 |
| ECP / BVA | Denklik sınıfı bölümleme / sınır değer analizi | 6 |
| Karar tablosu | Koşul birleşimlerinden sonuç tablosu | 6 |
| FSM | Sonlu durum makinesi | 6 |
| Tek hata varsayımı | Her testte yalnızca bir girdinin geçersiz olması | 6 |
| Explicit wait | Öğe görünene kadar beklemek (AIVO'da `findBy…`) | 7 |
| Kararlı seçici | Düzene değil kimliğe veya role bağlı öğe seçimi | 7 |
| Statement / Branch / Condition / MC/DC / Path coverage | Beyaz kutu kapsam kriterleri | 8 |
| Assertion | Testin "şu böyle olmalı" dediği satır | 3, 7 |
| Parametrize | Aynı testi farklı girdilerle çoğaltmak | 3, 6 |
| Fixture | Testten önce hazırlanan ortam veya veri | 3 |
| Mock / Fake / Sandbox | Gerçek bağımlılığın yerine geçen sahte sürüm | Ek A |
| FakeClock | Elle ileri alınan sahte saat | Ek A |
| Traceability matrix | Gereksinim → test → sonuç tablosu | Ek A |
| CI | Her push'ta otomatik kontrol (GitHub Actions) | 4 |
| SRS / FR / NFR / BR | Gereksinim belgesi / fonksiyonel / fonksiyonel olmayan gereksinim / iş kuralı | — |
| MT | Tarayıcı kabul testi | 3, 7 |
