import { ApiError } from '../api/client'
import { errorMessage } from '../lib/errorMessages'

export function LoadingState() {
  return (
    <p className="state state-loading" role="status">
      Yükleniyor…
    </p>
  )
}

export function EmptyState({ message }: { message: string }) {
  return <p className="state state-empty">{message}</p>
}

/** Genel hata kutusu (SRS 6.1); iç ayrıntı asla gösterilmez. */
export function ErrorState({ error }: { error: unknown }) {
  const message = error instanceof ApiError ? error.message : errorMessage('INTERNAL_ERROR')
  return (
    <div className="state state-error" role="alert">
      {message}
    </div>
  )
}
