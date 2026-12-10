# Requirements Review Report

<div class="subtitle">AIVO — Sosyal Medya Platformları İçin AI Video Otomasyonu (İşletme sürümü)</div>

<div class="meta" markdown="1">

| Alan | Değer |
|---|---|
| Doküman ID | AIVO-RR |
| Sürüm | 1.1 |
| Tarih | 06.12.2026 |
| İncelenen dokümanlar | Tur 1: SRS v0.1 (`Review_Evidence/SRS_v0.1.pdf`) · Tur 2: SRS v1.1-taslak (`Review_Evidence/SRS_v1.1_taslak.pdf`) |
| Düzeltilmiş dokümanlar | Tur 1: SRS v1.0 (`Review_Evidence/SRS_v1.0.pdf`) · Tur 2: SRS v1.1 (`SRS.pdf`) |
| İnceleme türü | Kontrol listesine dayalı masa başı inceleme ve bulgu değerlendirme toplantısı |
| Katılımcılar | [Öğrenci 1], [Öğrenci 2] |
| Durum | Tamamlandı — SRS v1.1 geliştirmeye esas alınmıştır |

</div>

**Revizyon geçmişi**

| Sürüm | Tarih | Açıklama | Hazırlayan |
|---|---|---|---|
| 1.0 | 05.12.2026 | İnceleme turu 1 raporu | İşveren ekibi |
| 1.1 | 06.12.2026 | İnceleme turu 2 (işletme odaklı yeniden konumlandırma) eklendi: Bölüm 8 | İşveren ekibi |

[TOC]

## 1. Amaç ve kapsam

Bu rapor, AIVO SRS'inin geliştirme başlamadan önce yapılan iki inceleme turunu belgeler. **Tur 1** (Bölüm 2–6) SRS'in ilk taslağını (v0.1), **Tur 2** (Bölüm 8) ürünün KOBİ'lere özel olarak yeniden konumlandırılmasıyla değişen ve eklenen gereksinimleri (v1.1-taslak) kapsar. İnceleme; doğruluk, tamlık, tutarlılık, belirsizlik, test edilebilirlik, uygulanabilirlik ve izlenebilirlik ölçütleriyle yapılmıştır. İncelenen ilk sürüm (v0.1) ve düzeltilmiş sürüm (v1.0) ayrı dosyalar olarak korunmuştur. İncelemeye SRS'in tüm bölümleri (FR-01…FR-14, NFR-01…NFR-09, BR-01…BR-11, karar tablosu, durum diyagramları ve arabirimler) dâhildir. Project Vision, User Stories ve Use Case dokümanları SRS ile tutarlılık açısından referans olarak kullanılmıştır.

## 2. İnceleme süreci

| Adım | Açıklama |
|---|---|
| 1. Hazırlık | SRS v0.1 dondurulup PDF olarak saklandı. Kontrol listesi (Bölüm 3) hazırlandı. |
| 2. Bireysel inceleme | Her üye, diğer üyenin yazdığı bölümleri inceledi (çapraz inceleme): [Öğrenci 2] → FR-01…FR-07, BR-01, BR-02, BR-10, BR-11; [Öğrenci 1] → FR-08…FR-14, NFR'ler, BR-03…BR-09, karar tablosu, arabirimler. Ayrıca her iki üye de bütün dokümanı tutarlılık ve izlenebilirlik açısından taradı. Bireysel inceleme yapay zekâ destekli bir ön incelemeyle desteklendi (bkz. AI_Usage_Declaration). |
| 3. Bulgu kaydı | Her bulgu ID, gereksinim ID, ölçüt, sorun ve öneriyle kaydedildi. |
| 4. Değerlendirme toplantısı | Bulgular birlikte değerlendirildi; her biri için karar (Kabul / Ret / Ertelendi) ve sorumlu belirlendi. |
| 5. Düzeltme | Kabul edilen bulgular SRS v1.0'da düzeltildi. Değişiklikler SRS v1.0 Ek A'da bulgu ID'siyle listelendi. |
| 6. Doğrulama | Her düzeltme, ilgili bulguyu kaydeden üye tarafından v1.0 üzerinde kontrol edilerek kapatıldı. |

**Karar tanımları:** *Kabul* — bulgu geçerli, v1.0'da düzeltildi. *Ret* — bulgu değerlendirildi, değişiklik gerekmedi (gerekçe yazılır). *Ertelendi* — bulgu geçerli ancak v1.0 kapsamı dışında tutuldu (gerekçe ve hedef sürüm yazılır).

## 3. Kontrol listesi ve sonuçlar

Her ölçüt için kontrol edilen maddeler, sonuç ve gerekçe aşağıdadır. Bulgu çıkmayan maddeler de gerekçesiyle kaydedilmiştir.

<div class="wrap" markdown="1">

| Ölçüt | Kontrol edilen madde | Sonuç | Gerekçe / İlgili bulgu |
|---|---|---|---|
| Doğruluk | Gereksinimler Project Vision'daki iş hedefleri ve kapsamla uyumlu mu? | Uygun | Tüm FR'ler Vision 7.1'deki F1–F9 özelliklerinden birine karşılık geliyor; kapsam dışı (X1–X8) bir özelliği tanımlayan gereksinim yok. |
| Doğruluk | Durum diyagramları gereksinim metinleriyle aynı geçişleri mi tanımlıyor? | Bulgu var | RR-13 (FR-07 ↔ Şekil 2). |
| Doğruluk | BR-09 deneme sayısı Şekil 3 ile uyumlu mu? | Uygun | BR-09 "en fazla 3 yeniden deneme" ile Şekil 3 "deneme < 4" aynı toplamı (4 deneme) ifade ediyor; RR-07'de yalnızca ifade netleştirildi. |
| Doğruluk | Gereksinimler güvenilirlik açısından hatalı davranışa izin veriyor mu? | Bulgu var | RR-17 (mükerrer yükleme). |
| Tamlık | Her girdi için geçerli aralık ve geçersiz girdide sistem davranışı tanımlı mı? | Bulgu var | RR-03, RR-04, RR-05, RR-06, RR-12, RR-13. |
| Tamlık | Harici servis hataları ve zaman aşımları tanımlı mı? | Bulgu var | RR-07, RR-12, RR-14. |
| Tamlık | Ara durumlar (RENDERING, PUBLISHING) ve yeniden başlatma davranışı tanımlı mı? | Bulgu var | RR-19. |
| Tamlık | Roller ve yetkiler eksiksiz mi; kapsam dışı öğeler açık mı? | Bulgu var | RR-09, RR-11, RR-18, RR-22. |
| Tamlık | Ders asgari kapsam koşulları sağlanıyor mu? | Uygun | 14 FR / 9 NFR (≥ 8/4), 2 kullanıcı rolü, ≥ 3 etkileşen modül (kimlik, içerik/AI, render, yayın, bildirim), 11 ölçülebilir iş kuralı (≥ 3), kalıcı veri (NFR-06), girdi doğrulama ve hata yönetimi (NFR-05) mevcut. |
| Tutarlılık | Gereksinimler birbiriyle çelişiyor mu? | Bulgu var | RR-15 (FR-09 Should ↔ FR-10 Must bağımlılığı), RR-10 (FR-03 ↔ NFR-04). |
| Tutarlılık | SRS ile Vision başarı ölçütleri aynı değerleri mi kullanıyor? | Bulgu var | RR-01 (NFR-02 ↔ SC-02), RR-02 (NFR-07 ↔ SC-01). |
| Tutarlılık | Terimler tutarlı kullanılıyor mu (ör. "aktif yayın", "yayın metni")? | Bulgu var | RR-06, RR-13: terimler kullanılmış ama tanımlanmamış. Tanımlar 1.3'e eklendi. |
| Belirsizlik | "hızlı", "kolay", "uygun" gibi öznel ifadeler var mı? | Bulgu var | RR-01, RR-02. |
| Belirsizlik | Sınır değerlerin dâhil olup olmadığı ve zaman referansı açık mı? | Bulgu var | RR-03, RR-04, RR-05, RR-08. |
| Test edilebilirlik | Her gereksinim için ölçüm yöntemi ve geçme ölçütü var mı? | Bulgu var | RR-01, RR-02, RR-20. |
| Test edilebilirlik | Harici servislere bağlı davranışlar deterministik test edilebilir mi? | Uygun | C-01 mock/sandbox adaptör kısıtı zaten vardı; v1.0'da hata enjeksiyonu ve deterministik TTS süresi açıkça yazıldı (RR-12, RR-14 ile birlikte). |
| Test edilebilirlik | Beklenen hata kodları ve HTTP yanıtları tek anlamlı mı? | Bulgu var | RR-10, RR-16. |
| Uygulanabilirlik | NFR-02 (60 sn video ≤ 120 sn render) mock adaptör + FFmpeg ile ulaşılabilir mi? | Uygun | Mock TTS/görsel anlık döner; süre büyük ölçüde FFmpeg kodlamasına bağlıdır. 1080×1920, 60 sn statik görsel + ses kodlaması referans donanımda bu süreden belirgin biçimde kısa beklenmektedir. v1.0 testinde ölçülecektir. |
| Uygulanabilirlik | NFR-08 (≤ 2 dk gecikme) 60 sn periyotlu zamanlayıcıyla sağlanabilir mi? | Uygun | En kötü durumda gecikme ≈ 60 sn + işlem süresi; 2 dk sınırı içinde. |
| Uygulanabilirlik | Gerçek platform yayın API'lerine bağımlılık teslim tarihini riske atıyor mu? | Uygun | Vision X4 ile gerçek yayın kapsam dışı; sandbox adaptör kullanılıyor. |
| Uygulanabilirlik | Kapsam 2 kişilik ekip ve takvim için makul mü? | Bulgu var | RR-23 (öneri ertelendi, kapsam büyütülmedi). |
| İzlenebilirlik | Her gereksinimin kaynağı (iş hedefi, user story) belirtilmiş mi? | Bulgu var | RR-21. |
| İzlenebilirlik | Her gereksinim benzersiz ID taşıyor mu? | Uygun | FR-01…FR-14, NFR-01…NFR-09, BR-01…BR-11 benzersiz ve ardışık. |

</div>

<div class="landscape" markdown="1">

## 4. Bulgu kaydı

Bulgu ID'si `RR-xx` biçimindedir. "Sorun" sütunu SRS v0.1'deki durumu, "Düzeltme kanıtı" sütunu SRS v1.0'daki karşılığını gösterir.

<div class="findings" markdown="1">

| Bulgu ID | Gereksinim | Ölçüt | Sorun (v0.1) | Öneri | Bulan | Sorumlu | Karar | Düzeltme kanıtı (v1.0) |
|---|---|---|---|---|---|---|---|---|
| RR-01 | NFR-02 | Belirsizlik, Test edilebilirlik, Tutarlılık | "Render süresi hızlı olmalıdır" ölçülebilir değil; Vision SC-02'deki "≤ 120 sn" hedefiyle tutarsız. | Ölçülebilir hedef: ardışık 10 ölçümün en az 9'unda ≤ 120 sn; ölçüm başlangıç/bitiş noktası tanımlansın. | Öğrenci 1 | Öğrenci 2 | Kabul | NFR-02 açıklama ve ölçüm satırları |
| RR-02 | NFR-07 | Belirsizlik, Tutarlılık | "Kullanıcı arayüzü kolay anlaşılır olmalıdır" öznel; Vision SC-01'deki süre ölçütü SRS'te yok; katılımcı profili tanımsız. | Öznel cümle kaldırılsın; G1+G2 süresinin ortancası ≤ 5 dk eklensin; katılımcılar geliştirici ekip dışından ve ilk kez kullanan kişiler olsun. | Öğrenci 1 | Öğrenci 2 | Kabul | NFR-07 (a), (b); Vision SC-01 ortanca olarak güncellendi |
| RR-03 | BR-03 | Belirsizlik, Tamlık | "Kota her ayın başında sıfırlanır" saat dilimini belirtmiyor; sayılanın proje mi render işi mi olduğu ve başarısız render'ın kotaya sayılıp sayılmadığı belirsiz. Sınır testleri farklı yorumlanabilir. | Europe/Istanbul ayın 1'i 00:00; kullanım = başlatılmış ve başarısız olmamış render işi sayısı; başarısız render düşülmez. | Öğrenci 1 | Öğrenci 2 | Kabul | BR-03; C-04 |
| RR-04 | BR-01, BR-02, BR-05 | Belirsizlik | BR-01'de boşlukların sayılıp sayılmadığı; BR-02'de "…en küçüğü kadar olmalıdır" ifadesinin üst sınır mı eşitlik mi olduğu ve sürenin tamsayı olup olmadığı; BR-05'te "şimdiki zaman"ın referansı ve sınırların dâhil olup olmadığı belirsiz. | Kırpma kuralı, "≤" gösterimi, tamsayı saniye, sunucu zamanı ve "sınırlar dâhil" genel kuralı eklensin. | Öğrenci 2 | Öğrenci 1 | Kabul | BR-01, BR-02, BR-05; 1.3 "Sunucu zamanı"; 1.5 son madde |
| RR-05 | BR-06 | Tamlık, Belirsizlik | Çakışma kontrolüne hangi durumdaki yayınların dâhil olduğu (iptal/başarısız) ve tam 60 dakikanın kabul edilip edilmediği belirsiz. | Dâhil: SCHEDULED, RETRY_WAIT, PUBLISHING, PUBLISHED; hariç: CANCELLED, FAILED. Tam 60 dk kabul. | Öğrenci 2 | Öğrenci 2 | Kabul | BR-06 |
| RR-06 | BR-07 | Tamlık, Belirsizlik | Boş açıklamanın geçerliliği, hashtag biçimi, tekrar eden hashtag ve "yayın metni" uzunluğunun nasıl hesaplanacağı tanımsız. | Açıklama ≥ 1 karakter; hashtag deseni; tekrar yasağı; "yayın metni" terimi tanımlansın. | Öğrenci 1 | Öğrenci 2 | Kabul | BR-07; 1.3 "Yayın metni" |
| RR-07 | BR-09 | Belirsizlik, Tamlık | "Zaman aşımı" süresi belirtilmemiş; "3 yeniden deneme" ile toplam deneme sayısı farklı yorumlanabilir. | Zaman aşımı 60 sn; toplam 4 deneme (1 + 3) ve her bekleme süresinin hangi denemeden sonra uygulandığı açıkça yazılsın. | Öğrenci 1 | Öğrenci 2 | Kabul | BR-09 |
| RR-08 | BR-10 | Tamlık | Kilit süresince doğru parolanın kabul edilip edilmediği, yeni denemelerin kilidi uzatıp uzatmadığı ve kilit bitince sayacın durumu tanımsız. | Kilit süresince tüm denemeler reddedilir, kilit uzamaz, kilit bitince sayaç sıfırlanır. | Öğrenci 2 | Öğrenci 1 | Kabul | BR-10 |
| RR-09 | FR-02 | Tamlık, Test edilebilirlik | Oturum belirtecinin geçerlilik süresi yok; hatalı e-posta ile hatalı parola için farklı mesaj verilmesi hesap varlığını sızdırabilir; askıya alınmış kullanıcının girişi tanımsız. | Belirteç 60 dk; tek tip `INVALID_CREDENTIALS`; SUSPENDED kullanıcı için `ACCOUNT_SUSPENDED`. | Öğrenci 2 | Öğrenci 1 | Kabul | FR-02 (a)–(e) |
| RR-10 | FR-03, NFR-04 | Tutarlılık, Belirsizlik | Başka kullanıcıya ait kaynağa erişimde dönecek kod (403/404) belirsiz; FR-03 ve NFR-04 aynı davranışı farklı sözcüklerle tanımlıyor. | NFR-04'te 401/404/403 kuralları ve %100 uç nokta kapsamı tanımlansın; FR-03 NFR-04'e atıf yapsın. | Öğrenci 1 | Öğrenci 1 | Kabul | FR-03 son cümle; NFR-04 (a)–(c) |
| RR-11 | FR-04 | Tamlık | Belirteç süresi dolduğunda hesabın durumu, yeniden bağlama, aynı platform hesabının başka kullanıcıya bağlanması, OAuth `state` (CSRF) doğrulaması ve RETRY_WAIT yayınların akıbeti tanımsız. | ACTIVE/EXPIRED durumu; yeniden bağlamada güncelleme; sistem genelinde benzersizlik; `state` doğrulaması; RETRY_WAIT de iptal edilsin. | Öğrenci 2 | Öğrenci 1 | Kabul | FR-04 (a)–(d) |
| RR-12 | FR-06 | Test edilebilirlik, Tamlık | "AI servisi yanıt vermezse" için süre yok; AI'ın 3–8 dışı sahne veya boş metin döndürmesi ele alınmamış; başlık ve görsel tanımı sınırları yok. | 30 sn zaman aşımı; `AI_INVALID_OUTPUT`; başlık 1–100, görsel tanımı 1–200 karakter. | Öğrenci 2 | Öğrenci 1 | Kabul | FR-06 (b), (d) |
| RR-13 | FR-07 | Tutarlılık, Tamlık | FR-07 RENDER_FAILED durumunda düzenlemeden söz etmiyor, ancak Şekil 2 RENDER_FAILED → SCRIPT_READY geçişini gösteriyor. RENDERING durumunda düzenleme tanımsız. "Aktif planlı yayın" tanımlanmamış. Görsel tanımı için sınır yok. | İzin verilen/verilmeyen durumlar açıkça listelensin; "aktif yayın" 1.3'te tanımlansın. | Öğrenci 2 | Öğrenci 1 | Kabul | FR-07 (a)–(d); 1.3 "Aktif yayın" |
| RR-14 | FR-08 | Belirsizlik, Tamlık | Altyazının videoya gömülü mü ayrı dosya mı olduğu, video/ses kodeği ve fps belirtilmemiş; render işinin süresiz asılı kalması engellenmemiş. | Gömülü altyazı; H.264/AAC, 30 fps; 10 dk zaman aşımı → RENDER_FAILED. | Öğrenci 1 | Öğrenci 2 | Kabul | FR-08 (b), (c), (e) |
| RR-15 | FR-09, FR-10 | Tutarlılık | FR-10 (Must) yayın metninin geçerliliğini şart koşuyor, ancak açıklamanın tek kaynağı FR-09 (Should). FR-09 uygulanmazsa FR-10 karşılanamaz. | FR-10 açıklama/hashtag'i istekte doğrudan kabul etsin; FR-09 yalnızca öneri ve ön doldurma sağlasın. | Öğrenci 1 | Öğrenci 2 | Kabul | FR-10 (a), (b) |
| RR-16 | Bölüm 5.3, 6.5 | Tamlık, Belirsizlik | Projenin hedef platformları dışındaki bir hesaba planlama tanımsız; karar tablosu hata kodları için HTTP kodu "409 / 400" olarak belirsiz; sahiplik kontrolü tabloda yok. | C3 (platform hedefte mi) koşulu eklensin; her kod için tek HTTP kodu verilsin; sahiplik önkoşul olarak yazılsın. | Öğrenci 1 | Öğrenci 2 | Kabul | 5.3 karar tablosu (R1–R8); 6.5 hata kodları |
| RR-17 | FR-12 | Doğruluk | Zamanlayıcının üst üste çalışması veya birden fazla işçi olması durumunda aynı yayın iki kez yüklenebilir. Deneme geçmişi tutulmadığı için yeniden deneme davranışı kanıtlanamaz. | Eş zamanlı yükleme yasağı ve deneme kaydı (deneme no, zaman, sonuç) eklensin. | Öğrenci 1 | Öğrenci 2 | Kabul | FR-12 (b), (e); 6.4 PublishAttempt |
| RR-18 | FR-14 | Tamlık | Askıya alınan kullanıcının açık oturumları ve planlı yayınları; yöneticinin kendini askıya alması; plan değişikliğinin ne zaman etkili olduğu tanımsız. | Mevcut belirteçler reddedilsin; SCHEDULED/RETRY_WAIT → CANCELLED; `CANNOT_SUSPEND_SELF`; plan değişikliği bir sonraki kota kontrolünde geçerli. | Öğrenci 1 | Öğrenci 2 | Kabul | FR-14 (b)–(d); Şekil 3 |
| RR-19 | NFR-06 | Tamlık | Yeniden başlatmada RENDERING veya PUBLISHING durumunda kalan kayıtların akıbeti tanımsız; kayıtlar süresiz askıda kalabilir veya yayın iki kez yapılabilir. | RENDERING → RENDER_FAILED (kota düşülmez); PUBLISHING → FAILED (INTERRUPTED) + bildirim. | Öğrenci 1 | Öğrenci 2 | Kabul | NFR-06 (b), (c); Şekil 2, Şekil 3 |
| RR-20 | NFR-01, NFR-05 | Test edilebilirlik | NFR-01'de yük süresi, artış profili ve hata oranı yok. NFR-05'teki "çökmesine yol açmamalıdır" ifadesinin nasıl ölçüleceği tanımsız. | NFR-01: 30 sn artış + 5 dk sabit yük, hata oranı < %1. NFR-05: adaptör başına hata enjeksiyonu, sonraki isteklere yanıt verme, ≥ 10 SQL enjeksiyonu yükü. | Öğrenci 1 | Öğrenci 2 | Kabul | NFR-01; NFR-05 (b)–(d) |
| RR-21 | Tüm FR/NFR | İzlenebilirlik | Gereksinimlerde kaynak (iş hedefi, user story) belirtilmemiş; özet tabloda izlenebilirlik sütunları yok. RTM hazırlanırken geriye doğru izleme yapılamaz. | Her gereksinime "Kaynak" satırı; özet tabloya BO, US ve UC sütunları eklensin. | Öğrenci 2 | Öğrenci 1 | Kabul | Bölüm 3–4 "Kaynak" satırları; Bölüm 7 |
| RR-22 | 1.2, 2.3 | Tamlık | Parola sıfırlama ve anında yayının kapsamda olup olmadığı belirsiz; Yöneticinin içerik işlevlerini kullanıp kullanamayacağı ve yönetici hesabının nasıl oluşturulduğu tanımsız. | Kapsam dışı öğeler 1.2'de ve Vision'da listelensin; ADMIN yetkileri ve oluşturulma yöntemi 2.3'te yazılsın. | Öğrenci 2 | Öğrenci 1 | Kabul | SRS 1.2, 2.3; Vision X9, X10 |
| RR-23 | FR-10 | Uygulanabilirlik | Öneri: Aynı videonun aynı hesaba birden fazla kez planlanması engellensin (mükerrer içerik). | Yeni iş kuralı eklenmesi. | Öğrenci 2 | Öğrenci 1 | Ertelendi | Gerekçe: Geçerli bir ürün önerisi; ancak v1.0'da BR-06 (60 dk aralık) aynı anda mükerrer yayını zaten engelliyor ve yeni kural test kapsamını büyütüyor. UAT geri bildirimine göre v1.1 değişiklik talebi adayı olarak kayıt altına alındı. |
| RR-24 | FR-03, NFR-04 | Tutarlılık | Öneri: FR-03 ve NFR-04 tek gereksinimde birleştirilsin. | Birleştirme. | Öğrenci 2 | Öğrenci 1 | Ret | Gerekçe: FR-03 rol tabanlı işlevsel davranışı, NFR-04 tüm uç noktalar için güvenlik doğrulama ölçütünü tanımlar; ayrı tutulmaları fonksiyonel ve güvenlik testlerinin ayrı izlenmesini sağlar. Örtüşme RR-10 ile FR-03'ün NFR-04'e atıf yapmasıyla giderildi. |

</div>

</div>

## 5. Özet

### 5.1. Ölçüte göre bulgu dağılımı

Bir bulgu birden fazla ölçüte karşılık gelebildiği için toplamlar bulgu sayısından fazladır.

| Ölçüt | Bulgu sayısı | Bulgular |
|---|---|---|
| Doğruluk | 1 | RR-17 |
| Tamlık | 14 | RR-03, 05, 06, 07, 08, 09, 11, 12, 13, 14, 16, 18, 19, 22 |
| Tutarlılık | 6 | RR-01, 02, 10, 13, 15, 24 |
| Belirsizlik | 10 | RR-01, 02, 03, 04, 05, 06, 07, 10, 14, 16 |
| Test edilebilirlik | 4 | RR-01, 09, 12, 20 |
| Uygulanabilirlik | 1 | RR-23 |
| İzlenebilirlik | 1 | RR-21 |

### 5.2. Karara göre dağılım

| Karar | Sayı | Bulgular |
|---|---|---|
| Kabul (v1.0'da düzeltildi) | 22 | RR-01 … RR-22 |
| Ertelendi | 1 | RR-23 (v1.1 değişiklik talebi adayı) |
| Ret | 1 | RR-24 |
| **Toplam** | **24** | |

### 5.3. Sayısal değişim (v0.1 → v1.0)

| Öğe | v0.1 | v1.0 |
|---|---|---|
| Fonksiyonel gereksinim | 14 | 14 (ID'ler korundu, içerik netleştirildi) |
| Fonksiyonel olmayan gereksinim | 9 | 9 |
| İş kuralı | 11 | 11 |
| Öznel / ölçülemez ifade içeren NFR | 2 (NFR-02, NFR-07) | 0 |
| Kaynağı (BO/US) belirtilmemiş gereksinim | 23 | 0 |
| Karar tablosu kuralı | 7 | 8 |
| Tanımlı hata kodu | 13 | 25 |

## 6. Sonuç

SRS v0.1'de 24 bulgu kaydedilmiştir. Bulguların büyük kısmı tamlık ve belirsizlikle ilgilidir; en sık görülen sorun, sınır değerlerin ve hata davranışlarının test tasarımını farklı yorumlara açık bırakacak biçimde yazılmasıdır. Kabul edilen 22 bulgunun tamamı SRS v1.0'da düzeltilmiş ve her düzeltme, bulguyu kaydeden üye tarafından v1.0 üzerinde kontrol edilmiştir. Ertelenen 1 bulgu v1.1 değişiklik talebi adayı olarak tutulmaktadır. SRS v1.0 o aşamada geliştirmeye esas alınabilir durumdaydı; ürün kapsamı daha sonra değiştiği için güncel esas sürüm SRS v1.1'dir (Bölüm 8.5).

**Ekler:** `Review_Evidence/SRS_v0.1.pdf` (incelenen ilk sürüm), `Review_Evidence/SRS_v1.0.pdf` (düzeltilmiş sürüm, Ek A değişiklik özeti).

## 7. Tur 1 ile Tur 2 arasındaki değişiklik

SRS v1.0 onaylandıktan sonra, henüz kod yazılmadan, işveren ekibi ürünün hedef kullanıcısını bireysel içerik üreticileri ve KOBİ'lerden **yalnızca KOBİ'lere** daralttı. Gerekçe: Gerçek ürünlerin incelenmesi (seri/otomatik pilot özelliği) ve bireysel "niş" odaklı üretimin işletmelerin kendi ürün ve hizmetlerini anlatma ihtiyacını karşılamadığının görülmesi. Bu karar; marka profili, içerik serisi, konu kuyruğu, otomatik seri üretimi ve onay akışını getirdi (SRS v1.1 Ek A.1). Kapsamlı değişiklik nedeniyle ikinci bir inceleme turu yapıldı.

<div class="landscape" markdown="1">

## 8. İnceleme turu 2 — SRS v1.1-taslak

### 8.1. Kapsam ve süreç

| Öğe | Açıklama |
|---|---|
| İncelenen | SRS v1.1-taslak: yeni gereksinimler (FR-15…FR-19, BR-12…BR-18, C-06, Bölüm 5.5, Şekil 4) ve değişen gereksinimler (FR-01, FR-03…FR-09, FR-13, FR-14, BR-03, BR-06, NFR-06…NFR-08, Şekil 3). |
| Regresyon kontrolü | Değişmeyen gereksinimlerin yeni durumlar (PENDING_APPROVAL, seri) ve yeni rol adlarıyla çelişip çelişmediği tarandı. |
| Yöntem | Tur 1'deki kontrol listesi (Bölüm 3) aynen kullanıldı. Ek olarak, User Stories v1.1 kabul kriterleri ve UAT senaryoları yazılırken SRS ile çapraz kontrol yapıldı; RR-34 ve RR-35 bu kontrolde bulundu. |
| Çapraz inceleme | [Öğrenci 1] → FR-15, FR-16, FR-19, BR-12…BR-14, BR-17; [Öğrenci 2] → FR-17, FR-18, BR-15, BR-16, BR-18, Bölüm 5.5, NFR değişiklikleri. Bireysel inceleme yapay zekâ destekli bir ön incelemeyle desteklendi. |
| Karar ve düzeltme | Tur 1 ile aynı (Bölüm 2, adım 4–6). İlk sürüm `Review_Evidence/SRS_v1.1_taslak.pdf`, düzeltilmiş sürüm `SRS.pdf` olarak korunmuştur. |

### 8.2. Kontrol listesi sonuçları (Tur 2)

<div class="wrap" markdown="1">

| Ölçüt | Kontrol edilen madde | Sonuç | Gerekçe / İlgili bulgu |
|---|---|---|---|
| Doğruluk | Yeni gereksinimler Project Vision v1.1'deki F2, F8, F9 özellikleri ve BO-06 ile uyumlu mu? | Uygun | FR-15 → F2, FR-16…FR-18 → F8, FR-19 → F9; kapsam dışı (X8, X11–X13) bir özelliği tanımlayan gereksinim yok. |
| Doğruluk | Zaman kuralları gerçek işletme kullanımında amacına ulaşıyor mu? | Bulgu var | RR-25 (onay için kalan süre), RR-26 (Türkçe ekler). |
| Doğruluk | Plan ve limit değişiklikleri kural dışı kullanım bırakıyor mu? | Bulgu var | RR-29. |
| Tamlık | Yeni varlıkların (seri, konu, çalıştırma) tüm durum geçişleri tanımlı mı? | Bulgu var | RR-27 (konu yaşam döngüsü), RR-30 (otomatik devam). |
| Tamlık | Yeni hata kodlarının tamamı Bölüm 6.5'te var mı? | Uygun | BRAND_PROFILE_REQUIRED, BRAND_WORD_VIOLATION, SERIES_STATE_INVALID, SERIES_LIMIT_EXCEEDED, QUEUE_EMPTY, QUEUE_FULL, TOPIC_DUPLICATE, APPROVAL_WINDOW_CLOSED tanımlı. (TOPIC_STATE_INVALID, RR-27 ile eklendi.) |
| Tamlık | Elle senaryo girişi ve seri–hesap ilişkisi eksiksiz mi? | Bulgu var | RR-32, RR-33. |
| Tutarlılık | Must gereksinimler Should gereksinimlere bağımlı mı? | Bulgu var | RR-28 (FR-18 → FR-09). Tur 1'deki RR-15 ile aynı türde bulgu. |
| Tutarlılık | Şekil 3'teki PENDING_APPROVAL geçişleri FR-19 ve BR-17 ile uyumlu mu? | Uygun | Onay, ret, süre dolumu ve sistem iptali geçişlerinin dördü de metinde karşılığı olan geçişler. |
| Tutarlılık | Değişmeyen gereksinimler yeni durumlarla çelişiyor mu (regresyon)? | Uygun | BR-06, FR-04(d), FR-14(b) ve "aktif yayın" tanımı taslakta zaten PENDING_APPROVAL'ı içeriyordu. |
| Belirsizlik | Eşleştirme, sınır ve sürüm yorumları tek anlamlı mı? | Bulgu var | RR-26, RR-31, RR-34. |
| Test edilebilirlik | Zamana bağlı yeni kurallar otomatik testte deterministik doğrulanabilir mi? | Uygun | C-06 enjekte edilebilir saat kısıtı taslakta mevcuttu. |
| Test edilebilirlik | Zamana bağlı senaryolar bağımsız UAT'de (kara kutu) yürütülebilir mi? | Bulgu var | RR-35. |
| Uygulanabilirlik | Seri özelliği yeni bir teknik bileşen gerektiriyor mu? | Uygun | Seri, mevcut senaryo, render ve yayın işlevlerini yeniden kullanıyor; yalnızca zamanlayıcıya bir iş tipi ekleniyor. |
| Uygulanabilirlik | Yeni kapsam 2 kişilik ekip ve takvim için makul mü? | Bulgu var | RR-36 (öneri ertelendi, kapsam büyütülmedi). |
| İzlenebilirlik | Yeni gereksinimlerin kaynağı (BO/US) ve UC eşleşmesi var mı? | Uygun | FR-15…FR-19 için kaynak satırları ve Bölüm 7 sütunları dolu; FR-15'in UC'si yok (gerekçe Use Case Specs Bölüm 5). |
| Tamlık | Ders asgari kapsam koşulları sağlanıyor mu? | Uygun | 19 FR / 9 NFR, 16 user story / 9 use case, 2 kullanıcı rolü, 18 ölçülebilir iş kuralı. |

</div>

### 8.3. Bulgu kaydı (Tur 2)

<div class="findings" markdown="1">

| Bulgu ID | Gereksinim | Ölçüt | Sorun (v1.1-taslak) | Öneri | Bulan | Sorumlu | Karar | Düzeltme kanıtı (v1.1) |
|---|---|---|---|---|---|---|---|---|
| RR-25 | BR-16, BR-17 | Uygulanabilirlik, Doğruluk | Üretim slottan 3 saat önce başlıyor, onay ise slottan 60 dk önce kapanıyor. Render süresiyle birlikte kullanıcıya yaklaşık 1 saat 50 dk kalıyor; ör. 09:00 slotu için onay 06:00–08:00 arasında verilmeli. Onay modu varsayılan olduğu için videoların çoğu EXPIRED olur. | Üretim zamanı slot − 24 saat olsun. | Öğrenci 1 | Öğrenci 2 | Kabul | BR-16 |
| RR-26 | BR-13 | Belirsizlik, Doğruluk | "Tam kelime eşleşmesi" Türkçe ekleri kaçırır: yasaklı "ucuz" varken "ucuza", "ucuzluk" geçer. | Kelime başı eşleşmesi; örneklerle tanımlansın. | Öğrenci 2 | Öğrenci 1 | Kabul | BR-13 |
| RR-27 | BR-15, BR-17, 6.4 | Tamlık, Belirsizlik | "İşlenmekte olan konu" tanımsız. Yayın FAILED veya CANCELLED olduğunda ve seri durdurulduğunda konunun akıbeti yazılmamış. IN_PROGRESS konunun silinip silinemeyeceği belirsiz. | Olay → konu durumu tablosu ve `TOPIC_STATE_INVALID` eklensin. | Öğrenci 1 | Öğrenci 2 | Kabul | 5.6 (yeni); BR-15, BR-17; 6.4; 6.5 |
| RR-28 | FR-18, FR-09 | Tutarlılık | FR-18 (Must), açıklama üretimi için FR-09'u (Should) çağırıyor. FR-09 uygulanmazsa seri yayın oluşturamaz. Tur 1'deki RR-15 ile aynı tür. | FR-18 açıklamayı kendi adımı olarak üretsin; başarısız olursa yedek yayın metni kullansın. | Öğrenci 2 | Öğrenci 2 | Kabul | FR-18(c) |
| RR-29 | FR-14(d), BR-14 | Tamlık, Doğruluk | Seri limiti yalnızca aktifleştirmede kontrol ediliyor. Pro'dan Free'ye düşürülen hesabın 5 serisi çalışmaya devam eder. | Plan düşürüldüğünde limit aşılıyorsa tüm ACTIVE seriler PAUSED olsun. | Öğrenci 2 | Öğrenci 1 | Kabul | FR-14(d) |
| RR-30 | FR-16, Şekil 4 | Belirsizlik | Sistem tarafından duraklatılan serinin (kuyruk boş, kota dolu) koşul düzelince kendiliğinden devam edip etmeyeceği belirsiz. | Kendiliğinden devam etmesin; kullanıcı yeniden aktifleştirsin. | Öğrenci 1 | Öğrenci 2 | Kabul | FR-16(b); Şekil 4 |
| RR-31 | FR-15(d), BR-13 | Belirsizlik | Profil güncellendiğinde yasaklı kelime kontrolünün mevcut içeriğe uygulanıp uygulanmayacağı belirsiz. | Kontrol, üretim/kayıt anındaki profille yapılsın; mevcut içerik yeniden denetlenmesin. | Öğrenci 2 | Öğrenci 1 | Kabul | FR-15(d); BR-13 |
| RR-32 | FR-06(e) | Tamlık, Belirsizlik | Elle senaryo girişinin hangi proje durumlarında yapılabileceği ve "boş satır" (yalnızca boşluk içeren satır, ardışık boş satır) tanımı yok. Sınır değer testleri farklı yorumlanır. | DRAFT/SCRIPT_READY; boş satır ve kırpma kuralları yazılsın. | Öğrenci 2 | Öğrenci 1 | Kabul | FR-06(e) |
| RR-33 | FR-16, BR-06 | Uygulanabilirlik, Tamlık | Aynı hesabı kullanan iki seri aynı saate kurulabiliyor; bu durumda biri her slotta SCHEDULE_CONFLICT ile sessizce atlanır. | Aktifleştirmede ortak günlerde 60 dk saat farkı kontrol edilsin. | Öğrenci 1 | Öğrenci 2 | Kabul | FR-16(b); 6.5; Şekil 4 |
| RR-34 | FR-19, BR-17 | Belirsizlik, Test edilebilirlik | AC-16.x yazılırken bulundu: süre dolduktan sonra, zamanlayıcı yayını henüz EXPIRED yapmamışsa onay isteği `APPROVAL_WINDOW_CLOSED` mı `POST_STATE_INVALID` mı alacak, belirsiz. Sınır anında (tam 60 dk) davranış yazılmamış. | Kontrol sırası ve sınır dâhilliği tanımlansın; EXPIRED işaretleme gecikmesi (≤ 60 sn) yazılsın. | Öğrenci 1 | Öğrenci 1 | Kabul | FR-19(b), (c) |
| RR-35 | FR-16…FR-19 | Test edilebilirlik, Uygulanabilirlik | UAT senaryoları hazırlanırken bulundu: bağımsız kabul ekibi seri videosunu görmek için 24 saat beklemek zorunda; C-06 yalnızca otomatik testlere yardımcı. | Yalnızca yapılandırmayla açılan, varsayılan kapalı test modu (sonraki slotu çalıştır, saati ileri al) eklensin; kapalıyken 404. | Öğrenci 2 | Öğrenci 2 | Kabul | C-07 (yeni); 6.2 |
| RR-36 | FR-19 | Uygulanabilirlik | Öneri: Onay ekranında açıklama ve senaryo düzenlenebilsin (şu an yalnızca onay/ret var). | Onay ekranına düzenleme ve yeniden render eklenmesi. | Öğrenci 1 | Öğrenci 2 | Ertelendi | Gerekçe: Değerli bir öneri. Ancak yeniden render, onay süresi ve kota etkileşimi yeni kurallar gerektirir. v1.0'da kullanıcı reddedip konuyu yeniden ekleyebilir. UAT geri bildirimine göre v1.1 değişiklik talebi adayıdır. |

</div>

### 8.4. Özet (Tur 2)

| Ölçüt | Bulgu sayısı | Bulgular |
|---|---|---|
| Doğruluk | 3 | RR-25, 26, 29 |
| Tamlık | 4 | RR-27, 29, 32, 33 |
| Tutarlılık | 1 | RR-28 |
| Belirsizlik | 6 | RR-26, 27, 30, 31, 32, 34 |
| Test edilebilirlik | 2 | RR-34, 35 |
| Uygulanabilirlik | 4 | RR-25, 33, 35, 36 |
| İzlenebilirlik | 0 | — |

| Karar | Sayı | Bulgular |
|---|---|---|
| Kabul (v1.1'de düzeltildi) | 11 | RR-25 … RR-35 |
| Ertelendi | 1 | RR-36 (v1.1 değişiklik talebi adayı) |
| Ret | 0 | — |
| **Toplam** | **12** | |

**İki turun toplamı:** 36 bulgu; 33 kabul, 2 ertelendi (RR-23, RR-36), 1 ret (RR-24).

### 8.5. Sonuç (Tur 2)

Tur 2'de 12 bulgu kaydedildi. Bulguların ağırlığı, yeni eklenen zamana bağlı seri mantığının belirsizliği ve gerçek kullanımdaki uygulanabilirliği üzerindedir. En kritik bulgu RR-25'tir: düzeltilmeseydi onay modundaki seri videolarının çoğu kullanıcı görmeden süresi dolarak atlanacaktı. Kabul edilen 11 bulgu SRS v1.1'de düzeltilmiş ve SRS v1.1 Ek A.2'de listelenmiştir. **SRS v1.1 geliştirme ve test tasarımına esas alınabilir.**

</div>

## 9. Onay

| Rol | Ad Soyad | Tarih | İmza |
|---|---|---|---|
| İnceleyen / Product Owner | [Öğrenci 1] | | |
| İnceleyen / Product Owner | [Öğrenci 2] | | |
