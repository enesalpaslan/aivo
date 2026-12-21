import { render, screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { createMemoryRouter } from 'react-router'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { setToken } from '../../api/client'
import { remainingLabel } from '../../api/posts'
import App from '../../App'
import { routes } from '../../routes'
import {
  apiError,
  BUSINESS_USER,
  MODA_PROFILE,
  mockApi,
  quota,
  RENDERED_PROJECT,
} from '../../test/fetchMock'

function renderAt(path: string) {
  const router = createMemoryRouter(routes, { initialEntries: [path] })
  render(<App router={router} />)
  return router
}

const POST = {
  id: 11,
  project_id: 7,
  social_account_id: 3,
  platform: 'INSTAGRAM_REELS',
  account_handle: '@modakahve',
  scheduled_at: '2026-12-11T15:00:00Z',
  caption_text: 'V60 ile filtre kahve #kahve',
  status: 'PENDING_APPROVAL',
  attempt_count: 0,
  next_attempt_at: null,
  platform_post_id: null,
  platform_url: null,
  created_at: '2026-12-11T07:00:00Z',
  approval_deadline: '2026-12-11T14:00:00Z',
  approval_seconds_left: 2 * 3600 + 15 * 60 + 20,
}
const BASE = {
  'GET /api/auth/me': { status: 200, body: BUSINESS_USER },
  'GET /api/brand-profile': { status: 200, body: MODA_PROFILE },
  'GET /api/me/quota': quota(1),
}
const DETAIL = {
  ...BASE,
  'GET /api/posts/11': { status: 200, body: { ...POST, attempts: [] } },
  'GET /api/projects/7': { status: 200, body: RENDERED_PROJECT },
  'GET /api/projects/7/video': { status: 200, body: 'mp4' },
}

beforeEach(() => {
  localStorage.clear()
  setToken('tok')
  vi.stubGlobal(
    'URL',
    Object.assign(URL, { createObjectURL: vi.fn(() => 'blob:video-7'), revokeObjectURL: vi.fn() }),
  )
})
afterEach(() => {
  vi.unstubAllGlobals()
  vi.restoreAllMocks()
})

describe('remainingLabel', () => {
  it('biçimler', () => {
    expect(remainingLabel(0)).toBe('Süre doldu')
    expect(remainingLabel(-5)).toBe('Süre doldu')
    expect(remainingLabel(59)).toBe("1 dk'dan az")
    expect(remainingLabel(60)).toBe('1 dk')
    expect(remainingLabel(3600)).toBe('1 sa')
    expect(remainingLabel(8120)).toBe('2 sa 15 dk')
    expect(remainingLabel(26 * 3600 + 60)).toBe('1 gün 2 sa 1 dk')
  })
})

describe('Onay bekleyenler listesi (FR-19a)', () => {
  it('kalan süre ve inceleme bağlantısı', async () => {
    const calls = mockApi({
      ...BASE,
      'GET /api/posts?status=PENDING_APPROVAL': {
        status: 200,
        body: { items: [POST], page: 1, page_size: 20, total: 1 },
      },
    })
    renderAt('/paylasimlar/kontrol')
    const row = await screen.findByTestId('approval-11')
    expect(within(row).getByText('2 sa 15 dk')).toBeTruthy()
    expect(within(row).getByRole('link', { name: 'İzle ve karar ver' }).getAttribute('href')).toBe(
      '/paylasimlar/kontrol/11',
    )
    expect(calls.some((c) => c.key === 'GET /api/posts?status=PENDING_APPROVAL')).toBe(true)
  })

  it('boş liste', async () => {
    mockApi({
      ...BASE,
      'GET /api/posts?status=PENDING_APPROVAL': {
        status: 200,
        body: { items: [], page: 1, page_size: 20, total: 0 },
      },
    })
    renderAt('/paylasimlar/kontrol')
    expect(await screen.findByText('Kontrolünü bekleyen video yok')).toBeTruthy()
  })
})

describe('Video onayı (FR-19a, b)', () => {
  it('video, senaryo, yayın metni, planlanan zaman ve kalan süre; onayla', async () => {
    const calls = mockApi({
      ...DETAIL,
      'POST /api/posts/11/approve': { status: 200, body: { ...POST, status: 'SCHEDULED' } },
    })
    renderAt('/paylasimlar/kontrol/11')
    expect(await screen.findByLabelText('Video önizleme')).toBeTruthy()
    expect(screen.getByText('Filtre kahve rehberi')).toBeTruthy()
    expect(screen.getByText(RENDERED_PROJECT.scenes[0].narration)).toBeTruthy()
    expect(screen.getByText('V60 ile filtre kahve #kahve')).toBeTruthy()
    expect(screen.getByTestId('remaining').textContent).toContain('2 sa 15 dk')
    await userEvent.click(screen.getByRole('button', { name: 'Onayla' }))
    expect(calls.some((c) => c.key === 'POST /api/posts/11/approve')).toBe(true)
  })

  it('ret onay penceresiyle; vazgeçilebilir', async () => {
    const calls = mockApi({
      ...DETAIL,
      'POST /api/posts/11/reject': { status: 200, body: { ...POST, status: 'REJECTED' } },
    })
    renderAt('/paylasimlar/kontrol/11')
    await userEvent.click(await screen.findByRole('button', { name: 'Paylaşma' }))
    const dialog = screen.getByRole('dialog')
    expect(within(dialog).getByText(/sırasından kaldırılır/)).toBeTruthy()
    await userEvent.click(within(dialog).getByRole('button', { name: 'Vazgeç' }))
    expect(screen.queryByRole('dialog')).toBeNull()
    await userEvent.click(screen.getByRole('button', { name: 'Paylaşma' }))
    await userEvent.click(
      within(screen.getByRole('dialog')).getByRole('button', { name: 'Paylaşma' }),
    )
    expect(calls.some((c) => c.key === 'POST /api/posts/11/reject')).toBe(true)
  })

  it('süre doldu hatası Türkçe', async () => {
    mockApi({
      ...DETAIL,
      'POST /api/posts/11/approve': apiError(409, 'APPROVAL_WINDOW_CLOSED'),
    })
    renderAt('/paylasimlar/kontrol/11')
    await userEvent.click(await screen.findByRole('button', { name: 'Onayla' }))
    expect(
      await screen.findByText('Bu videonun kontrol süresi doldu; video paylaşılmayacak.'),
    ).toBeTruthy()
  })

  it('onay beklemeyen videoda düğme yok', async () => {
    mockApi({
      ...DETAIL,
      'GET /api/posts/11': {
        status: 200,
        body: { ...POST, status: 'EXPIRED', approval_deadline: null, attempts: [] },
      },
    })
    renderAt('/paylasimlar/kontrol/11')
    expect(await screen.findByText(/Kontrol süresi geçti; video paylaşılmadı/)).toBeTruthy()
    expect(screen.queryByRole('button', { name: 'Onayla' })).toBeNull()
    expect(screen.queryByTestId('remaining')).toBeNull()
  })
})
