/**
 * İstemci tarafı ön doğrulama (FR-01a, BR-11). Sunucu yine doğrular; burası
 * yalnızca kullanıcıya erken ve alanın yanında geri bildirim vermek içindir.
 */

const EMAIL_RE = /^[^@\s]+@[^@\s.][^@\s]*\.[^@\s.]+$/

export const PASSWORD_HINT = '8–64 karakter; en az bir büyük harf, bir küçük harf ve bir rakam.'

export function emailError(email: string): string | undefined {
  const value = email.trim()
  if (!value) return 'E-posta adresini girin.'
  if (value.length > 254 || !EMAIL_RE.test(value)) {
    return 'Geçerli bir e-posta adresi girin (ör. ad@alan.com).'
  }
  return undefined
}

export function passwordError(password: string): string | undefined {
  const length = [...password].length // Türkçe harfler tek karakter sayılır
  const ok =
    length >= 8 &&
    length <= 64 &&
    /\p{Lu}/u.test(password) &&
    /\p{Ll}/u.test(password) &&
    /[0-9]/.test(password)
  return ok ? undefined : `Parola kurala uymuyor: ${PASSWORD_HINT}`
}

/** BR-12 sınırları (sunucuyla aynı; metinler kırpılarak ölçülür). */
export const BRAND_LIMITS = {
  businessName: [2, 80],
  audience: [10, 300],
  ctaMax: 80,
  bannedWordsMax: 50,
  bannedWord: [2, 30],
} as const

const chars = (s: string) => [...s.trim()].length

export function bannedWordError(word: string, existing: string[]): string | undefined {
  const value = word.trim()
  const [min, max] = BRAND_LIMITS.bannedWord
  if (/\s/.test(value)) return 'Yasaklı kelime boşluk içeremez; her kelimeyi ayrı ekleyin.'
  if (chars(value) < min || chars(value) > max) return `Her kelime ${min}–${max} karakter olmalı.`
  if (existing.length >= BRAND_LIMITS.bannedWordsMax) {
    return `En fazla ${BRAND_LIMITS.bannedWordsMax} yasaklı kelime eklenebilir.`
  }
  return undefined
}

export interface BrandProfileDraft {
  business_name: string
  sector: string
  audience: string
  tone: string
  cta: string
}

/** Alan → mesaj; hatasız alanlar sözlükte yer almaz. */
export function brandProfileErrors(draft: BrandProfileDraft): Record<string, string> {
  const errors: Record<string, string> = {}
  const [nMin, nMax] = BRAND_LIMITS.businessName
  const [aMin, aMax] = BRAND_LIMITS.audience
  const name = chars(draft.business_name)
  const audience = chars(draft.audience)
  if (name < nMin || name > nMax)
    errors.business_name = `İşletme adı ${nMin}–${nMax} karakter olmalı.`
  if (!draft.sector) errors.sector = 'Sektör seçin.'
  if (audience < aMin || audience > aMax) {
    errors.audience = `Hedef kitle ${aMin}–${aMax} karakter olmalı.`
  }
  if (!draft.tone) errors.tone = 'Ton seçin.'
  if (chars(draft.cta) > BRAND_LIMITS.ctaMax) {
    errors.cta = `Kapanış çağrısı en fazla ${BRAND_LIMITS.ctaMax} karakter olabilir.`
  }
  return errors
}
