// Haftalık paylaşım takvimi için takvim günü hesapları (Europe/Istanbul, C-04).
// Günler 'YYYY-MM-DD' metni olarak taşınır; gün aritmetiği UTC gece yarısında yapılır.

const dayParts = new Intl.DateTimeFormat('en-CA', {
  timeZone: 'Europe/Istanbul',
  year: 'numeric',
  month: '2-digit',
  day: '2-digit',
})

const timeFormat = new Intl.DateTimeFormat('tr-TR', {
  timeZone: 'Europe/Istanbul',
  hour: '2-digit',
  minute: '2-digit',
  hourCycle: 'h23',
})

const weekdayFormat = new Intl.DateTimeFormat('tr-TR', { timeZone: 'UTC', weekday: 'long' })
const dayMonthFormat = new Intl.DateTimeFormat('tr-TR', {
  timeZone: 'UTC',
  day: 'numeric',
  month: 'long',
})

const DAY_RE = /^\d{4}-\d{2}-\d{2}$/

function toUtc(day: string): Date {
  return new Date(`${day}T00:00:00Z`)
}

/** Geçerli bir 'YYYY-MM-DD' günü mü? */
export function isDay(value: string | null | undefined): value is string {
  return !!value && DAY_RE.test(value) && !Number.isNaN(toUtc(value).getTime())
}

/** Anın İstanbul'daki takvim günü. */
export function istanbulDay(at: Date | string): string {
  return dayParts.format(typeof at === 'string' ? new Date(at) : at)
}

export function addDays(day: string, n: number): string {
  const d = toUtc(day)
  d.setUTCDate(d.getUTCDate() + n)
  return d.toISOString().slice(0, 10)
}

/** Günün içinde bulunduğu haftanın pazartesisi. */
export function weekStart(day: string): string {
  const weekday = (toUtc(day).getUTCDay() + 6) % 7 // pazartesi = 0
  return addDays(day, -weekday)
}

export function weekDays(start: string): string[] {
  return Array.from({ length: 7 }, (_, i) => addDays(start, i))
}

/** "12:00" (İstanbul). */
export function formatTime(iso: string): string {
  return timeFormat.format(new Date(iso))
}

/** "Pazartesi" */
export function weekdayName(day: string): string {
  return weekdayFormat.format(toUtc(day))
}

/** "11 Ocak" */
export function dayMonth(day: string): string {
  return dayMonthFormat.format(toUtc(day))
}

/** "11 – 17 Ocak 2027" veya ay/yıl değişiyorsa "29 Aralık 2026 – 4 Ocak 2027". */
export function weekRangeLabel(start: string): string {
  const end = addDays(start, 6)
  const [sy, ey] = [start.slice(0, 4), end.slice(0, 4)]
  const sameMonth = start.slice(0, 7) === end.slice(0, 7)
  if (sameMonth) return `${Number(start.slice(8))} – ${dayMonth(end)} ${ey}`
  if (sy === ey) return `${dayMonth(start)} – ${dayMonth(end)} ${ey}`
  return `${dayMonth(start)} ${sy} – ${dayMonth(end)} ${ey}`
}
