import type { ReactNode } from 'react'

/** İçerik kutusu: isteğe bağlı başlık, açıklama ve sağ üstte eylemler. */
export function Card({
  title,
  description,
  actions,
  children,
  className,
  as: Tag = 'section',
  'aria-label': ariaLabel,
}: {
  title?: ReactNode
  description?: ReactNode
  actions?: ReactNode
  children?: ReactNode
  className?: string
  as?: 'section' | 'div' | 'article'
  'aria-label'?: string
}) {
  return (
    <Tag className={['card', className].filter(Boolean).join(' ')} aria-label={ariaLabel}>
      {(title || actions) && (
        <header className="card-head">
          <div>
            {title && <h2 className="card-title">{title}</h2>}
            {description && <p className="card-description">{description}</p>}
          </div>
          {actions && <div className="card-actions">{actions}</div>}
        </header>
      )}
      {children}
    </Tag>
  )
}
