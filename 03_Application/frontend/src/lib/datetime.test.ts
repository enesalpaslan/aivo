import { describe, expect, it } from 'vitest'
import { formatDateTime, istanbulInputToUtcIso, utcIsoToIstanbulInput } from './datetime'

describe('tarih yardımcıları (Europe/Istanbul, C-04)', () => {
  it('UTC zamanı İstanbul saatiyle gösterir', () => {
    expect(formatDateTime('2026-12-31T21:30:00Z')).toBe('1 Ocak 2027 Cuma, 00:30')
    expect(formatDateTime('2026-06-01T09:05:00Z')).toBe('1 Haziran 2026 Pazartesi, 12:05')
  })

  it('İstanbul yerel girişini UTC ISO yapar', () => {
    expect(istanbulInputToUtcIso('2027-01-01T00:30')).toBe('2026-12-31T21:30:00.000Z')
    expect(istanbulInputToUtcIso('2026-06-01T12:00')).toBe('2026-06-01T09:00:00.000Z')
  })

  it('UTC ISO değerini datetime-local alanına İstanbul saatiyle koyar', () => {
    expect(utcIsoToIstanbulInput('2026-12-31T21:30:00Z')).toBe('2027-01-01T00:30')
  })

  it('gidiş-dönüş aynı değeri verir', () => {
    expect(utcIsoToIstanbulInput(istanbulInputToUtcIso('2026-03-15T08:45'))).toBe(
      '2026-03-15T08:45',
    )
  })

  it('geçersiz girdide hata verir', () => {
    expect(() => istanbulInputToUtcIso('yarın')).toThrow()
    expect(formatDateTime('geçersiz')).toBe('—')
  })
})
