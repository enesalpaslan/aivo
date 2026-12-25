<p align="center">
  <img src=".github/assets/banner.png" alt="AIVO: Küçük işletmenin yapay zekâ video ekibi" width="100%">
</p>

<p align="center">
  <a href="https://enesalpaslan.github.io/aivo/"><img src="https://img.shields.io/badge/Canl%C4%B1_sunum-a%C3%A7-4F46E5?style=for-the-badge" alt="Canlı sunumu aç"></a>
  <a href="08_Final_Assessment/Release_Notes.md"><img src="https://img.shields.io/badge/s%C3%BCr%C3%BCm-v2.0.0-FF8A3D?style=for-the-badge" alt="Sürüm v2.0.0"></a>
  <a href="05_Dynamic_Testing/Test_Report_v2.0.md"><img src="https://img.shields.io/badge/otomatik_test-2.802-25C9A0?style=for-the-badge" alt="2.802 otomatik test"></a>
  <img src="https://img.shields.io/badge/durum-tamamland%C4%B1-17143D?style=for-the-badge" alt="Durum: tamamlandı">
</p>

<p align="center">
  <b>AIVO</b>, kafe, fırın, butik ve kuaför gibi küçük işletmeler için kısa dikey videolar hazırlayan bir web uygulamasıdır.<br>
  Fikri bulur, metni yazar, videoyu üretir ve onayınla YouTube Shorts ile Instagram Reels'te zamanında paylaşır.
</p>

> **Proje durumu:** AIVO, Yazılım Doğrulama ve Geçerleme dersi (2026–2027 Güz) için geliştirildi ve **tamamlandı**. Aktif olarak geliştirilmiyor. Kod, deneme modunda API anahtarı olmadan çalışır.

## AIVO'nun ürettiği bir video

<table>
  <tr>
    <td width="290" align="center">
      <img src=".github/assets/ornek-video.gif" alt="AIVO'nun Ada Fırın için ürettiği poğaça videosundan bölümler" width="270">
    </td>
    <td valign="top">
      <h3>Esnaf tek cümle yazdı:</h3>
      <p><i>“Sabah fırından yeni çıkan sıcacık peynirli poğaça”</i></p>
      <p>Gerisini AIVO yaptı:</p>
      <ul>
        <li><b>4 sahnelik</b> Türkçe metin</li>
        <li>Hareketli açılış klibi ve sahne görselleri</li>
        <li>Türkçe seslendirme ve altyazı</li>
        <li>Markanın kapanış çağrısı</li>
      </ul>
      <p><b>32 saniye · 1080×1920 · 0,64 $</b></p>
      <p>Soldaki görüntü, videodan kısaltılmış sessiz bir önizlemedir. Ada Fırın, tanıtım için kurgulanmış bir işletmedir.</p>
    </td>
  </tr>
</table>

## Nasıl çalışır?

```mermaid
flowchart LR
    A[Markanı tanıt] --> B[Fikir seç]
    B --> C[Metni gözden geçir]
    C --> D[Videoyu oluştur]
    D --> E[Onayla]
    E --> F[Zamanında paylaş]
```

Her işin arkasında ayrı bir modül var. Bunları dokuz kişilik bir ekip gibi düşünebilirsin: dördü yapay zekâ kullanır, beşi kurallarla çalışan otomasyondur.

<p align="center">
  <img src=".github/assets/ekip.png" alt="AIVO ekibi. Yapay zekâ: Trend Avcısı, Senarist, Görüntü Yönetmeni, Seslendirmen. Otomasyon: Marka Hafızası, Bütçe Bekçisi, Kurgucu, Yayıncı, Planlayıcı." width="100%">
</p>

## Öne çıkanlar

| Özellik | Ne sağlar? |
|---|---|
| **Markaya özel** | İşletme bilgileri bir kez girilir. Metinler bu dile uyar, yasaklı kelimeler kullanılmaz. |
| **Trendlerden fikir** | YouTube'da ilgi gören kısa videoları inceler, markaya uyarlanmış fikirler çıkarır. |
| **Bütçe sınırı** | Maliyet üretimden önce hesaplanır. Video başına sınır varsayılan olarak 1 $'dır. |
| **Son söz işletmede** | Onay istenen planlarda, onaylanmayan video paylaşılmaz. |
| **Otomatik plan** | “Her cuma 18:00” gibi bir plan kurulur, video bir gün önceden hazırlanır. |
| **Hataya dayanıklı** | Paylaşım geçici bir sorunla başarısız olursa 1, 5 ve 15 dakika sonra yeniden denenir. |

## Ekranlar

<table>
  <tr>
    <td width="50%"><img src=".github/assets/ekran-markam.png" alt="Markam ekranı"><p align="center"><b>Markam</b><br>İşletmeyi bir kez tanıt</p></td>
    <td width="50%"><img src=".github/assets/ekran-fikirler.png" alt="Fikirler ekranı"><p align="center"><b>Fikirler</b><br>Trendlerden çıkan hazır fikirler</p></td>
  </tr>
  <tr>
    <td width="50%"><img src=".github/assets/ekran-video.png" alt="Video ekranı"><p align="center"><b>Videolarım</b><br>İzle, indir, paylaşım yazısını düzenle</p></td>
    <td width="50%"><img src=".github/assets/ekran-plan.png" alt="Otomatik planlar ekranı"><p align="center"><b>Otomatik planlar</b><br>Günü ve saati bir kez seç</p></td>
  </tr>
</table>

## Kalite

Bu bir doğrulama ve geçerleme projesi, yani testler en az uygulama kadar önemli. Sayılar `v2.0.0` sürümüne aittir.

| Backend testi | Arayüz testi | Backend satır kapsamı | Backend dal kapsamı |
|:---:|:---:|:---:|:---:|
| **2.456** | **346** | **%99,4** | **%97,0** |

Otomatik testlerin yanında 21 kullanım senaryosu gerçek tarayıcıda denendi. Hazırlanan iki video YouTube ve Instagram'da gerçekten yayınlandı.

**Bilinen eksikler:** Gerçek katılımcılarla kullanılabilirlik testi ve gerçek servislerle geniş çaplı performans ölçümü yapılmadı.

Testlerin nasıl yapıldığını [Test Rehberi](02_Test_Planning/Test_Rehberi.md) örneklerle anlatır.

## Teknolojiler

| Katman | Kullanılanlar |
|---|---|
| **Backend** | Python 3.12, FastAPI, SQLAlchemy, SQLite |
| **Arayüz** | React, TypeScript, Vite |
| **Yapay zekâ** | Google Gemini (metin, ses, video analizi, görsel ve klip) |
| **Video** | FFmpeg |
| **Yayın** | YouTube ve Instagram API'leri |
| **Test ve kalite** | pytest, Vitest, Testing Library, coverage.py, Locust, ruff, mypy, bandit, radon |

## Kendi bilgisayarında dene

Deneme modu ücretsizdir. Yapay zekâ ve sosyal medya servislerinin yerine örnek içerik üreten taklitleri kullanır, gerçek paylaşım yapmaz.

<details>
<summary><b>macOS ve Linux</b></summary>

<br>

Gerekenler: [Node.js](https://nodejs.org) 20 veya üstü, [FFmpeg](https://ffmpeg.org) ve [uv](https://docs.astral.sh/uv/). macOS'ta Homebrew ile kurulum:

```bash
brew install node ffmpeg uv
```

Depoyu indir, bağımlılıkları kur ve ayar dosyasını oluştur:

```bash
git clone https://github.com/enesalpaslan/aivo.git && cd aivo
(cd 03_Application/backend && uv sync) && (cd 03_Application/frontend && npm ci)
cp .env.example .env
```

`.env` içindeki `SECRET_KEY` ve `ENCRYPTION_KEY` için dosyada yazan komutlarla yeni değerler üret. Sonra demo hesapları oluşturup uygulamayı başlat:

```bash
(cd 03_Application/backend && uv run alembic upgrade head && uv run python ../../tools/seed_demo.py)
tools/dev.sh
```

Linux'ta ayrıca `fonts-dejavu-core` paketi gerekir.

</details>

<details>
<summary><b>Windows</b></summary>

<br>

PowerShell'de araçları kur, ardından PowerShell'i kapatıp yeniden aç:

```powershell
winget install Git.Git OpenJS.NodeJS.LTS Gyan.FFmpeg astral-sh.uv
```

Depoyu indirip başlat. Betik ilk açılışta ayarları, veritabanını ve demo hesapları kendisi hazırlar:

```powershell
git clone https://github.com/enesalpaslan/aivo.git; cd aivo
powershell -ExecutionPolicy Bypass -File tools\dev.ps1
```

</details>

Uygulama **http://localhost:5173** adresinde açılır. Demo hesap bilgileri [`.env.example`](.env.example) dosyasındaki `DEMO_*` satırlarındadır. Gerçek servislere bağlanmak için kendi anahtarların gerekir, adımlar [Platform Kurulumu](06_Validation/Platform_Setup.md) belgesinde.

Tüm otomatik kontrolleri çalıştırmak için:

```bash
tools/check.sh
```

## Depo rehberi

| Klasör | İçerik |
|---|---|
| [`01_Requirements`](01_Requirements) | Gereksinimler, kullanıcı hikâyeleri, kullanım senaryoları |
| [`02_Test_Planning`](02_Test_Planning) | Test planı, test rehberi, izlenebilirlik |
| [`03_Application`](03_Application) | Uygulama kodu, [mimari](03_Application/ARCHITECTURE.md) ve [kararlar](03_Application/DECISIONS.md) |
| [`04_Static_Verification`](04_Static_Verification) | Kod inceleme ve statik analiz raporları |
| [`05_Dynamic_Testing`](05_Dynamic_Testing) | Test, kapsam ve performans raporları |
| [`06_Validation`](06_Validation) | Kabul testleri ve kanıtları |
| [`07_Defect_Management`](07_Defect_Management) | Hata kaydı ve değişiklik talepleri |
| [`08_Final_Assessment`](08_Final_Assessment) | Final raporu, sürüm notları, sunum |

<details>
<summary><b>Ders teslim belgeleri</b></summary>

<br>

| Yönerge | Belge |
|---|---|
| §2 Gereksinimler | [`01_Requirements`](01_Requirements) |
| §3 Test planı ve tasarımı | [Test Planı](02_Test_Planning/Software_Test_Plan.pdf) · [Risk Analizi](02_Test_Planning/Risk_Analysis.xlsx) · [Test Senaryoları](02_Test_Planning/Test_Cases.xlsx) · [İzlenebilirlik Matrisi](02_Test_Planning/Traceability_Matrix.xlsx) · [Test Verisi](02_Test_Planning/Test_Data) |
| §4 Statik doğrulama | [Kod İnceleme](04_Static_Verification/Code_Review_Report.pdf) · [Statik Analiz](04_Static_Verification/Static_Analysis_Report.pdf) |
| §5 Dinamik testler ve CI | [Birim](05_Dynamic_Testing/Unit_Test_Report.pdf) · [Entegrasyon](05_Dynamic_Testing/Integration_Test_Report.pdf) · [Sistem](05_Dynamic_Testing/System_Test_Report.pdf) · [CI](05_Dynamic_Testing/CI_Report.pdf) · [Kapsam](05_Dynamic_Testing/Coverage_Report) |
| §6.1 Kabul testi | [UAT Raporu](06_Validation/UAT_Report.pdf) · [UAT Kılavuzu](06_Validation/UAT_Guide.pdf) · [Kullanılabilirlik](06_Validation/Usability_Test.pdf) |
| §6.2–6.3 Hata ve değişiklik | [Hata Raporu](07_Defect_Management/Bug_Report.xlsx) · [Değişiklik Talebi](07_Defect_Management/Change_Request.pdf) · [Regresyon](07_Defect_Management/Regression_Test_Report.pdf) · [Hata Kaydı](07_Defect_Management/Defect_Log.md) |
| §7–8 Sonuç | [Kalite Metrikleri](08_Final_Assessment/Quality_Metrics_Report.pdf) · [V&V Özeti](08_Final_Assessment/VV_Summary_Report.pdf) · [Bireysel Katkılar](08_Final_Assessment/Individual_Contributions.pdf) · [Yapay Zekâ Kullanım Beyanı](08_Final_Assessment/AI_Usage_Declaration.pdf) |

Sürümler: `v1.0`, `v1.1` (ilk ders teslimi), `v1.2.0`, `v2.0.0` (son sürüm).

</details>

## Ekip

**Malik Enes Alpaslan** ([@enesalpaslan](https://github.com/enesalpaslan)) ve **Yiğit Kaplan** ([@tigergetir](https://github.com/tigergetir))

Geliştirme ve test sürecinde Claude Code kullanıldı. Ayrıntılar [Yapay Zekâ Kullanım Beyanı](08_Final_Assessment/AI_Usage_Declaration.md)'nda.
