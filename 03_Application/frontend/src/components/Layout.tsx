import { NavLink, Outlet } from 'react-router'
import { useCurrentUser, useLogout } from '../auth/session'
import type { MenuItem } from './menus'
import { NotificationBadge } from './NotificationBadge'

export function Layout({ menu }: { menu: MenuItem[] }) {
  const me = useCurrentUser()
  const logout = useLogout()
  const home = menu[0].to
  return (
    <div className="layout">
      <header className="topbar">
        <NavLink to={home} className="brand">
          AIVO
        </NavLink>
        <nav aria-label="Ana menü">
          <ul>
            {menu.map((item) => (
              <li key={item.to}>
                <NavLink to={item.to} end={item.to === home}>
                  {item.label}
                  {item.to === '/bildirimler' && <NotificationBadge />}
                </NavLink>
              </li>
            ))}
          </ul>
        </nav>
        <div className="account">
          {me.data && <span data-testid="current-user">{me.data.email}</span>}
          <button
            type="button"
            className="link-button"
            onClick={() => logout.mutate()}
            disabled={logout.isPending}
          >
            Çıkış
          </button>
        </div>
      </header>
      <main className="content">
        <Outlet />
      </main>
    </div>
  )
}
