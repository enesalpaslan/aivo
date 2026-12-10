// Hata kodu → Türkçe mesaj (SRS 6.1, 6.5). Backend'deki katalogla aynı kodlar;
// errorMessages.test.ts listeyi SRS.md'deki tabloyla karşılaştırır.
export const ERROR_MESSAGES: Record<string, string> = {
  VALIDATION_ERROR: 'Gönderilen bilgilerde hata var; işaretli alanları düzeltin.',
  SCHEDULE_OUT_OF_WINDOW: 'Yayın zamanı izin verilen aralığın dışında.',
  CAPTION_INVALID: "Açıklama veya hashtag'ler platform kurallarına uymuyor.",
  BRAND_WORD_VIOLATION: 'Metin, marka profilinde yasaklanan bir kelime içeriyor.',
  INVALID_CREDENTIALS: 'E-posta veya parola hatalı.',
  UNAUTHENTICATED: 'Bu işlem için giriş yapmalısınız.',
  ACCOUNT_SUSPENDED: 'Hesabınız askıya alındı.',
  FORBIDDEN: 'Bu işlem için yetkiniz yok.',
  NOT_FOUND: 'Aradığınız kayıt bulunamadı.',
  EMAIL_ALREADY_EXISTS: 'Bu e-posta adresiyle kayıtlı bir hesap zaten var.',
  BRAND_PROFILE_REQUIRED: 'Bu işlem için önce marka profilinizi oluşturun.',
  ACCOUNT_ALREADY_CONNECTED: 'Bu sosyal medya hesabı zaten bağlı.',
  PROJECT_STATE_INVALID: 'Proje şu anki durumunda bu işleme uygun değil.',
  PROJECT_HAS_ACTIVE_POSTS: 'Projenin planlı veya süren yayınları var.',
  QUOTA_EXCEEDED: 'Bu ayki video üretim kotanız doldu.',
  VIDEO_NOT_RENDERED: 'Projenin videosu henüz hazır değil.',
  ACCOUNT_NOT_AVAILABLE: 'Seçilen sosyal medya hesabı kullanılamıyor.',
  PLATFORM_NOT_TARGETED: 'Video bu platform için hazırlanmadı.',
  DURATION_OUT_OF_RANGE: 'Video süresi bu platformun sınırları dışında.',
  SCHEDULE_CONFLICT: 'Bu hesapta 60 dakika içinde başka bir yayın var.',
  POST_STATE_INVALID: 'Yayın şu anki durumunda bu işleme uygun değil.',
  CANCEL_WINDOW_CLOSED: 'Yayın zamanına çok az kaldığı için artık iptal edilemez.',
  APPROVAL_WINDOW_CLOSED: 'Bu videonun onay süresi doldu.',
  SERIES_STATE_INVALID: 'Seri şu anki durumunda bu işleme uygun değil.',
  SERIES_LIMIT_EXCEEDED: 'Planınızın aynı anda aktif seri sınırına ulaştınız.',
  QUEUE_EMPTY: 'Serinin konu kuyruğu boş.',
  QUEUE_FULL: 'Serinin konu kuyruğu dolu.',
  TOPIC_DUPLICATE: 'Bu konu seride zaten var.',
  TOPIC_STATE_INVALID: 'Konu şu anki durumunda bu işleme uygun değil.',
  CANNOT_SUSPEND_SELF: 'Kendi hesabınızı askıya alamazsınız.',
  ACCOUNT_LOCKED: 'Çok sayıda hatalı giriş nedeniyle hesap geçici olarak kilitlendi.',
  AI_INVALID_OUTPUT: 'Yapay zekâ servisi geçersiz bir yanıt verdi; tekrar deneyin.',
  AI_SERVICE_UNAVAILABLE: 'Yapay zekâ servisine şu an ulaşılamıyor; tekrar deneyin.',
  INTERNAL_ERROR: 'Beklenmeyen bir hata oluştu; lütfen daha sonra tekrar deneyin.',
  // Yalnızca istemci tarafı:
  NETWORK_ERROR: 'Sunucuya ulaşılamadı; bağlantınızı kontrol edip tekrar deneyin.',
}

export function errorMessage(code: string): string {
  return ERROR_MESSAGES[code] ?? ERROR_MESSAGES.INTERNAL_ERROR
}
