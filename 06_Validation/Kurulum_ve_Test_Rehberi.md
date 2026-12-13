# AIVO — Kurulum ve Test Rehberi (projeyi ilk kez açanlar için)

Bu rehber, projeyi hiç bilmeyen birinin **projeyi bilgisayarına indirmesini, çalıştırmasını ve kullanılabilirlik testini yürütmesini** adım adım anlatır. Teknik bilgi gerekmez; komutları kopyalayıp terminale yapıştırman yeterli.

> **Süre:** Kurulum ilk seferde 15–30 dakika. Kullanılabilirlik testi katılımcı başına 15–20 dakika.

---

## 1. AIVO nedir? (2 dakikada)

AIVO, küçük işletmelerin (kafe, butik, kuaför…) sosyal medya için **kısa dikey videolar** üretmesini sağlayan bir web uygulaması. Kullanıcı:

1. Kayıt olur ve işletmesini tanıtan bir **marka profili** doldurur (işletme adı, hedef kitle, üslup…).
2. Bir **video projesi** açar; yapay zekâ videonun **senaryosunu** yazar; uygulama videoyu üretir.
3. İsterse bir **içerik serisi** kurar: "Her Salı ve Cuma 18:00'de video paylaş" gibi. Konuları sıraya koyar, sistem videoları kendisi üretir.
4. Videolar YouTube Shorts, TikTok, Instagram Reels'e zamanlanmış olarak paylaşılır.

**Önemli:** Bu sürümde yapay zekâ, ses, görsel ve sosyal medya bağlantıları **sahte (deneme)** servislerdir. Gerçek bir hesaba bağlanmaz, para harcamaz. Bu yüzden:
- Yapay zekânın yazdığı senaryo metinleri **anlamsız kelimelerden** oluşabilir. Bu beklenen bir durum, hata değil.
- Videolar renkli ekranlar ve altyazılardan oluşur; ses yoktur.
- "Instagram bağla" dediğinde gerçek Instagram değil, uygulamanın kendi deneme sayfası açılır.

---

## 2. Gerekli programları kur (bir kerelik)

### macOS

1. **Terminal**'i aç (Spotlight: `⌘ + Boşluk` → "Terminal" yaz → Enter).
2. **Homebrew** yoksa kur. Bu komut Mac şifreni ister; yazarken ekranda görünmez, normaldir:
   ```bash
   /bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
   ```
   Kurulum bitince ekranda "Next steps" altında iki komut yazar; onları da çalıştır. Genelde şunlardır:
   ```bash
   echo 'eval "$(/opt/homebrew/bin/brew shellenv)"' >> ~/.zprofile && eval "$(/opt/homebrew/bin/brew shellenv)"
   ```
3. Gerekli araçları kur:
   ```bash
   brew install git node ffmpeg uv
   ```
4. Kontrol et; her satır bir sürüm numarası yazmalı:
   ```bash
   git --version && node --version && ffmpeg -version | head -1 && uv --version
   ```

### Windows

Windows'ta **sanal makine, WSL veya Git Bash gerekmez.** Her şey PowerShell'de yapılır ve uygulama Windows'taki tarayıcında (Edge, Chrome) açılır.

1. Başlat menüsünden **PowerShell**'i aç (yönetici olması gerekmez).
2. Araçları kur. Her biri için "kabul ediyor musun" sorulursa `Y` yaz:
   ```powershell
   winget install Git.Git OpenJS.NodeJS.LTS Gyan.FFmpeg astral-sh.uv
   ```
3. PowerShell'i **kapatıp yeniden aç** (yeni programların görünmesi için şart).
4. Kontrol et; her satır bir sürüm numarası yazmalı:
   ```powershell
   git --version; node --version; ffmpeg -version | Select-Object -First 1; uv --version
   ```
5. Projeyi indirip başlatmak için **3. bölümü atla, şu üç komut yeterli** (4. ve 5. bölümdeki adımları betik kendisi yapar):
   ```powershell
   cd $HOME\Desktop
   git clone https://github.com/enesalpaslan/aivo.git; cd aivo
   powershell -ExecutionPolicy Bypass -File tools\dev.ps1
   ```
   İlk seferde birkaç dakika sürer: `.env` dosyasını gizli anahtarlarla oluşturur, bağımlılıkları kurar, veritabanını ve demo hesapları hazırlar. `AIVO çalışıyor → http://localhost:5173` yazısını görünce tarayıcıda o adresi aç. Kapatmak için `Ctrl + C`. Sonraki seferlerde yalnızca `cd $HOME\Desktop\aivo` ve son komut yeterli.

> İstersen eskisi gibi WSL (Ubuntu) içinde macOS adımlarıyla da kurabilirsin; artık zorunlu değil.

---

## 3. Projeyi indir

### İlk kez indiriyorsan

```bash
cd ~/Desktop
git clone https://github.com/enesalpaslan/aivo.git
cd aivo
```

### Daha önce indirdiysen (son hâli çek)

```bash
cd ~/Desktop/aivo        # projenin bulunduğu klasör
git pull
```

> `git pull` "değişikliklerin var" diye hata verirse ve o değişiklikler önemli değilse ekip arkadaşına sor; kendiliğinden silme.

---

## 4. Ayar dosyasını hazırla (bir kerelik)

Uygulama gizli anahtarlarını `.env` adlı bir dosyadan okur. Bu dosya kimseyle paylaşılmaz ve GitHub'a **asla** yüklenmez.

**Adım 1 — Örnek dosyadan kopyala:**

```bash
cp .env.example .env
```

**Adım 2 — İki gizli anahtar üret ve dosyaya yaz.** Aşağıdaki komutun tamamını (ilk satırdan son `EOF` satırına kadar) tek seferde kopyalayıp yapıştır:

```bash
python3 - <<'EOF'
import secrets, base64, re, pathlib
p = pathlib.Path(".env"); s = p.read_text()
s = re.sub(r"^SECRET_KEY=.*$", "SECRET_KEY=" + secrets.token_urlsafe(48), s, flags=re.M)
s = re.sub(r"^ENCRYPTION_KEY=.*$", "ENCRYPTION_KEY=" + base64.b64encode(secrets.token_bytes(32)).decode(), s, flags=re.M)
p.write_text(s); print(".env hazır")
EOF
```

Ekranda `.env hazır` yazmalı.

---

## 5. Uygulamayı çalıştır

1. İlk çalıştırmada bağımlılıkları kur:
   ```bash
   (cd 03_Application/backend && uv sync) && (cd 03_Application/frontend && npm ci)
   ```
2. Demo hesapları oluştur (yönetici ve örnek işletme):
   ```bash
   (cd 03_Application/backend && uv run alembic upgrade head && uv run python ../../tools/seed_demo.py)
   ```
3. Uygulamayı başlat:
   ```bash
   tools/dev.sh
   ```
   Ekranda şunu görünce hazırdır:
   ```
   AIVO çalışıyor →  http://localhost:5173
   ```
4. Tarayıcıda (Chrome, Safari, Edge) **http://localhost:5173** adresini aç. Giriş ekranı gelmelidir.
5. **Kapatmak için** terminalde `Ctrl + C`.

Bu terminal penceresi uygulama çalıştığı sürece açık kalmalı. Başka komut yazman gerekirse yeni bir terminal penceresi aç.

### Demo hesaplar (kendi denemen için)

| Hesap | E-posta | Parola |
|---|---|---|
| Örnek işletme | `elif@kahveci.test` | `DemoKahve2026` |
| Yönetici | `admin@aivo.test` | `DemoAdmin2026` |

Bunlar yalnızca bu bilgisayarda çalışan deneme hesaplarıdır; gerçek değildir.

### Kendin bir tur dene (önerilir, ~15 dk)

Katılımcılarla teste başlamadan önce uygulamayı kendin bir kez dene. Nerede takılınabileceğini görürsün:
1. Yeni bir e-postayla (ör. `deneme@kafe.test`) kayıt ol → marka profilini doldur.
2. **Projeler → Yeni proje** → konu yaz → **Senaryo üret** → **Videoyu oluştur** → birkaç saniye bekle, video gelir.
3. **Sosyal hesaplar → Instagram Reels bağla** → açılan sayfada **İzin ver**.
4. **Seriler → Yeni seri** → formu doldur → 3 konu ekle (**Konu ekle** düğmesiyle) → **Aktifleştir**.

---

## 6. Kullanılabilirlik testi (asıl görev)

### 6.1. Bu test ne?

Uygulamayı **hiç görmemiş** kişilerin onu **kimseden yardım almadan** kullanabildiğini ölçeriz. Katılımcılara üç görev veririz, süresini tutar ve nerede zorlandıklarını not ederiz. Proje gereksinimlerinden biri (NFR-07) bu testle doğrulanıyor.

Tüm formlar ve görev kartları şu dosyada: **`06_Validation/Usability_Test.md`**. Bu bölüm onu nasıl kullanacağını sade şekilde anlatır.

### 6.2. Kimlerle?

- **En az 3 kişi**, mümkünse 5.
- Proje ekibinde olmayan ve AIVO'yu **daha önce hiç görmemiş** kişiler: arkadaş, aile, başka bölümden öğrenci. Küçük bir işletmede çalışan biri ya da sosyal medya hesabı yöneten biri en iyisi.
- Katılımcıların adını, telefonunu, e-postasını **yazma**. Onlara sadece **K1, K2, K3** gibi kod ver.

### 6.3. Hazırlık (her katılımcıdan önce)

1. Uygulama çalışıyor olsun (`tools/dev.sh`), tarayıcıda `http://localhost:5173` açık olsun.
2. Sağ üstten **Çıkış** yap; ekranda giriş sayfası görünsün.
3. Yanında şunlar olsun:
   - **Kronometre** (telefon yeterli).
   - **Gözlem formu:** `Usability_Test.md` 7. bölüm. Yazdır ya da bir deftere aynı tabloyu çiz.
   - **Görev kartları:** `Usability_Test.md` 6. bölüm. G1, G2, G3'ü ayrı kâğıtlara yazdır.
4. Katılımcıya hangi kodla kayıt olacağını söyle: K1 → `k1@kafe.test`, K2 → `k2@kafe.test`… (aynı e-posta iki kez kullanılamaz).

### 6.4. Oturum adım adım

1. **Karşıla ve şunu oku** (kelimesi kelimesine olmasa da olur):
   > "Yeni bir web uygulamasını deniyoruz. Sizi değil uygulamayı test ediyoruz, yanlış yapacağınız bir şey yok. Size üç görev kartı vereceğim. Her görevi kendiniz yapmaya çalışın ve aklınızdan geçenleri sesli söyleyin. Takılırsanız sorabilirsiniz ama önce biraz denemenizi rica ediyorum. Görev bitince 'bitti' deyin. Kartlardaki bilgiler hayalî; kendi bilgilerinizi girmeyin."
2. **G1 kartını ver.** Katılımcı kartı okuyup "başladım" deyince kronometreyi başlat.
3. **İzle, karışma.** Nereye tıkladığını, nerede duraksadığını, ne söylediğini forma not et.
4. Katılımcı "bitti" deyince ya da kartta yazan bitiş anı geldiğinde kronometreyi durdur ve süreyi yaz.
5. **G2 kartıyla** aynısını yap.
6. **G3'ten önce** (süre tutma): katılımcıya şunu söyle ve yaptır:
   > "Şimdi üst menüden **Sosyal hesaplar**'a girip **Instagram Reels bağla**'ya basın, açılan sayfada **İzin ver** deyin."

   Bu adım test edilmiyor; seri kurmak için bağlı bir hesap gerekli olduğu için yapılıyor.
7. **G3 kartını ver** ve aynı şekilde süre tut.
8. **Son sorular:** formdaki 1–5 puanlı soruları ve üç açık soruyu sor (en çok neyi beğendi, nerede zorlandı, neyi değiştirirdi).
9. Teşekkür et.

### 6.5. Görevler ne zaman başlar ve biter?

| Görev | Ne yapıyor | Süre ne zaman **durur** |
|---|---|---|
| **G1** | Kayıt olur ve marka profilini doldurur | Ekranda **"Marka profili kaydedildi."** yazısı çıkınca |
| **G2** | Proje açar, senaryo ürettirir, videoyu başlatır | **"Videoyu oluştur"** düğmesine basınca (videonun bitmesini bekleme) |
| **G3** | Seri kurar, 3 konu ekler, aktifleştirir | Seri durumu **"Aktif"** görününce |

### 6.6. Yardım kuralı (çok önemli)

- Katılımcı **1 dakika** boyunca ilerleyemezse ya da açıkça yardım isterse **en küçük ipucunu** ver. Örneğin "Üst menüye bakabilirsiniz" de. "Şu düğmeye basın" deme.
- Verdiğin her ipucu **1 yardım** sayılır; forma yaz.
- **10 dakikayı** aşan ya da katılımcının bıraktığı görev "tamamlanamadı" sayılır. Bu durumda görevi bitirmesine yardım edip bir sonrakine geç.

### 6.7. Forma ne yazılır? (her görev için)

| Alan | Örnek |
|---|---|
| Süre | 3 dk 40 sn → **220** sn |
| Durum | **Yardımsız** / **Yardımla** / **Tamamlanamadı** |
| Yardım sayısı | 1 |
| Hata sayısı | 2 (yanlış sayfaya gidip döndü; formda kısa konu yazınca uyarı aldı) |
| Gözlem | "Gün seçimini bulamadı, kaydırınca gördü" |

**"Hata" ne demek?** Hedefe götürmeyen her hareket: yanlış menüye girip geri dönmek, kırmızı uyarı mesajı almak, yanlış düğmeye basmak. Uygulama **çöker** ya da garip bir mesaj verirse bunu ayrıca "**sistem sorunu**" olarak yaz; mümkünse ekran görüntüsü al.

### 6.8. Bilmen gereken normal durumlar (hata sayılmaz)

- Senaryo metinleri anlamsız kelimelerden oluşuyor → **normal** (yapay zekâ deneme servisi).
- Video sessiz → **normal**.
- "Instagram bağla"da gerçek Instagram açılmıyor → **normal** (deneme sayfası).
- Konu yazma kutusunda **Enter** yeni satır açıyor, konuyu eklemiyor → **normal**; konu **"Konu ekle"** düğmesiyle eklenir. Katılımcı burada takılırsa bunu gözlem olarak yaz (bu değerli bir bulgu).

### 6.9. Test geçti mi?

Bütün katılımcılar bitince:

| Ölçüt | Hesap | Hedef |
|---|---|---|
| **Yardımsız tamamlama oranı** | (yardımsız biten görev sayısı) ÷ (katılımcı sayısı × 3) | **En az %80** (3 kişide 9 görevin en az 8'i) |
| **G1 + G2 süresi** | Her katılımcının G1 ve G2 sürelerini topla; bu toplamları küçükten büyüğe sırala; **ortadaki** değeri al | **7 dakikayı (420 sn) geçmemeli** |

Örnek: G1+G2 toplamları 300, 380 ve 560 sn ise ortadaki 380 sn'dir → hedef tutuyor.

Hesaplamayı yapmasan da olur; sonuçları göndermen yeterli (aşağıda).

---

## 7. Sonuçları nasıl gönderirim?

İki yoldan biri:

**A) Ekibe mesajla gönder** (en kolayı). Her katılımcı için şu biçimde yaz:

```text
K1: G1 220 sn yardımsız 0 hata · G2 170 sn yardımsız 1 hata · G3 250 sn 1 yardım 2 hata
    Gözlem: seri formunda gün seçimini zor buldu
    Puanlar: G1=5, G2=4, G3=3, kullanır mı=4
    Beğendi: video çok hızlı geldi · Zorlandı: konu ekleme · Değiştirirdi: menü isimleri
```

**B) Dosyaya yaz ve GitHub'a gönder** (git kullanabiliyorsan):
1. `06_Validation/Usability_Test.md` dosyasındaki **8. bölüm sonuç tablosunu** doldur.
2. Kaydet ve gönder:
   ```bash
   git pull
   git add 06_Validation/Usability_Test.md
   git commit -m "test: T17.5 kullanılabilirlik testi sonuçları"
   git push
   ```

Hesaplama, raporlara aktarma ve gereksinimin kapatılması ekip tarafında (Claude ile) yapılır.

---

## 8. Sorun çıkarsa

| Belirti | Çözüm |
|---|---|
| `tools/dev.sh` → "Port 8000 (veya 5173) kullanımda" | Önceki çalıştırma kapanmamış. O terminalde `Ctrl + C`; bulamazsan bilgisayarı yeniden başlat. |
| `tools/dev.sh` → `SECRET_KEY` / `ENCRYPTION_KEY` hatası | 4. bölümdeki anahtar komutunu tekrar çalıştır. |
| `command not found: uv` (veya `node`, `ffmpeg`) | 2. bölümdeki kurulumu tekrar yap; terminali kapatıp aç. |
| `Permission denied: tools/dev.sh` | `chmod +x tools/*.sh` yaz, tekrar dene. |
| Windows: "betik çalıştırma bu sistemde devre dışı" | Komutu `powershell -ExecutionPolicy Bypass -File tools\dev.ps1` olarak tam yaz. |
| Windows: `'uv' bulunamadı` (veya `node`, `ffmpeg`) | 2. bölüm Windows adımlarını yap; PowerShell'i kapatıp yeniden aç. |
| Windows: demo hesapları sıfırlamak | `cd 03_Application\backend; uv run python ..\..\tools\seed_demo.py` |
| `$'\r': command not found` (WSL / Git Bash) | Eski bir kopya. Projeyi yeniden `git clone` ile indir (bu hata 13.12.2026'dan sonraki kopyalarda yoktur, D-007). |
| Tarayıcıda sayfa açılmıyor | Terminalde "AIVO çalışıyor" yazısını gördün mü? Adresi `http://localhost:5173` olarak tam yaz. |
| Demo hesapla giriş olmuyor | 5. bölüm 2. adımı (demo hesapları oluştur) çalıştır. |
| Video "üretilemedi" diyor | `ffmpeg -version` çalışıyor mu kontrol et; çalışmıyorsa 2. bölümden ffmpeg'i kur. |
| Başka bir şey | Terminalde görünen son 20 satırın ekran görüntüsünü al ve ekibe gönder. |

---

## 9. Kısa özet

```text
1. Programları kur (2. bölüm)        → bir kerelik
2. git clone / git pull               → projeyi al
3. cp .env.example .env + anahtarlar  → bir kerelik
4. uv sync / npm ci / seed_demo.py     → ilk seferde
5. tools/dev.sh → http://localhost:5173
   (Windows: 2–5 yerine powershell -ExecutionPolicy Bypass -File tools\dev.ps1)
6. Kendin bir tur dene
7. 3–5 katılımcıyla G1, G2, G3 (süre + yardım + hata)
8. Sonuçları ekibe gönder
```
