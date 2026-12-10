# AIVO — Karar Kaydı

SRS'te açıkça yazmayan veya geliştirici ekibe bırakılmış her karar buraya eklenir. Biçim: ID, tarih, karar, gerekçe, etkilediği yerler. Kararlar silinmez; değişirse yeni kayıt eklenir ve eskisi "Yerine geçen: K-xx" ile işaretlenir.

| ID | Tarih | Karar | Gerekçe | Etki |
|---|---|---|---|---|
| K-01 | 10.12.2026 | Teknoloji yığını: Python 3.12 + FastAPI + SQLAlchemy 2 + Alembic + SQLite; React + Vite + TypeScript; pytest / Vitest. | Vision K4 seçimi ekibe bırakıyor. Python'da mock, test, coverage ve karmaşıklık araçları olgun; FFmpeg ve Pillow ile kolay entegrasyon. | Tüm kod |
| K-02 | 10.12.2026 | v1.0'da tüm dış servisler mock/sandbox; video birleştirme gerçek FFmpeg. Ücretli API gerekmez. | SRS C-01, 2.6, 6.3 ve Vision A2, R-01, X4 mock'ları zorunlu, gerçek servisleri isteğe bağlı tutuyor. | Faz 4 |
| K-03 | 10.12.2026 | Gerçek LLM desteği v1.1 değişiklik talebi (CR-01): işletme kullanıcısı kendi API anahtarını girer; anahtar varsa metin üretimi (senaryo, açıklama, konu önerisi) gerçek LLM ile, yoksa mock ile. Anahtar AES-GCM şifreli, maskeli gösterilir. LLM hatasında sessizce mock'a düşülmez (`AI_SERVICE_UNAVAILABLE`). Testler ve UAT her zaman mock. | Kullanıcı gerçek LLM seçeneği istiyor ama ücretli servise bağımlı olmak istemiyor. Vision §11, v1.1'de en az bir değişiklik talebi istiyor. | Faz 4 fabrika tasarımı, Faz 18 |
| K-04 | 10.12.2026 | Ayrı mesaj kuyruğu (Redis/Celery) yok; arka plan işleri DB'deki `jobs` tablosu + aynı süreçte worker/zamanlayıcı thread'i. | Tek makine kısıtı (SRS 2.4), kurulum kolaylığı, yeniden başlatmada iş kaybı olmaması (NFR-06). | Faz 1, 6, 10, 12 |
| K-05 | 10.12.2026 | Oturum belirteci JWT değil, opak rastgele belirteç (DB'de SHA-256 özeti, 60 dk). | Çıkışta ve askıya almada sunucu tarafı geçersiz kılma (FR-02e, FR-14b) doğrudan sağlanır. | Faz 2 |
| K-06 | 10.12.2026 | Video motoru olarak HyperFrames değil, doğrudan FFmpeg. | SRS 6.3 VideoComposer için gerçek FFmpeg diyor; HyperFrames'in önerilme gerekçesi (logo/renk/font) Vision X12 ile kapsam dışı. | Faz 4 |
| K-07 | 10.12.2026 | `main` dalında çalışılır; her görev sonunda Claude commit + push yapar. Force push ve geçmiş yeniden yazma yasak. Ekip üyeleri görev sahiplenme (`👤`) ile çakışmayı önler. | Geliştirme Claude Code ile, iki kişi tarafından yürütülüyor; dal/PR yükü yerine sık ve küçük commit. | Tüm süreç |
| K-08 | 10.12.2026 | Frontend lint aracı ESLint değil **oxlint** (Vite şablonunun varsayılanı); biçim için Prettier. | Kurulumla birlikte gelir, çok hızlı, React kancası kurallarını içerir; ayrı ESLint yapılandırması gereksiz yük. | T0.4, check.sh |
