import { render, screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { createMemoryRouter } from 'react-router'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { setToken } from '../../api/client'
import { notificationLink, type AppNotification } from '../../api/notifications'
import App from '../../App'
import { routes } from '../../routes'
import { BUSINESS_USER, MODA_PROFILE, mockApi, quota, RENDERED_PROJECT } from '../../test/fetchMock'

function renderAt(path: string) {
  const router = createMemoryRouter(routes, { initialEntries: [path] })
  render(<App router={router} />)
  return router
}

const n = (id: number, type: string, kind: string, related: number, read = false) => ({
  id,
  type,
  related_id: related,
  related_kind: kind,
  created_at: '2026-12-11T10:00:00Z',
  read_at: read ? '2026-12-11T10:05:00Z' : null,
})
const ITEMS = [
  n(3, 'APPROVAL_REQUIRED', 'post', 11),
  n(2, 'SERIES_PAUSED_BY_SYSTEM', 'series', 5),
  n(1, 'RENDER_SUCCEEDED', 'project', 7, true),
]
const page = (items: unknown[], unread: number, total = items.length, p = 1) => ({
  status: 200,
  body: { items, unread_count: unread, page: p, page_size: 20, total },
})
const BASE = {
  'GET /api/auth/me': { status: 200, body: BUSINESS_USER },
  'GET /api/brand-profile': { status: 200, body: MODA_PROFILE },
  'GET /api/me/quota': quota(3),
  'GET /api/health': { status: 200, body: { status: 'ok' } },
}

beforeEach(() => {
  localStorage.clear()
  setToken('tok')
})
afterEach(() => {
  vi.unstubAllGlobals()
  vi.restoreAllMocks()
})

describe('notificationLink', () => {
  it('türüne göre ilgili sayfa', () => {
    const link = (type: string, kind: string) =>
      notificationLink(n(1, type, kind, 9) as AppNotification)
    expect(link('RENDER_FAILED', 'project')).toBe('/videolar/9')
    expect(link('APPROVAL_REQUIRED', 'post')).toBe('/paylasimlar/kontrol/9')
    expect(link('POST_FAILED', 'post')).toBe('/paylasimlar/9')
    expect(link('SERIES_RUN_SKIPPED', 'series')).toBe('/otomatik-planlar/9')
    expect(link('ACCOUNT_RECONNECT_REQUIRED', 'account')).toBe('/hesaplar') // FR-22(b)
    expect(link('TREND_COMPLETED', 'trend')).toBe('/fikirler?rapor=9') // FR-23(g)
  })
})

describe('Bildirimler (FR-13b, c)', () => {
  it('üst çubukta okunmamış sayısı; liste ve bağlantılar', async () => {
    mockApi({ ...BASE, 'GET /api/notifications': page(ITEMS, 2) })
    renderAt('/bildirimler')
    await screen.findByTestId('notification-3')
    // zil üst çubukta (UI_GLOSSARY §4.1)
    const nav = document.querySelector<HTMLElement>('header.topbar') ?? document.body
    expect(await within(nav).findByLabelText('2 okunmamış bildirim')).toHaveTextContent('2')
    const approval = await screen.findByTestId('notification-3')
    const link = within(approval).getByRole('link', { name: /paylaşılmadan önce kontrol et/ })
    expect(link.getAttribute('href')).toBe('/paylasimlar/kontrol/11')
    expect(within(approval).getByRole('button', { name: 'Okundu işaretle' })).toBeTruthy()
    const read = screen.getByTestId('notification-1')
    expect(within(read).queryByRole('button')).toBeNull()
    expect(within(read).getByRole('link').getAttribute('href')).toBe('/videolar/7')
  })

  it('okundu işaretle isteği; sayaç sıfırda rozet yok', async () => {
    let unread = 2
    const calls = mockApi({
      ...BASE,
      'GET /api/notifications': () => page(ITEMS, unread),
      'POST /api/notifications/3/read': () => {
        unread = 1
        return { status: 200, body: { ...ITEMS[0], read_at: '2026-12-11T10:06:00Z' } }
      },
    })
    renderAt('/bildirimler')
    const item = await screen.findByTestId('notification-3')
    await userEvent.click(within(item).getByRole('button', { name: 'Okundu işaretle' }))
    expect(calls.some((c) => c.key === 'POST /api/notifications/3/read')).toBe(true)
    expect(await screen.findByLabelText('1 okunmamış bildirim')).toBeTruthy()
  })

  it('boş liste, rozet gösterilmez', async () => {
    mockApi({ ...BASE, 'GET /api/notifications': page([], 0) })
    renderAt('/bildirimler')
    expect(await screen.findByText('Henüz bildirim yok')).toBeTruthy()
    expect(screen.queryByLabelText(/okunmamış bildirim/)).toBeNull()
    expect(screen.queryByRole('button', { name: 'Sonraki' })).toBeNull()
  })

  it('sayfalama', async () => {
    const calls = mockApi({
      ...BASE,
      'GET /api/notifications': page(ITEMS, 0, 23),
      'GET /api/notifications?page=2': page([n(9, 'POST_PUBLISHED', 'post', 4, true)], 0, 23, 2),
    })
    renderAt('/bildirimler')
    expect(await screen.findByText('Sayfa 1 / 2')).toBeTruthy()
    await userEvent.click(screen.getByRole('button', { name: 'Sonraki' }))
    expect(await screen.findByTestId('notification-9')).toBeTruthy()
    expect(calls.some((c) => c.key === 'GET /api/notifications?page=2')).toBe(true)
  })
})

describe('Pano (SRS 6.1)', () => {
  const post = (id: number, at: string, status: string, extra = {}) => ({
    id,
    project_id: 7,
    social_account_id: 3,
    platform: 'INSTAGRAM_REELS',
    account_handle: '@modakahve',
    scheduled_at: at,
    caption_text: 'x',
    status,
    attempt_count: 0,
    next_attempt_at: null,
    platform_post_id: null,
    platform_url: null,
    created_at: '2026-12-11T07:00:00Z',
    ...extra,
  })
  const list = (items: unknown[]) => ({
    status: 200,
    body: { items, page: 1, page_size: 20, total: items.length },
  })

  it('kota, onay bekleyenler, yaklaşan yayınlar (en yakın önce), projeler, seriler', async () => {
    mockApi({
      ...BASE,
      'GET /api/notifications': page([], 0),
      'GET /api/posts?status=PENDING_APPROVAL': list([
        post(11, '2026-12-18T15:00:00Z', 'PENDING_APPROVAL', { approval_seconds_left: 3600 }),
      ]),
      'GET /api/posts?status=SCHEDULED': list([
        post(21, '2026-12-25T15:00:00Z', 'SCHEDULED'),
        post(20, '2026-12-15T15:00:00Z', 'SCHEDULED'),
      ]),
      'GET /api/projects': list([RENDERED_PROJECT]),
      'GET /api/series': {
        status: 200,
        body: [{ id: 5, name: 'Demleme Salıları', status: 'ACTIVE' }],
      },
    })
    renderAt('/')
    expect(await screen.findByTestId('dash-quota')).toHaveTextContent('7 video hakkın kaldı')
    expect(screen.getByTestId('dash-quota')).toHaveTextContent('Bu ay 10 hakkından 3 tanesini')
    expect(
      screen.getByRole('progressbar', { name: 'Bu ay kullanılan video hakkı' }),
    ).toHaveAttribute('aria-valuenow', '3')
    const approvals = await screen.findByTestId('dash-approvals')
    expect(await within(approvals).findByText(/Karar için kalan 1 sa/)).toBeTruthy()
    const upcoming = screen.getByTestId('dash-upcoming')
    await within(upcoming).findAllByRole('link')
    expect(
      within(upcoming)
        .getAllByRole('link')
        .map((a) => a.getAttribute('href')),
    ).toEqual(['/paylasimlar/20', '/paylasimlar/21'])
    expect(await screen.findByText('Filtre kahve rehberi')).toBeTruthy()
    expect(within(screen.getByTestId('dash-projects')).getByText('Video hazır')).toBeTruthy()
    expect(await screen.findByRole('link', { name: 'Demleme Salıları' })).toBeTruthy()
  })

  it('boş durumlar', async () => {
    mockApi({
      ...BASE,
      'GET /api/notifications': page([], 0),
      'GET /api/posts?status=PENDING_APPROVAL': list([]),
      'GET /api/posts?status=SCHEDULED': list([]),
      'GET /api/projects': list([]),
      'GET /api/series': { status: 200, body: [] },
    })
    renderAt('/')
    expect(await screen.findByText('Kontrolünü bekleyen video yok.')).toBeTruthy()
    expect(await screen.findByText(/Zamanlanmış paylaşım yok/)).toBeTruthy()
    expect(await screen.findByRole('link', { name: 'Plan oluştur' })).toBeTruthy()
    // Hiç video yoksa son videolar kartı ilk videoya yönlendirir.
    expect(screen.getAllByRole('link', { name: 'İlk videonu oluştur' })[0]).toHaveAttribute(
      'href',
      '/videolar/yeni',
    )
  })
})
