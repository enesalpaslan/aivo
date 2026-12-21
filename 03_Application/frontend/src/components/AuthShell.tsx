import type { ReactNode } from 'react'
import { Icon } from '../ui/Icon'
import { DemoModeBanner } from './DemoModeBanner'

const BENEFITS = [
  'Markanı bir kez tanıt, her video ona göre hazırlansın.',
  'Yapay zekâ metni, seslendirmeyi ve görüntüleri hazırlar.',
  'YouTube, TikTok ve Instagram’da istediğin saatte paylaş.',
]

/** Girişsiz sayfaların çerçevesi (T21.3): geniş ekranda tanıtım + form, dar ekranda yalnızca form. */
export function AuthShell({
  title,
  subtitle,
  children,
  footer,
}: {
  title: string
  subtitle: string
  children: ReactNode
  footer: ReactNode
}) {
  return (
    <div className="auth-shell">
      <aside className="auth-intro" aria-hidden="true">
        <div className="brand auth-brand">
          <span className="brand-mark">
            <Icon name="video" size={18} />
          </span>
          AIVO
        </div>
        <p className="auth-intro-title">İşletmen için kısa videolar, birkaç dakikada.</p>
        <ul className="auth-benefits">
          {BENEFITS.map((b) => (
            <li key={b}>
              <Icon name="check" size={18} />
              {b}
            </li>
          ))}
        </ul>
      </aside>
      <main className="auth-main">
        <section className="auth-page">
          <DemoModeBanner />
          <div className="brand auth-brand-small">
            <span className="brand-mark" aria-hidden="true">
              <Icon name="video" size={18} />
            </span>
            AIVO
          </div>
          <h1>{title}</h1>
          <p className="auth-subtitle">{subtitle}</p>
          {children}
          <p className="auth-footer">{footer}</p>
        </section>
      </main>
    </div>
  )
}
