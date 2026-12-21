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
  if (/\s/.test(value)) return 'Kelime boşluk içeremez; her kelimeyi ayrı ekle.'
  if (chars(value) < min || chars(value) > max) return `Her kelime ${min}–${max} karakter olmalı.`
  if (existing.length >= BRAND_LIMITS.bannedWordsMax) {
    return `En fazla ${BRAND_LIMITS.bannedWordsMax} kelime ekleyebilirsin.`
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
    errors.business_name = `İşletmenin adı ${nMin}–${nMax} karakter olmalı.`
  if (!draft.sector) errors.sector = 'Ne iş yaptığını listeden seç.'
  if (audience < aMin || audience > aMax) {
    errors.audience = `Müşterilerini ${aMin}–${aMax} karakterle anlat.`
  }
  if (!draft.tone) errors.tone = 'Videolarda nasıl konuşacağımızı seç.'
  if (chars(draft.cta) > BRAND_LIMITS.ctaMax) {
    errors.cta = `Çağrı en fazla ${BRAND_LIMITS.ctaMax} karakter olabilir.`
  }
  return errors
}

// --- Proje ve senaryo (FR-05, FR-06, FR-07, BR-01, BR-02, BR-13, BR-18) ---

export const PROJECT_LIMITS = {
  topic: [10, 500],
  platforms: [1, 3],
  title: [1, 100],
  scenes: [3, 8],
  narration: [1, 300],
  visual: [1, 200],
  manualText: [50, 1600],
} as const

export interface ProjectDraft {
  topic: string
  target_platforms: string[]
  language: string
  voice: string
  visual_style: string
  target_duration: string
}

/** BR-02: [15, seçili platformların azami sürelerinin en küçüğü]; platform yoksa null. */
export function durationBounds(
  platforms: string[],
  maxByPlatform: Record<string, number>,
  min: number,
): [number, number] | null {
  if (!platforms.length) return null
  return [min, Math.min(...platforms.map((p) => maxByPlatform[p] ?? Infinity))]
}

export function projectErrors(
  draft: ProjectDraft,
  maxByPlatform: Record<string, number>,
  min: number,
): Record<string, string> {
  const errors: Record<string, string> = {}
  const [tMin, tMax] = PROJECT_LIMITS.topic
  const topic = chars(draft.topic)
  if (topic < tMin || topic > tMax)
    errors.topic = `Videonun konusunu ${tMin}–${tMax} karakterle anlat.`
  const [pMin, pMax] = PROJECT_LIMITS.platforms
  const count = draft.target_platforms.length
  if (count < pMin || count > pMax) errors.target_platforms = 'En az bir platform seç.'
  if (!draft.language) errors.language = 'Video dilini seç.'
  if (!draft.voice) errors.voice = 'Seslendireni seç.'
  else if (draft.language && !draft.voice.startsWith(`${draft.language}_`)) {
    errors.voice = 'Seslendiren, video diliyle aynı dilde olmalı.'
  }
  if (!draft.visual_style) errors.visual_style = 'Görüntü tarzını seç.'
  const bounds = durationBounds(draft.target_platforms, maxByPlatform, min)
  const duration = Number(draft.target_duration)
  if (!/^\d+$/.test(draft.target_duration.trim()) || !Number.isInteger(duration)) {
    errors.target_duration = 'Uzunluğu tam saniye olarak yaz (örnek: 30).'
  } else if (bounds && (duration < bounds[0] || duration > bounds[1])) {
    errors.target_duration = `Seçtiğin platformlar için uzunluk ${bounds[0]}–${bounds[1]} saniye olmalı.`
  } else if (!bounds && duration < min) {
    errors.target_duration = `Uzunluk en az ${min} saniye olmalı.`
  }
  return errors
}

/** FR-06e: boş satırlar (yalnızca boşluk içerenler dâhil) paragraf ayırıcıdır. */
export function splitParagraphs(text: string): string[] {
  return text
    .split(/\r?\n(?:[^\S\r\n]*\r?\n)+/)
    .map((p) => p.trim())
    .filter(Boolean)
}

export function manualScriptErrors(title: string, text: string): Record<string, string> {
  const errors: Record<string, string> = {}
  const [hMin, hMax] = PROJECT_LIMITS.title
  const titleLength = chars(title)
  if (titleLength < hMin || titleLength > hMax)
    errors.title = `Video başlığı ${hMin}–${hMax} karakter olmalı.`
  const [mMin, mMax] = PROJECT_LIMITS.manualText
  const [sMin, sMax] = PROJECT_LIMITS.scenes
  const paragraphs = splitParagraphs(text)
  const length = chars(text)
  if (length < mMin || length > mMax) errors.text = `Metin ${mMin}–${mMax} karakter olmalı.`
  else if (paragraphs.length < sMin || paragraphs.length > sMax) {
    errors.text = `Metni boş satırlarla ${sMin}–${sMax} paragrafa ayır (şu an ${paragraphs.length}).`
  } else if (paragraphs.some((p) => [...p].length > PROJECT_LIMITS.narration[1])) {
    errors.text = `Her paragraf en fazla ${PROJECT_LIMITS.narration[1]} karakter olabilir.`
  }
  return errors
}

export function scriptErrors(script: {
  title: string
  scenes: { narration: string; visual_description: string }[]
}): Record<string, string> {
  const errors: Record<string, string> = {}
  const [hMin, hMax] = PROJECT_LIMITS.title
  const titleLength = chars(script.title)
  if (titleLength < hMin || titleLength > hMax)
    errors.title = `Video başlığı ${hMin}–${hMax} karakter olmalı.`
  const [sMin, sMax] = PROJECT_LIMITS.scenes
  if (script.scenes.length < sMin || script.scenes.length > sMax) {
    errors.scenes = `Videoda ${sMin}–${sMax} sahne olmalı.`
  }
  const [nMin, nMax] = PROJECT_LIMITS.narration
  const [vMin, vMax] = PROJECT_LIMITS.visual
  script.scenes.forEach((s, i) => {
    const n = chars(s.narration)
    const v = chars(s.visual_description)
    if (n < nMin || n > nMax)
      errors[`scenes.${i + 1}.narration`] = `Seslendirme metni ${nMin}–${nMax} karakter olmalı.`
    if (v < vMin || v > vMax) {
      errors[`scenes.${i + 1}.visual_description`] =
        `Ekranda görünecek şey ${vMin}–${vMax} karakterle anlatılmalı.`
    }
  })
  return errors
}

/** Türkçe küçük harfe çevirme (İ→i, I→ı); uzunluğu korur (K-19). */
export function trFold(text: string): string {
  return text.replace(/İ/g, 'i').replace(/I/g, 'ı').toLocaleLowerCase('tr-TR')
}

/** BR-13 / K-19: yasaklı kelimeyle **başlayan** kelimeler (AC-12.5'te işaretlemek için). */
export function bannedWordsIn(text: string, banned: string[]): string[] {
  const words = text.match(/[\p{L}\p{N}]+/gu) ?? []
  const folded = banned.map(trFold)
  return words.filter((w) => {
    const fw = trFold(w)
    return folded.some((b) => fw.startsWith(b))
  })
}

// --- Yayın metni (BR-07, K-33) — sunucudaki app/rules/caption.py'nin istemci kopyası ---

const HASHTAG = /^#[\p{L}\p{N}\p{M}_]{1,49}$/u
const codePoints = (s: string) => [...s].length

/** Boşluklarla ayrılmış hashtag girişi → liste. */
export function parseHashtags(input: string): string[] {
  return input.split(/\s+/).filter(Boolean)
}

/** Platforma gönderilecek metin: açıklama + (varsa) boşluk + hashtag'ler. */
export function publishText(text: string, hashtags: string[]): string {
  return [text.trim(), ...hashtags].join(' ')
}

export const publishLength = (text: string, hashtags: string[]) =>
  codePoints(publishText(text, hashtags))

/** Alan anahtarları sunucuyla aynı: text, hashtags, hashtags.<i>. */
export function captionErrors(
  text: string,
  hashtags: string[],
  limits: { captionMax: number; maxHashtags: number },
): Record<string, string> {
  const errors: Record<string, string> = {}
  if (!text.trim()) errors.text = 'Paylaşım yazısı boş olamaz.'
  else if (publishLength(text, hashtags) > limits.captionMax)
    errors.text = `Yazı ve etiketler birlikte en fazla ${limits.captionMax} karakter olabilir.`
  const max = Math.min(30, limits.maxHashtags)
  if (hashtags.length > max) errors.hashtags = `En fazla ${max} etiket ekleyebilirsin.`
  const seen = new Set<string>()
  hashtags.forEach((tag, i) => {
    if (!HASHTAG.test(tag)) {
      errors[`hashtags.${i}`] = `“${tag}”: # ile başlayıp 1–49 harf, rakam veya _ içermeli.`
      return
    }
    const key = trFold(tag)
    if (seen.has(key)) errors[`hashtags.${i}`] = `“${tag}” birden fazla kez yazılmış.`
    seen.add(key)
  })
  return errors
}

// --- Seri (FR-16a; K-46) ---------------------------------------------------------------

export const SERIES_LIMITS = { name: [2, 80], pillar: [3, 200] } as const

export interface SeriesDraft {
  name: string
  pillar: string
  social_account_id: string
  days: string[]
  time: string
  language: string
  voice: string
  visual_style: string
  target_duration: string
  approval_mode: string
}

/** İstemci ön doğrulaması; `maxDuration` seçilen hesabın platform sınırıdır (BR-02). */
export function seriesErrors(
  draft: SeriesDraft,
  maxDuration: number | null,
  min: number,
): Record<string, string> {
  const errors: Record<string, string> = {}
  const [nMin, nMax] = SERIES_LIMITS.name
  const name = chars(draft.name.trim())
  if (name < nMin || name > nMax) errors.name = `Planın adı ${nMin}–${nMax} karakter olmalı.`
  const [pMin, pMax] = SERIES_LIMITS.pillar
  const pillar = chars(draft.pillar.trim())
  if (pillar < pMin || pillar > pMax) {
    errors.pillar = `Planın konusu ${pMin}–${pMax} karakter olmalı.`
  }
  if (!draft.social_account_id) errors.social_account_id = 'Paylaşılacak hesabı seç.'
  if (!draft.days.length) errors.days = 'En az bir paylaşım günü seç.'
  if (!/^([01]\d|2[0-3]):[0-5]\d$/.test(draft.time))
    errors.time = 'Paylaşım saatini seç (örnek: 18:00).'
  if (!draft.voice) errors.voice = 'Seslendireni seç.'
  else if (!draft.voice.startsWith(`${draft.language}_`)) {
    errors.voice = 'Seslendiren, video diliyle aynı dilde olmalı.'
  }
  if (!draft.visual_style) errors.visual_style = 'Görüntü tarzını seç.'
  const duration = Number(draft.target_duration)
  const max = maxDuration ?? Infinity
  if (!/^\d+$/.test(draft.target_duration.trim())) {
    errors.target_duration = 'Uzunluğu tam saniye olarak yaz (örnek: 30).'
  } else if (duration < min || duration > max) {
    errors.target_duration = maxDuration
      ? `Bu hesabın platformu için uzunluk ${min}–${maxDuration} saniye olmalı.`
      : `Uzunluk en az ${min} saniye olmalı.`
  }
  return errors
}
