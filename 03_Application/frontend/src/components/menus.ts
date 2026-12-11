/** Rol bazlı menüler (FR-03): ADMIN içerik menülerini görmez. */

export interface MenuItem {
  to: string
  label: string
}

export const BUSINESS_MENU: MenuItem[] = [
  { to: '/', label: 'Pano' },
  { to: '/projeler', label: 'Projeler' },
  { to: '/yayinlar', label: 'Yayınlar' },
  { to: '/seriler', label: 'Seriler' },
  { to: '/onay-bekleyenler', label: 'Onay bekleyenler' },
  { to: '/sosyal-hesaplar', label: 'Sosyal hesaplar' },
  { to: '/bildirimler', label: 'Bildirimler' },
  { to: '/marka-profili', label: 'Marka profili' },
]

// ADMIN yalnızca yönetim ekranlarını görür (FR-03); hesap listesi FR-14 fazında gelir.
export const ADMIN_MENU: MenuItem[] = [{ to: '/yonetim', label: 'Hesaplar' }]
