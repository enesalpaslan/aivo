import { render, screen, within } from '@testing-library/react'
import { createMemoryRouter } from 'react-router'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { setToken } from '../../api/client'
import App from '../../App'
import { routes } from '../../routes'
import { BUSINESS_USER, MODA_PROFILE, mockApi } from '../../test/fetchMock'

function renderAt(path: string) {
  const router = createMemoryRouter(routes, { initialEntries: [path] })
  render(<App router={router} />)
  return router
}

const projects = (total: number) => ({
  status: 200,
  body: {
    items: total
      ? [
          {
            id: 7,
            topic: 'Kış kampanyası',
            script_title: null,
            status: 'DRAFT',
            target_platforms: ['TIKTOK'],
            language: 'TR',
            visual_style: 'REALISTIC',
            target_duration: 30,
            created_at: '2026-12-20T10:00:00Z',
            updated_at: '2026-12-20T10:00:00Z',
          },
        ]
      : [],
    page: 1,
    page_size: 20,
    total,
  },
})
const ACCOUNT = {
  id: 3,
  platform: 'YOUTUBE_SHORTS',
  handle: '@modakahve',
  status: 'ACTIVE',
  token_expires_at: '2027-01-20T10:00:00Z',
  created_at: '2026-12-20T10:00:00Z',
}
const empty = { status: 200, body: { items: [], page: 1, page_size: 20, total: 0 } }

function setup({
  profile = true,
  accounts = 0,
  videos = 0,
}: {
  profile?: boolean
  accounts?: number
  videos?: number
}) {
  mockApi({
    'GET /api/auth/me': { status: 200, body: BUSINESS_USER },
    'GET /api/brand-profile': { status: 200, body: profile ? MODA_PROFILE : null },
    'GET /api/social-accounts': { status: 200, body: accounts ? [ACCOUNT] : [] },
    'GET /api/projects': projects(videos),
    'GET /api/health': { status: 200, body: { status: 'ok' } },
    'GET /api/me/quota': {
      status: 200,
      body: { plan: 'FREE', used: 1, limit: 10, period_start: '2026-12-01' },
    },
    'GET /api/posts?status=PENDING_APPROVAL': empty,
    'GET /api/posts?status=SCHEDULED': empty,
    'GET /api/series': { status: 200, body: [] },
    'GET /api/notifications': {
      status: 200,
      body: { items: [], page: 1, page_size: 20, total: 0, unread_count: 0 },
    },
  })
}

beforeEach(() => {
  localStorage.clear()
  setToken('tok')
})
afterEach(() => vi.unstubAllGlobals())

async function guide() {
  return screen.findByRole('region', { name: /Başlarken: 3 adımda ilk videon/ })
}

describe('ilk kurulum rehberi (FR-25b)', () => {
  it('yeni hesap: 0/3, ilk adım vurgulu, video adımı marka bekliyor; pano kartları yok', async () => {
    setup({ profile: false })
    renderAt('/')
    expect(await screen.findByRole('heading', { name: 'Hoş geldin', level: 1 })).toBeTruthy()
    const g = await guide()
    expect(g).toHaveTextContent('0 / 3 adım tamamlandı')
    const steps = within(g).getAllByRole('listitem')
    expect(steps[0]).toHaveClass('guide-step-current')
    expect(within(steps[0]).getByRole('link', { name: 'Markanı tanıt' })).toHaveAttribute(
      'href',
      '/markam',
    )
    expect(within(steps[1]).getByRole('link', { name: 'Hesap bağla' })).toHaveAttribute(
      'href',
      '/hesaplar',
    )
    expect(within(steps[2]).queryByRole('link')).toBeNull()
    expect(steps[2]).toHaveTextContent('Önce markanı tanıtmalısın.')
    expect(screen.queryByTestId('dash-quota')).toBeNull()
    expect(screen.queryByRole('link', { name: 'Yeni video' })).toBeNull()
  })

  it('marka var, hesap yok: 1/3, ikinci adım vurgulu, birinci tamamlandı', async () => {
    setup({ profile: true })
    renderAt('/')
    const g = await guide()
    expect(g).toHaveTextContent('1 / 3 adım tamamlandı')
    const steps = within(g).getAllByRole('listitem')
    expect(steps[0]).toHaveClass('guide-step-done')
    expect(steps[0]).toHaveTextContent('Tamamlandı')
    expect(steps[1]).toHaveClass('guide-step-current')
    expect(within(steps[2]).getByRole('link', { name: 'Video oluştur' })).toHaveAttribute(
      'href',
      '/videolar/yeni',
    )
    expect(screen.getByRole('progressbar', { name: 'Kurulum ilerlemesi' })).toHaveAttribute(
      'aria-valuenow',
      '1',
    )
    expect(await screen.findByTestId('dash-quota')).toBeTruthy()
  })

  it('hesap atlanıp video oluşturulmuşsa 2/3 ve hesap adımı sırada', async () => {
    setup({ profile: true, videos: 1 })
    renderAt('/')
    const g = await guide()
    expect(g).toHaveTextContent('2 / 3 adım tamamlandı')
    expect(within(g).getAllByRole('listitem')[1]).toHaveClass('guide-step-current')
  })

  it('üç adım tamamlanınca rehber gizlenir', async () => {
    setup({ profile: true, accounts: 1, videos: 1 })
    renderAt('/')
    expect(await screen.findByRole('heading', { name: 'Merhaba, Moda Kahve' })).toBeTruthy()
    expect(await screen.findByText('Kış kampanyası')).toBeTruthy()
    expect(screen.queryByRole('region', { name: /Başlarken/ })).toBeNull()
    expect(screen.getByRole('link', { name: 'Yeni video' })).toHaveAttribute(
      'href',
      '/videolar/yeni',
    )
    expect(within(screen.getByTestId('dash-projects')).getByText('Metin bekliyor')).toBeTruthy()
  })
})
