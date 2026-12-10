import { useState, type FormEvent } from 'react'
import { Link, useNavigate } from 'react-router'
import { ApiError } from '../../api/client'
import { homeFor, useLogin } from '../../auth/session'
import { FormField } from '../../components/FormField'
import { errorMessage } from '../../lib/errorMessages'

/** BR-10 kilidi için kullanıcıya süreyi de söyleyen mesaj. */
function loginErrorText(error: unknown): string {
  if (error instanceof ApiError && error.code === 'ACCOUNT_LOCKED') {
    return 'Hesap 15 dakika kilitlendi. Çok sayıda hatalı giriş yapıldı; 15 dakika sonra tekrar deneyin.'
  }
  return error instanceof ApiError ? error.message : errorMessage('INTERNAL_ERROR')
}

export function LoginPage() {
  const navigate = useNavigate()
  const login = useLogin()
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const serverError = login.error instanceof ApiError ? login.error : null
  const hasFieldErrors = serverError !== null && Object.keys(serverError.fields).length > 0

  function onSubmit(event: FormEvent) {
    event.preventDefault()
    login.mutate(
      { email, password },
      { onSuccess: (data) => void navigate(homeFor(data.user.role), { replace: true }) },
    )
  }

  return (
    <section className="auth-page">
      <h1>Giriş</h1>
      <form onSubmit={onSubmit} noValidate>
        <FormField
          label="E-posta"
          name="email"
          type="email"
          autoComplete="email"
          value={email}
          onChange={(e) => setEmail(e.target.value)}
          error={serverError}
        />
        <FormField
          label="Parola"
          name="password"
          type="password"
          autoComplete="current-password"
          value={password}
          onChange={(e) => setPassword(e.target.value)}
          error={serverError}
        />
        {login.isError && !hasFieldErrors && (
          <div className="state state-error" role="alert">
            {loginErrorText(login.error)}
          </div>
        )}
        <button type="submit" disabled={login.isPending}>
          {login.isPending ? 'Giriş yapılıyor…' : 'Giriş yap'}
        </button>
      </form>
      <p>
        Hesabınız yok mu? <Link to="/kayit">Kayıt olun</Link>
      </p>
    </section>
  )
}
