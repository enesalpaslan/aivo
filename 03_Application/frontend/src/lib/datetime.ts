// Tüm gösterim ve giriş Europe/Istanbul (C-04, ARCHITECTURE §9); API'ye UTC ISO gider.
// Türkiye 2016'dan beri yaz saati uygulamıyor: ofset sabit +03:00.
const ISTANBUL_OFFSET = '+03:00'
const TIME_ZONE = 'Europe/Istanbul'

const parts = new Intl.DateTimeFormat('tr-TR', {
  timeZone: TIME_ZONE,
  year: 'numeric',
  month: '2-digit',
  day: '2-digit',
  hour: '2-digit',
  minute: '2-digit',
  hourCycle: 'h23',
})

function istanbulParts(iso: string): Record<string, string> | null {
  const date = new Date(iso)
  if (Number.isNaN(date.getTime())) return null
  return Object.fromEntries(parts.formatToParts(date).map((p) => [p.type, p.value]))
}

const human = new Intl.DateTimeFormat('tr-TR', {
  timeZone: TIME_ZONE,
  year: 'numeric',
  month: 'long',
  day: 'numeric',
  weekday: 'long',
})

/** "1 Haziran 2026 Pazartesi, 12:05" (İstanbul; UI_GLOSSARY §1/8, K-95). Geçersiz değerde "—". */
export function formatDateTime(iso: string): string {
  const p = istanbulParts(iso)
  if (!p) return '—'
  const h = Object.fromEntries(human.formatToParts(new Date(iso)).map((x) => [x.type, x.value]))
  return `${h.day} ${h.month} ${h.year} ${h.weekday}, ${p.hour}:${p.minute}`
}

/** `<input type="datetime-local">` değeri (İstanbul) → UTC ISO. */
export function istanbulInputToUtcIso(local: string): string {
  const date = new Date(`${local}:00${ISTANBUL_OFFSET}`)
  if (!/^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}$/.test(local) || Number.isNaN(date.getTime())) {
    throw new Error(`Geçersiz tarih/saat: ${local}`)
  }
  return date.toISOString()
}

/** UTC ISO → `<input type="datetime-local">` değeri (İstanbul). */
export function utcIsoToIstanbulInput(iso: string): string {
  const p = istanbulParts(iso)
  if (!p) throw new Error(`Geçersiz tarih/saat: ${iso}`)
  return `${p.year}-${p.month}-${p.day}T${p.hour}:${p.minute}`
}
