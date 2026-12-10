import { describe, expect, it } from 'vitest'
import { bannedWordError, brandProfileErrors, emailError, passwordError } from './validation'

describe('parola kuralı (BR-11)', () => {
  it.each([
    ['Abcdef1', false],
    ['Abcdefg1', true],
    ['A1' + 'b'.repeat(62), true],
    ['A1' + 'b'.repeat(63), false],
    ['abcdefg1', false],
    ['ABCDEFG1', false],
    ['Abcdefgh', false],
    ['Şifreğüş1', true],
    ['Ğ1' + 'ü'.repeat(62), true],
  ])('%s → geçerli: %s', (password, ok) => {
    expect(passwordError(password) === undefined).toBe(ok)
  })
})

describe('e-posta biçimi (FR-01a)', () => {
  it.each([
    ['elif@kahveci.test', true],
    [' elif@kahveci.test ', true],
    ['elifkahveci.test', false],
    ['elif@kahveci', false],
    ['', false],
    ['a'.repeat(64) + '@' + 'b'.repeat(184) + '.test', true],
    ['a'.repeat(64) + '@' + 'b'.repeat(185) + '.test', false],
  ])('%s → geçerli: %s', (email, ok) => {
    expect(emailError(email) === undefined).toBe(ok)
  })
})

describe('marka profili (BR-12)', () => {
  const valid = {
    business_name: 'MK',
    sector: 'RETAIL',
    audience: 'k'.repeat(10),
    tone: 'FRIENDLY',
    cta: '',
  }
  it.each([
    [{}, []],
    [{ business_name: 'M' }, ['business_name']],
    [{ business_name: 'M'.repeat(81) }, ['business_name']],
    [{ business_name: '  M  ' }, ['business_name']],
    [{ audience: 'k'.repeat(9) }, ['audience']],
    [{ audience: 'k'.repeat(301) }, ['audience']],
    [{ cta: 'c'.repeat(80) }, []],
    [{ cta: 'c'.repeat(81) }, ['cta']],
    [{ sector: '', tone: '' }, ['sector', 'tone']],
  ])('%o → %o', (change, fields) => {
    expect(Object.keys(brandProfileErrors({ ...valid, ...change }))).toEqual(fields)
  })

  it.each([
    ['u', false],
    ['uc', true],
    ['u'.repeat(30), true],
    ['u'.repeat(31), false],
    ['çok ucuz', false],
  ])('yasaklı kelime %s → geçerli: %s', (word, ok) => {
    expect(bannedWordError(word, []) === undefined).toBe(ok)
  })

  it('51. kelime eklenemez', () => {
    const fifty = Array.from({ length: 50 }, (_, i) => `k${i}x`)
    expect(bannedWordError('yeni', fifty)).toMatch(/En fazla 50/)
    expect(bannedWordError('yeni', fifty.slice(1))).toBeUndefined()
  })
})
