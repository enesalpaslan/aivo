import { describe, expect, it } from 'vitest'
import { emailError, passwordError } from './validation'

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
