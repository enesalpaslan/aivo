import type { ReactNode } from 'react'
import { Link } from 'react-router'
import { Icon } from './Icon'

/** Sayfa başlığı: isteğe bağlı geri bağlantısı, açıklama ve sağda eylemler. */
export function PageHeader({
  title,
  description,
  actions,
  back,
  status,
}: {
  title: ReactNode
  description?: ReactNode
  actions?: ReactNode
  back?: { to: string; label: string }
  status?: ReactNode
}) {
  return (
    <header className="page-header">
      {back && (
        <Link to={back.to} className="back-link">
          <Icon name="arrowLeft" size={16} />
          {back.label}
        </Link>
      )}
      <div className="page-header-row">
        <div className="page-header-text">
          <h1>
            {title} {status}
          </h1>
          {description && <p className="page-description">{description}</p>}
        </div>
        {actions && <div className="page-actions">{actions}</div>}
      </div>
    </header>
  )
}
