import { describe, expect, it } from 'vitest'
import {
  addDays,
  dayMonth,
  formatTime,
  isDay,
  istanbulDay,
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
