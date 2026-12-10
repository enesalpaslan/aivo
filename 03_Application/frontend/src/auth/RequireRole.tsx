import { Navigate, Outlet } from 'react-router'
import { getToken, setToken, ApiError } from '../api/client'
import { ErrorState, LoadingState } from '../components/StateViews'
import { homeFor, useCurrentUser, type Role } from './session'

/** Korumalı rota: giriş yoksa /giris, başka rolse o rolün ana sayfası (FR-03). */
export function RequireRole({ role }: { role: Role }) {
  const me = useCurrentUser()
  if (getToken() === null) return <Navigate to="/giris" replace />
  if (me.isPending) return <LoadingState />
  if (me.isError) {
    if (me.error instanceof ApiError && me.error.code === 'ACCOUNT_SUSPENDED') setToken(null)
    return (
      <main className="content">
        <ErrorState error={me.error} />
        <p>
          <a href="/giris">Giriş sayfasına dön</a>
        </p>
      </main>
    )
  }
  if (me.data.role !== role) return <Navigate to={homeFor(me.data.role)} replace />
  return <Outlet />
}

/** Giriş/kayıt sayfaları: zaten giriş yapılmışsa rolün ana sayfasına gönderir. */
export function RedirectIfLoggedIn() {
  const me = useCurrentUser()
  if (getToken() !== null && me.data) return <Navigate to={homeFor(me.data.role)} replace />
  return <Outlet />
}
