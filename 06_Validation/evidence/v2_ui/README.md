# T21.9 — Arayüz öz denetimi kanıtları (21.12.2026, Claude, yerleşik tarayıcı, Windows)

Uygulama deneme modunda (`ADAPTER_MODE=mock`) açıldı. Yeni bir hesapla (kayıt → Markam → hesap bağlama → yeni video → paylaşım) ve referans verisiyle (`tools/seed_reference.py`, dolu listeler) tüm işletme ekranları ve yönetici ekranı 375 px ve 1440 px'te gezildi. Her ekranda otomatik kontrol: yatay taşma yok, ham durum/hata kodu ve teknik kelime (render, slot, CTA, hashtag, token, sandbox…) yok, konsol hatası yok (iframe ile 8 ekran × 2 genişlik, iki hesapla).

| Bulunan kusur | Düzeltme | Kanıt |
|---|---|---|
| Deneme modu "Yapay zekâ yazsın" metni anlamsız kelime dizisi | Okunur cümle havuzu, konu ile açılış, kapanış çağrısıyla bitiş (K-95) | 12 (önce), 13 (sonra), 30 (video karesi) |
| Deneme izin sayfası telefonda küçücük, "sandbox/sahte" kelimeleri | Mobil uyumlu, sade Türkçe sayfa | 08 (önce), 09 (sonra) |
| Hesap bağlama düğmesi "YouTube Shorts bağla", not "deneme (sandbox)" | "YouTube hesabını bağla", "deneme hesabı" | 10 |
| Tek hesap varken paylaşım formunda "Hesap seç" boş | Tek uygun hesap seçili, yazısı dolu | 15 |
| Tarihler "22.12.2026 18:00" | "22 Aralık 2026 Salı, 18:00" | 16, 18, 23 |
| Ana sayfada "Video hakkın" bağlantısı başlığın altına kayıyor; yaklaşan paylaşımlar kartı çok uzun | Başlık esnekliği, en fazla 3 yaklaşan paylaşım | 17/19 (önce), 18/20 (sonra) |
| Paylaşım ayrıntısında "Denemeler 0 / 4" | "Henüz denenmedi (gerekirse en fazla 4 kez denenir)" | 22 (önce), 23 (sonra) |
| Silinmiş/başkasının kaydında yalnızca hata kutusu | "Videolarıma dön" vb. düğme | 26 |
| Yönetici "Free'ye düşür" | "Ücretsiz pakete geçir" | 29 (önce) |
| Markam özet kutusu dar ekranda "Soldaki alanları…" diyor | "Alanları doldurdukça özetin burada görünecek." | 07 |
| Görsel tanımı alıntısı kelime ortasında kesiliyor ("… kaçırma. H") | Kelime sınırında "…" | — (birim testi) |

Kusursuz bulunanlar: kayıt/giriş, rehber (3 adım, tamamlanınca gizleniyor), boş durumlar (Videolarım, Paylaşımlar, Kontrol bekleyenler, Bildirimler), sayfa bulunamadı, eski adres yönlendirmesi (`/projeler` → `/videolar`), alt menü + "Daha fazla" (375 px), yan menü (1440 px), deneme modu şeridi, video hazırlanıyor/hazır akışı, otomatik plan formu ve ayrıntısı.
