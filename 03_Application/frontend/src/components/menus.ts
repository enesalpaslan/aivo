import type { IconName } from '../ui/Icon'

/** Rol bazlı menüler (FR-03; UI_GLOSSARY §4): ADMIN içerik menülerini görmez. */
export interface MenuItem {
  to: string
  label: string
  /** Dar ekrandaki alt menüde görünen kısa ad. */
  short?: string
  icon: IconName
  /** Dar ekranda alt çubukta değil "Daha fazla" altında gösterilir. */
  secondary?: boolean
}

// "Fikirler" (trend ajanı) Faz 24'te bittiğinde eklenir (CLAUDE.md §4.1: bitmeyen özellik görünmez).
export const BUSINESS_MENU: MenuItem[] = [
  { to: '/', label: 'Ana sayfa', icon: 'home' },
  { to: '/videolar', label: 'Videolarım', short: 'Videolar', icon: 'video' },
  { to: '/paylasimlar', label: 'Paylaşımlar', icon: 'calendar' },
  { to: '/otomatik-planlar', label: 'Otomatik planlar', short: 'Planlar', icon: 'repeat' },
  { to: '/hesaplar', label: 'Bağlı hesaplar', icon: 'link', secondary: true },
  { to: '/markam', label: 'Markam', icon: 'store', secondary: true },
]

export const ADMIN_MENU: MenuItem[] = [{ to: '/yonetim', label: 'Hesaplar', icon: 'users' }]
