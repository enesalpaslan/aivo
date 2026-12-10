import { NavLink, Outlet } from 'react-router'

const MENU = [
  { to: '/', label: 'Pano' },
  { to: '/projeler', label: 'Projeler' },
  { to: '/seriler', label: 'Seriler' },
  { to: '/onay-bekleyenler', label: 'Onay bekleyenler' },
  { to: '/sosyal-hesaplar', label: 'Sosyal hesaplar' },
  { to: '/bildirimler', label: 'Bildirimler' },
  { to: '/marka-profili', label: 'Marka profili' },
]

export function Layout() {
  return (
    <div className="layout">
      <header className="topbar">
        <NavLink to="/" className="brand">
          AIVO
        </NavLink>
        <nav aria-label="Ana menü">
          <ul>
            {MENU.map((item) => (
              <li key={item.to}>
                <NavLink to={item.to} end={item.to === '/'}>
                  {item.label}
                </NavLink>
              </li>
            ))}
          </ul>
        </nav>
      </header>
      <main className="content">
        <Outlet />
      </main>
    </div>
  )
}
