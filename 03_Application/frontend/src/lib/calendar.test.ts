import { describe, expect, it } from 'vitest'
import {
  addDays,
  dayMonth,
  formatTime,
  isDay,
  istanbulDay,
  nextProducedSlot,
  weekDays,
  weekRangeLabel,
  weekStart,
  weekdayName,
} from './calendar'

describe('paylaşım takvimi günleri (C-04)', () => {
  it('İstanbul günü UTC gün sınırından farklı olabilir', () => {
    expect(istanbulDay('2027-01-10T20:59:00Z')).toBe('2027-01-10')
    expect(istanbulDay('2027-01-10T21:00:00Z')).toBe('2027-01-11')
    expect(formatTime('2027-01-10T21:05:00Z')).toBe('00:05')
  })

  it('hafta pazartesi başlar; ay ve yıl geçişleri', () => {
    expect(weekStart('2027-01-11')).toBe('2027-01-11') // pazartesi
    expect(weekStart('2027-01-17')).toBe('2027-01-11') // pazar
    expect(weekStart('2027-01-01')).toBe('2026-12-28')
    expect(addDays('2026-12-31', 1)).toBe('2027-01-01')
    expect(weekDays('2026-12-28')).toHaveLength(7)
    expect(weekDays('2026-12-28')[6]).toBe('2027-01-03')
  })

  it('etiketler Türkçe', () => {
    expect(weekdayName('2027-01-11')).toBe('Pazartesi')
    expect(dayMonth('2027-01-11')).toBe('11 Ocak')
    expect(weekRangeLabel('2027-01-11')).toBe('11 – 17 Ocak 2027')
    expect(weekRangeLabel('2027-01-25')).toBe('25 – 31 Ocak 2027')
    expect(weekRangeLabel('2027-02-22')).toBe('22 – 28 Şubat 2027')
    expect(weekRangeLabel('2027-03-29')).toBe('29 Mart – 4 Nisan 2027')
    expect(weekRangeLabel('2026-12-28')).toBe('28 Aralık 2026 – 3 Ocak 2027')
  })

  it('gün doğrulaması', () => {
    expect(isDay('2027-01-11')).toBe(true)
    expect(isDay('2027-1-11')).toBe(false)
    expect(isDay('bozuk')).toBe(false)
    expect(isDay(null)).toBe(false)
  })
})

describe('nextProducedSlot (BR-16)', () => {
  it('üretim zamanı geçmemiş ilk slotu bulur', () => {
    // 2027-01-11 pazartesi 10:00 İstanbul (07:00Z); plan Pzt + Per 18:00
    const now = new Date('2027-01-11T07:00:00Z')
    const next = nextProducedSlot(['MON', 'THU'], '18:00', now)
    // Pazartesi 18:00'in üretimi Pazar 18:00'de geçti → Perşembe
    expect(next?.slot.toISOString()).toBe('2027-01-14T15:00:00.000Z')
    expect(next?.production.toISOString()).toBe('2027-01-13T15:00:00.000Z')
  })

  it('sınır: üretim zamanı tam şimdiyse sonraki slot; gün/saat yoksa null', () => {
    const now = new Date('2027-01-13T15:00:00Z')
    expect(nextProducedSlot(['THU'], '18:00', now)?.slot.toISOString()).toBe(
      '2027-01-21T15:00:00.000Z',
    )
    expect(nextProducedSlot([], '18:00', now)).toBeNull()
    expect(nextProducedSlot(['THU'], '', now)).toBeNull()
  })
})
