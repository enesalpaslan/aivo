import { useState, type CSSProperties } from 'react'
import { NavLink, Outlet, useLocation } from 'react-router'
import { useSystemInfo } from '../api/system'
import { useCurrentUser, useLogout } from '../auth/session'
import { Icon } from '../ui/Icon'
import { DemoModeBanner } from './DemoModeBanner'
import type { MenuItem } from './menus'
import { NotificationBadge } from './NotificationBadge'

function Brand({ to }: { to: string }) {
  return (
    <NavLink to={to} className="brand" aria-label="AIVO ana sayfa">
      <span className="brand-mark" aria-hidden="true">
        <Icon name="video" size={18} />
      </span>
      AIVO
    </NavLink>
  )
}

/**
 * Uygulama kabuğu (T21.2): geniş ekranda yan menü + üst çubuk, dar ekranda üst çubuk +
 * alt menü. Menü tek bir `<nav>`; dar ekranda ikincil maddeler "Daha fazla" ile açılır.
 */
export function Layout({ menu: fullMenu }: { menu: MenuItem[] }) {
  const info = useSystemInfo()
  const menu = fullMenu.filter((item) => !item.requires || info.data?.[item.requires])
  const me = useCurrentUser()
  const logout = useLogout()
  const location = useLocation()
  // "Daha fazla" yalnızca açıldığı sayfada açık kalır; sayfa değişince kendiliğinden kapanır.
  const [moreOpenAt, setMoreOpenAt] = useState<string | null>(null)
  const moreOpen = moreOpenAt === location.pathname
  const home = menu[0].to
  const isBusiness = home === '/'
  const secondary = menu.filter((item) => item.secondary)

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <Brand to={home} />
        <nav aria-label="Ana menü" className={`main-nav${moreOpen ? ' more-open' : ''}`}>
          {moreOpen && (
            <button
              type="button"
              className="nav-backdrop"
              aria-label="Menüyü kapat"
              onClick={() => setMoreOpenAt(null)}
            />
          )}
          <ul>
            {menu.map((item) => {
              const style = item.secondary
                ? ({ '--i': secondary.length - 1 - secondary.indexOf(item) } as CSSProperties)
                : undefined
              return (
                <li
                  key={item.to}
                  className={item.secondary ? 'nav-secondary' : undefined}
                  style={style}
                >
                  <NavLink to={item.to} end={item.to === home} className="nav-link">
                    <Icon name={item.icon} />
                    <span className="nav-full">{item.label}</span>
                    <span className="nav-short" aria-hidden="true">
                      {item.short ?? item.label}
                    </span>
                  </NavLink>
                </li>
              )
            })}
            {secondary.length > 0 && (
              <li>
                <button
                  type="button"
                  className="nav-more"
                  aria-expanded={moreOpen}
                  onClick={() => setMoreOpenAt(moreOpen ? null : location.pathname)}
                >
                  <Icon name={moreOpen ? 'close' : 'more'} />
                  <span>{moreOpen ? 'Kapat' : 'Daha fazla'}</span>
                </button>
              </li>
            )}
          </ul>
        </nav>
      </aside>

      <header className="topbar">
        <Brand to={home} />
        <div className="topbar-spacer" />
        {isBusiness && (
          <NavLink to="/bildirimler" className="icon-button" aria-label="Bildirimler">
            <Icon name="bell" />
            <NotificationBadge />
          </NavLink>
        )}
        <div className="account">
          {me.data && (
            <span className="account-email" data-testid="current-user">
              {me.data.email}
            </span>
          )}
          <button
            type="button"
            className="icon-button"
            onClick={() => logout.mutate()}
            disabled={logout.isPending}
            aria-label="Çıkış yap"
            title="Çıkış yap"
          >
            <Icon name="logout" />
          </button>
        </div>
      </header>

      <div className="notice-area">
        <DemoModeBanner />
      </div>

      <main className="content">
        <Outlet />
      </main>
    </div>
  )
}
