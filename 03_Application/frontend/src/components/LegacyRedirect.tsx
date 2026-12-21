import { Navigate, useLocation, useParams } from 'react-router'

/** Eski adresten yenisine yönlendirir; `:id` parametresi ve sorgu dizesi korunur (K-87). */
export function LegacyRedirect({ to }: { to: string }) {
  const { id } = useParams()
  const { search } = useLocation()
  return <Navigate to={to.replace(':id', id ?? '') + search} replace />
}
