import type { ReactNode } from 'react'
import { ApiError } from '../api/client'
import { errorMessage } from '../lib/errorMessages'
import { ButtonLink } from '../ui/Button'
import { Icon, type IconName } from '../ui/Icon'

export function LoadingState({ label = 'Yükleniyor…' }: { label?: string }) {
  return (
    <p className="state state-loading" role="status">
      <span className="spinner" aria-hidden="true" />
      {label}
    </p>
  )
}

/**
 * Boş durum (UI_GLOSSARY §1.7: bir sonraki adımı söyler). Yalnızca `message` verilirse
 * sade tek satır; `title` verilirse simgeli, ortalanmış kutu ve isteğe bağlı eylem.
 */
export function EmptyState({
  message,
  title,
  icon = 'sparkles',
  action,
}: {
  message: string
  title?: string
  icon?: IconName
  action?: ReactNode
}) {
  if (!title) return <p className="state state-empty">{message}</p>
  return (
    <div className="empty-state">
      <span className="empty-state-icon" aria-hidden="true">
        <Icon name={icon} size={26} />
      </span>
      <h2>{title}</h2>
      <p>{message}</p>
      {action}
    </div>
  )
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

/** Ayrıntı sayfası yüklenemediğinde (ör. silinmiş kayıt) hata + listeye dönüş yolu. */
export function PageLoadError({
  error,
  backTo,
  backLabel,
}: {
  error: unknown
  backTo: string
  backLabel: string
}) {
  return (
    <section className="page-load-error">
      <ErrorState error={error} />
      <ButtonLink to={backTo} variant="secondary" icon="arrowLeft">
        {backLabel}
      </ButtonLink>
    </section>
  )
}
