import { render, screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { createMemoryRouter } from 'react-router'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { setToken } from '../../api/client'
import App from '../../App'
import { routes } from '../../routes'
import {
  apiError,
  BUSINESS_USER,
  DRAFT_PROJECT,
  MODA_PROFILE,
  mockApi,
  quota,
} from '../../test/fetchMock'

function renderAt(path: string) {
  const router = createMemoryRouter(routes, { initialEntries: [path] })
  render(<App router={router} />)
  return router
}

const INFO = { mode: 'DENEME', version: '2.0.0', platforms: [], trends: true }
const BASE = {
  'GET /api/auth/me': { status: 200, body: BUSINESS_USER },
  'GET /api/brand-profile': { status: 200, body: MODA_PROFILE },
  'GET /api/me/quota': quota(3),
  'GET /api/system/info': { status: 200, body: INFO },
  'GET /api/series': { status: 200, body: [] },
}
const REPORT = {
  id: 4,
  status: 'COMPLETED',
  step: null,
  reason: null,
  queries: ['evde kahve tarifi', 'latte art'],
  started_at: '2027-01-10T09:00:00Z',
  finished_at: '2027-01-10T09:02:00Z',
}
const VIDEO = {
  id: 11,
  platform_video_id: 'mock-01',
  title: 'Evde 3 adımda filtre kahve',
  channel: 'Kahve Atölyesi',
  duration: 42,
  views: 184000,
  published_at: '2027-01-05T09:00:00Z',
  thumbnail_url: null,
  url: 'https://www.youtube.com/results?search_query=x',
  analysis: {
    topic: 'Konu',
    hook: 'Kanca',
    style: 'Anlatım',
    visual: 'Görsel',
    why: 'Pratik bilgi veriyor',
  },
}
const IDEA = {
  id: 21,
  title: 'Müşterilerimizin en çok sorduğu soru',
  hook: 'Her gün bize soruluyor, cevabı burada',
  outline: ['Soruyu ekrana yaz', 'Kısa ve net cevabı ver', 'Bir örnekle göster'],
  source_video_ids: [11],
  use_count: 0,
  project_ids: [],
  topics: [],
}
const DETAIL = { ...REPORT, videos: [VIDEO], ideas: [IDEA] }
const SERIES = { id: 5, name: 'Demleme Salıları', status: 'ACTIVE' }

beforeEach(() => {
  localStorage.clear()
  setToken('tok')
})
afterEach(() => {
  vi.unstubAllGlobals()
  vi.restoreAllMocks()
})

describe('Fikirler (FR-23, FR-24)', () => {
  it('menüde görünür; ilk tarama boş durumdan başlatılır', async () => {
    const calls = mockApi({
      ...BASE,
      'GET /api/trends': { status: 200, body: [] },
      'POST /api/trends': { status: 201, body: { ...REPORT, status: 'QUEUED' } },
      'GET /api/trends/4': {
        status: 200,
        body: { ...DETAIL, status: 'QUEUED', videos: [], ideas: [] },
      },
    })
    const router = renderAt('/fikirler')
    expect(await screen.findByRole('link', { name: /Fikirler/ })).toHaveAttribute(
      'href',
      '/fikirler',
    )
    await userEvent.click(await screen.findByRole('button', { name: 'Trendleri tara' }))
    expect(calls.some((c) => c.key === 'POST /api/trends')).toBe(true)
    expect(router.state.location.search).toBe('?rapor=4')
  })

  it('tarama sürerken adımları gösterir', async () => {
    const running = { ...DETAIL, status: 'RUNNING', step: 'ANALYZE', videos: [], ideas: [] }
    mockApi({
      ...BASE,
      'GET /api/trends': { status: 200, body: [{ ...REPORT, status: 'RUNNING' }] },
      'GET /api/trends/4': { status: 200, body: running },
    })
    renderAt('/fikirler')
    expect(await screen.findByText('Trendler taranıyor')).toBeInTheDocument()
    const current = screen.getByRole('listitem', { current: 'step' })
    expect(current).toHaveTextContent('Neden tuttuğu')
    expect(screen.getByRole('button', { name: 'Taranıyor…' })).toBeDisabled()
    expect(screen.getByText(/Aranan konular: evde kahve tarifi, latte art/)).toBeInTheDocument()
  })

  it('tamamlanamayan taramada nedeni gösterir', async () => {
    mockApi({
      ...BASE,
      'GET /api/trends': { status: 200, body: [{ ...REPORT, status: 'FAILED' }] },
      'GET /api/trends/4': {
        status: 200,
        body: { ...DETAIL, status: 'FAILED', reason: 'NO_SOURCES', step: 'COLLECT' },
      },
    })
    renderAt('/fikirler')
    expect(await screen.findByText(/popüler kısa video bulunamadı/)).toBeInTheDocument()
    expect(screen.getByText(/günlük hakkından düşmez/)).toBeInTheDocument()
  })

  it('fikir kartları ve ilham aldığı videolar; günlük sınır hatası', async () => {
    mockApi({
      ...BASE,
      'GET /api/trends': { status: 200, body: [REPORT] },
      'GET /api/trends/4': { status: 200, body: DETAIL },
      'POST /api/trends': apiError(409, 'TREND_LIMIT_EXCEEDED'),
    })
    renderAt('/fikirler')
    const card = await screen.findByTestId('idea-21')
    expect(within(card).getByText(/Her gün bize soruluyor/)).toBeInTheDocument()
    expect(within(card).getAllByRole('listitem')).toHaveLength(3)
    const source = within(card).getByRole('link', { name: VIDEO.title })
    expect(source).toHaveAttribute('target', '_blank')
    expect(within(card).getByRole('link', { name: 'Bu fikirle video oluştur' })).toHaveAttribute(
      'href',
      '/videolar/yeni?fikir=21&rapor=4',
    )
    expect(screen.getByText('Deneme modu: örnek video')).toBeInTheDocument()
    expect(screen.getByText(/184\.000 izlenme/)).toBeInTheDocument()
    expect(screen.getByText('Pratik bilgi veriyor')).toBeInTheDocument()
    await userEvent.click(screen.getByRole('button', { name: 'Trendleri tara' }))
    expect(await screen.findByText(/trend taraması hakkın doldu/)).toBeInTheDocument()
  })

  it('fikir otomatik planın sırasına eklenir', async () => {
    const calls = mockApi({
      ...BASE,
      'GET /api/series': { status: 200, body: [SERIES, { ...SERIES, id: 6, status: 'STOPPED' }] },
      'GET /api/trends': { status: 200, body: [REPORT] },
      'GET /api/trends/4': { status: 200, body: DETAIL },
      'POST /api/trends/ideas/21/series-topic': { status: 201, body: [] },
    })
    renderAt('/fikirler')
    const user = userEvent.setup()
    await user.click(await screen.findByRole('button', { name: 'Otomatik plana ekle' }))
    const select = screen.getByLabelText('Hangi plana?')
    expect(within(select).getAllByRole('option')).toHaveLength(1) // sonlandırılan plan yok
    await user.click(screen.getByRole('button', { name: 'Sıraya ekle' }))
    expect(await screen.findByRole('status')).toHaveTextContent(
      '“Demleme Salıları” planının sırasına eklendi.',
    )
    expect(calls.find((c) => c.key === 'POST /api/trends/ideas/21/series-topic')?.body).toEqual({
      series_id: 5,
    })
  })

  it('trend kapalıysa menüde yok ve sayfa açıklama gösterir', async () => {
    mockApi({
      ...BASE,
      'GET /api/system/info': { status: 200, body: { ...INFO, trends: false } },
      'GET /api/trends': { status: 200, body: [] },
    })
    renderAt('/fikirler')
    expect(await screen.findByText('Trend taraması şu an kullanılamıyor')).toBeInTheDocument()
    expect(screen.queryByRole('link', { name: /Fikirler/ })).not.toBeInTheDocument()
  })
})

describe('Fikirden video (FR-24a)', () => {
  it('konu fikirden gelir; istek fikir ucuna gider', async () => {
    const calls = mockApi({
      ...BASE,
      'GET /api/trends/4': { status: 200, body: DETAIL },
      'POST /api/trends/ideas/21/project': { status: 201, body: DRAFT_PROJECT },
      'GET /api/projects/7': { status: 200, body: DRAFT_PROJECT },
    })
    const router = renderAt('/videolar/yeni?fikir=21&rapor=4')
    const user = userEvent.setup()
    expect(await screen.findByTestId('idea-source')).toHaveTextContent(IDEA.title)
    expect(screen.queryByLabelText('Video ne hakkında?')).not.toBeInTheDocument()
    await user.click(screen.getByLabelText(/Instagram Reels/))
    await user.click(screen.getByRole('button', { name: 'Devam et: video metni' }))
    await screen.findByTestId('status')
    expect(router.state.location.pathname).toBe('/videolar/7')
    expect(calls.find((c) => c.key === 'POST /api/trends/ideas/21/project')?.body).toEqual({
      target_platforms: ['INSTAGRAM_REELS'],
      language: 'TR',
      voice: 'TR_FEMALE',
      visual_style: 'REALISTIC',
      target_duration: 30,
    })
  })
})
