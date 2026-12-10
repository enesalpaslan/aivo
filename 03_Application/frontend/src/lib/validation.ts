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
