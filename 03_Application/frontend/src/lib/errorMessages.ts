// Hata kodu → arayüzde gösterilen Türkçe mesaj (SRS v2.0 6.5 kodları; metinler UI_GLOSSARY
// diliyle, "sen" hitabı, K-94). Kodlar backend kataloğuyla aynı; errorMessages.test.ts
// listeyi SRS tablosuyla karşılaştırır.
export const ERROR_MESSAGES: Record<string, string> = {
  VALIDATION_ERROR: 'Bazı bilgiler eksik veya hatalı; işaretli alanları düzelt.',
  SCHEDULE_OUT_OF_WINDOW: 'Paylaşım zamanı en erken 15 dakika, en geç 30 gün sonrası olabilir.',
  CAPTION_INVALID: 'Paylaşım yazısı veya etiketler platformun kurallarına uymuyor.',
  BRAND_WORD_VIOLATION: 'Metinde Markam’da “Asla kullanılmasın” dediğin bir kelime var.',
  INVALID_CREDENTIALS: 'E-posta veya parola hatalı.',
  UNAUTHENTICATED: 'Oturumun kapandı; yeniden giriş yap.',
  ACCOUNT_SUSPENDED: 'Hesabın askıya alındı; ayrıntı için destek ekibiyle iletişime geç.',
  FORBIDDEN: 'Bu işlemi yapma yetkin yok.',
  NOT_FOUND: 'Aradığın kayıt bulunamadı; silinmiş olabilir.',
  EMAIL_ALREADY_EXISTS: 'Bu e-postayla zaten bir hesap var; giriş yapmayı dene.',
  BRAND_PROFILE_REQUIRED: 'Önce Markam sayfasından markanı tanıtmalısın.',
  ACCOUNT_ALREADY_CONNECTED:
    'Bu platform hesabı zaten bir AIVO hesabına bağlı; aynı hesap iki kez bağlanamaz.',
  PROJECT_STATE_INVALID: 'Video şu anki durumunda bu işlem yapılamıyor.',
  PROJECT_HAS_ACTIVE_POSTS:
    'Bu videonun zamanlanmış veya süren paylaşımları var; önce onları iptal et.',
  QUOTA_EXCEEDED: 'Bu ayki video hakkın doldu; hakların ayın başında yenilenir.',
  // v2.0 (SRS_v2.0 6.5)
  COST_LIMIT_EXCEEDED:
    'Bu videonun tahmini maliyeti video başına belirlenen sınırı aşıyor. Sahne sayısını veya metni kısaltıp yeniden dene.',
  TREND_LIMIT_EXCEEDED: 'Bugünkü trend taraması hakkın doldu; yarın yeniden tarayabilirsin.',
  TREND_REPORT_RUNNING: 'Devam eden bir trend taraman var; bitince yenisini başlatabilirsin.',
  VIDEO_NOT_RENDERED: 'Video henüz hazır değil.',
  ACCOUNT_NOT_AVAILABLE:
    'Seçtiğin hesaba şu an ulaşılamıyor; Bağlı hesaplar sayfasından yeniden bağla.',
  PLATFORM_NOT_TARGETED: 'Bu video o platform için hazırlanmadı.',
  DURATION_OUT_OF_RANGE: 'Videonun uzunluğu bu platformun sınırlarına uymuyor.',
  SCHEDULE_CONFLICT: 'Bu hesapta 60 dakika içinde başka bir paylaşım var; başka bir saat seç.',
  POST_STATE_INVALID: 'Paylaşım şu anki durumunda bu işlem yapılamıyor.',
  CANCEL_WINDOW_CLOSED:
    'Paylaşıma 5 dakikadan az kaldığı için artık değiştirilemez veya iptal edilemez.',
  APPROVAL_WINDOW_CLOSED: 'Bu videonun kontrol süresi doldu; video paylaşılmayacak.',
  SERIES_STATE_INVALID: 'Otomatik plan şu anki durumunda bu işlem yapılamıyor.',
  SERIES_LIMIT_EXCEEDED: 'Paketinde aynı anda çalışabilecek otomatik plan sınırına ulaştın.',
  QUEUE_EMPTY: 'Sırada konu yok; önce en az bir konu ekle.',
  QUEUE_FULL: 'Sıradaki konular dolu; en fazla 100 konu eklenebilir.',
  TOPIC_DUPLICATE: 'Bu konu bu planda zaten var.',
  TOPIC_STATE_INVALID: 'Bu konu şu an hazırlandığı için değiştirilemez.',
  CANNOT_SUSPEND_SELF: 'Kendi hesabını askıya alamazsın.',
  ACCOUNT_LOCKED: 'Arka arkaya 5 hatalı giriş yapıldı; hesabın 15 dakika kilitli.',
  AI_INVALID_OUTPUT: 'Yapay zekâ kullanılabilir bir sonuç üretemedi; tekrar dene.',
  AI_SERVICE_UNAVAILABLE: 'Yapay zekâ servisine şu an ulaşılamıyor; biraz sonra tekrar dene.',
  INTERNAL_ERROR: 'Beklenmeyen bir sorun oluştu; biraz sonra tekrar dene.',
  // Yalnızca istemci tarafı:
  NETWORK_ERROR: 'Sunucuya ulaşılamadı; internet bağlantını kontrol edip tekrar dene.',
}

export function errorMessage(code: string): string {
  return ERROR_MESSAGES[code] ?? ERROR_MESSAGES.INTERNAL_ERROR
}
