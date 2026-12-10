import { useEffect, useRef } from 'react'
import { Link, useNavigate, useSearchParams } from 'react-router'
import { ApiError } from '../../api/client'
import { useCompleteConnect } from '../../api/socialAccounts'
import { LoadingState } from '../../components/StateViews'

/** UC-01 hata akışları için ekran metinleri (K-35). */
function failureMessage(error: unknown): string {
  if (!(error instanceof ApiError)) return 'Bağlantı tamamlanamadı; lütfen tekrar deneyin.'
  if (error.code === 'ACCOUNT_ALREADY_CONNECTED') return error.message
  if (error.code === 'INTERNAL_ERROR' || error.code === 'NETWORK_ERROR')
    return 'Platforma şu an ulaşılamıyor; lütfen daha sonra tekrar deneyin.'
  return 'Bağlantı doğrulanamadı; lütfen bağlamayı yeniden başlatın.'
}

/** Platformun geri döndüğü sayfa: `?code&state` veya `?error=access_denied`. */
export function ConnectCallbackPage() {
  const [params] = useSearchParams()
  const navigate = useNavigate()
  const complete = useCompleteConnect()
  const code = params.get('code')
  const state = params.get('state')
  const denied = params.has('error') || !code || !state
  const started = useRef(false)

  useEffect(() => {
    // Tek kullanımlık state: StrictMode'daki çift çalıştırmada ikinci istek gitmez.
    if (denied || started.current) return
    started.current = true
    complete.mutate(
      { code, state },
      {
        onSuccess: (account) =>
          navigate('/sosyal-hesaplar', { replace: true, state: { connected: account.handle } }),
      },
    )
  }, [denied, code, state, complete, navigate])

  let body = <LoadingState />
  if (denied)
    body = (
      <p className="state state-error" role="alert">
        Bağlantı iptal edildi.
      </p>
    )
  else if (complete.isError)
    body = (
      <p className="state state-error" role="alert">
        {failureMessage(complete.error)}
      </p>
    )

  return (
    <section>
      <h1>Hesap bağlama</h1>
      {body}
      {(denied || complete.isError) && <Link to="/sosyal-hesaplar">Sosyal hesaplara dön</Link>}
    </section>
  )
}
