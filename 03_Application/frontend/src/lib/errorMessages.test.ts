import { describe, expect, it } from 'vitest'
import srs from '../../../../01_Requirements/src/SRS_v2.0.md?raw'
import { ERROR_MESSAGES, errorMessage } from './errorMessages'

// SRS v2.0 6.5 tablosundaki tüm kodlar (backend testiyle aynı kaynak; T22.5).
function srsErrorCodes(): string[] {
  const section = srs.slice(srs.indexOf('### 6.5.'), srs.indexOf('## 7.'))
  const codes: string[] = []
  for (const line of section.split('\n')) {
    const m = /^\|\s*([A-Z_][A-Z_, ]+?)\s*(?:\*\*\(v2\.0\)\*\*\s*)?\|\s*\d{3}\s*\|/.exec(line)
    if (m) codes.push(...m[1].split(',').map((c) => c.trim()))
  }
  return codes
}

describe('hata mesajı sözlüğü (SRS 6.1, 6.5)', () => {
  it('SRS 6.5 tablosundaki 37 kodun hepsi için Türkçe mesaj var', () => {
    const codes = srsErrorCodes()
    expect(codes).toHaveLength(37)
    for (const code of codes) {
      expect(ERROR_MESSAGES[code], code).toMatch(/^[A-ZÇĞİÖŞÜ].*\.$/)
    }
  })

  it('bilinmeyen kod için genel mesaj döner', () => {
    expect(errorMessage('OLMAYAN_KOD')).toBe(ERROR_MESSAGES.INTERNAL_ERROR)
  })

  it('ağ hatası için ayrı mesaj vardır', () => {
    expect(errorMessage('NETWORK_ERROR')).toContain('Sunucuya ulaşılamadı')
  })
})
