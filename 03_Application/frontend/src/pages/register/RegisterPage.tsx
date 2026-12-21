import { useMutation } from '@tanstack/react-query'
import { useState, type FormEvent } from 'react'
import { Link, useNavigate } from 'react-router'
import { apiFetch, ApiError } from '../../api/client'
import { homeFor, useLogin, type CurrentUser } from '../../auth/session'
import { AuthShell } from '../../components/AuthShell'
import { FormField } from '../../components/FormField'
import { emailError, PASSWORD_HINT, passwordError } from '../../lib/validation'

/** FR-01: kayıt; başarıda aynı bilgilerle giriş yapılır (MT-02 adım 2, K-15). */
export function RegisterPage() {
  const navigate = useNavigate()
  const login = useLogin()
  const register = useMutation({
    mutationFn: (body: { email: string; password: string }) =>
      apiFetch<CurrentUser>('/api/auth/register', { method: 'POST', body }),
  })
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [checked, setChecked] = useState(false)

  const clientErrors = checked
    ? { email: emailError(email), password: passwordError(password) }
    : { email: undefined, password: undefined }
  const serverError = register.error instanceof ApiError ? register.error : null
  const generalError =
    login.error ?? (serverError && !Object.keys(serverError.fields).length ? serverError : null)

  function onSubmit(event: FormEvent) {
    event.preventDefault()
    setChecked(true)
    if (emailError(email) || passwordError(password)) return
    register.mutate(
      { email, password },
      {
        onSuccess: () =>
          login.mutate(
            { email, password },
            { onSuccess: (data) => void navigate(homeFor(data.user.role), { replace: true }) },
          ),
      },
    )
  }

  const busy = register.isPending || login.isPending
  return (
    <AuthShell
      title="Hesabını oluştur"
      subtitle="Ücretsiz planda her ay 10 video hazırlayabilirsin. Kredi kartı gerekmez."
      footer={
        <>
          Zaten hesabın var mı? <Link to="/giris">Giriş yap</Link>
        </>
      }
    >
      <form onSubmit={onSubmit} noValidate>
        <FormField
          label="E-posta"
          name="email"
          type="email"
          autoComplete="email"
          value={email}
          onChange={(e) => setEmail(e.target.value)}
          message={clientErrors.email}
          error={serverError}
        />
        <FormField
          label="Parola"
          name="password"
          type="password"
          autoComplete="new-password"
          hint={PASSWORD_HINT}
          value={password}
          onChange={(e) => setPassword(e.target.value)}
          message={clientErrors.password}
          error={serverError}
        />
        {generalError && (
          <div className="state state-error" role="alert">
            {generalError instanceof ApiError ? generalError.message : String(generalError)}
          </div>
        )}
        <button type="submit" disabled={busy}>
          {busy ? 'Hesabın oluşturuluyor…' : 'Ücretsiz hesap oluştur'}
        </button>
      </form>
    </AuthShell>
  )
}
