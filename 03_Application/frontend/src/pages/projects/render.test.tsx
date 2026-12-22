import { render, screen, waitFor } from '@testing-library/react'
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
  READY_PROJECT,
  RENDERED_PROJECT,
} from '../../test/fetchMock'

function renderAt(path: string) {
  const router = createMemoryRouter(routes, { initialEntries: [path] })
  render(<App router={router} />)
  return router
}

const BASE = {
  'GET /api/auth/me': { status: 200, body: BUSINESS_USER },
  'GET /api/brand-profile': { status: 200, body: MODA_PROFILE },
}
const RENDERING = { ...READY_PROJECT, status: 'RENDERING', updated_at: '2026-12-11T07:08:00Z' }

beforeEach(() => {
  localStorage.clear()
  setToken('tok')
  vi.stubGlobal(
    'URL',
    Object.assign(URL, { createObjectURL: vi.fn(() => 'blob:video-7'), revokeObjectURL: vi.fn() }),
  )
})
afterEach(() => vi.unstubAllGlobals())

describe('video oluşturma ve önizleme (FR-08, BR-03, MT-05)', () => {
  it('taslak projede video paneli yok', async () => {
    mockApi({
      ...BASE,
      'GET /api/projects/7': { status: 200, body: DRAFT_PROJECT },
      'GET /api/me/quota': quota(0),
    })
    renderAt('/videolar/7')
    expect(await screen.findByText('Videonun metnini hazırla')).toBeInTheDocument()
    expect(screen.queryByRole('button', { name: 'Videoyu oluştur' })).not.toBeInTheDocument()
  })

  it('kota gösterilir; "Videoyu oluştur" render başlatır ve durum takip edilir', async () => {
    let current: unknown = READY_PROJECT
    let used = 3
    const calls = mockApi({
      ...BASE,
      'GET /api/projects/7': () => ({ status: 200, body: current }),
      'GET /api/me/quota': () => quota(used),
      'POST /api/projects/7/render': () => {
        used = 4
        current = RENDERED_PROJECT // bir sonraki sorguda bitmiş olacak
        return { status: 202, body: RENDERING }
      },
      'GET /api/projects/7/video': { status: 200, body: 'mp4' },
    })
    renderAt('/videolar/7')
    const user = userEvent.setup()
    expect(await screen.findByTestId('quota')).toHaveTextContent('Bu ay 7 video hakkın kaldı')
    await user.click(screen.getByRole('button', { name: 'Videoyu oluştur' }))

    expect(await screen.findByText(/Genellikle 1–3 dakika sürer/)).toBeInTheDocument()
    expect(screen.getByTestId('status')).toHaveTextContent('Video hazırlanıyor')
    expect(screen.queryByRole('button', { name: 'Metni kaydet' })).not.toBeInTheDocument()
    await waitFor(() =>
      expect(screen.getByTestId('quota')).toHaveTextContent('Bu ay 6 video hakkın kaldı'),
    )

    // periyodik sorgu RENDERED'ı getirir → oynatıcı
    const player = await screen.findByLabelText('Video önizleme', {}, { timeout: 5000 })
    expect(player).toHaveAttribute('src', 'blob:video-7')
    expect(screen.getByTestId('status')).toHaveTextContent('Video hazır')
    expect(screen.getByText('Uzunluk: 23,6 saniye')).toBeInTheDocument()
    expect(screen.getByText('Maliyet: 0,64 $')).toBeInTheDocument() // FR-21(d) gerçekleşen
    expect(screen.getByRole('link', { name: 'Videoyu indir' })).toHaveAttribute(
      'download',
      'aivo_video_7.mp4',
    )
    const video = calls.find((c) => c.key === 'GET /api/projects/7/video')
    expect(video?.auth).toBe('Bearer tok') // K-32: başlıkla alınır
  }, 10000)

  it('kota doluysa buton pasif ve mesaj görünür', async () => {
    mockApi({
      ...BASE,
      'GET /api/projects/7': { status: 200, body: READY_PROJECT },
      'GET /api/me/quota': quota(10),
    })
    renderAt('/videolar/7')
    expect(await screen.findByText(/Bu ayki video hakkın doldu/)).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Videoyu oluştur' })).toBeDisabled()
  })

  it('sunucu QUOTA_EXCEEDED dönerse mesaj gösterilir, durum değişmez', async () => {
    mockApi({
      ...BASE,
      'GET /api/projects/7': { status: 200, body: READY_PROJECT },
      'GET /api/me/quota': quota(9),
      'POST /api/projects/7/render': apiError(409, 'QUOTA_EXCEEDED'),
    })
    renderAt('/videolar/7')
    const user = userEvent.setup()
    await user.click(await screen.findByRole('button', { name: 'Videoyu oluştur' }))
    expect(await screen.findByRole('alert')).toHaveTextContent(
      'Bu ayki video hakkın doldu; hakların ayın başında yenilenir.',
    )
    expect(screen.getByTestId('status')).toHaveTextContent('Metin hazır')
  })

  it.each([
    ['TTS_FAILED', 'Seslendirme hazırlanamadı.'],
    ['CLIP_FAILED', 'Açılış klibi hazırlanamadı.'],
    ['RENDER_TIMEOUT', 'Video 10 dakika içinde tamamlanamadı.'],
    ['INTERRUPTED', 'Sunucu yeniden başlatıldığı için video hazırlığı yarıda kaldı.'],
    ['BILINMEYEN', 'Beklenmeyen bir sorun oluştu.'],
  ])('başarısız render nedeni gösterilir (%s) ve yeniden denenebilir', async (code, text) => {
    mockApi({
      ...BASE,
      'GET /api/projects/7': {
        status: 200,
        body: { ...READY_PROJECT, status: 'RENDER_FAILED', render_error: code },
      },
      'GET /api/me/quota': quota(2),
    })
    renderAt('/videolar/7')
    expect(await screen.findByRole('alert')).toHaveTextContent(`Video oluşturulamadı: ${text}`)
    expect(screen.getByRole('button', { name: 'Videoyu yeniden oluştur' })).toBeEnabled()
  })

  it('video alınamazsa hata gösterilir', async () => {
    mockApi({
      ...BASE,
      'GET /api/projects/7': { status: 200, body: RENDERED_PROJECT },
      'GET /api/me/quota': quota(1),
      'GET /api/projects/7/video': apiError(404, 'NOT_FOUND'),
    })
    renderAt('/videolar/7')
    expect(await screen.findByRole('alert')).toBeInTheDocument()
    expect(screen.queryByLabelText('Video önizleme')).not.toBeInTheDocument()
    expect(screen.queryByRole('button', { name: /Videoyu/ })).not.toBeInTheDocument()
  })
})

describe('video hazırlama ilerlemesi ve maliyet (FR-20e, FR-21)', () => {
  const estimate = (over: Partial<Record<string, unknown>> = {}) => ({
    status: 200,
    body: {
      estimate_usd: '0.42',
      limit_usd: '1.00',
      within_limit: true,
      trial: false,
      images: 2,
      clip_seconds: 6,
      speech_chars: 270,
      ...over,
    },
  })

  it('tahmini maliyet ve kalemleri gösterilir', async () => {
    mockApi({
      ...BASE,
      'GET /api/projects/7': { status: 200, body: READY_PROJECT },
      'GET /api/me/quota': quota(0),
      'GET /api/projects/7/cost-estimate': estimate(),
    })
    renderAt('/videolar/7')
    const card = await screen.findByTestId('cost')
    expect(card).toHaveTextContent('Tahmini maliyet0,42 $')
    expect(card).toHaveTextContent('2 sahne görseli · 6 saniyelik açılış klibi · 270 karakter')
    expect(card).not.toHaveTextContent('Deneme modu')
    expect(screen.getByRole('button', { name: 'Videoyu oluştur' })).toBeEnabled()
  })

  it('deneme modunda 0 ve etiket; sınırı aşan videoda buton pasif', async () => {
    mockApi({
      ...BASE,
      'GET /api/projects/7': { status: 200, body: READY_PROJECT },
      'GET /api/me/quota': quota(0),
      'GET /api/projects/7/cost-estimate': estimate({
        estimate_usd: '1.20',
        within_limit: false,
        trial: true,
        clip_seconds: 0,
      }),
    })
    renderAt('/videolar/7')
    const card = await screen.findByTestId('cost')
    expect(card).toHaveTextContent('Deneme modu')
    expect(card).not.toHaveTextContent('açılış klibi')
    expect(card).toHaveTextContent('1,00 $ sınırını aşıyor')
    expect(screen.getByRole('button', { name: 'Videoyu oluştur' })).toBeDisabled()
  })

  it('hazırlanırken yüzde ve adım adı gösterilir', async () => {
    mockApi({
      ...BASE,
      'GET /api/projects/7': {
        status: 200,
        body: { ...RENDERING, render_progress: 40, render_step: 'CLIP' },
      },
      'GET /api/me/quota': quota(1),
    })
    renderAt('/videolar/7')
    const bar = await screen.findByRole('progressbar', { name: 'Video hazırlığı' })
    expect(bar).toHaveAttribute('aria-valuenow', '40')
    expect(screen.getByRole('status')).toHaveTextContent('Açılış klibi hazırlanıyor… %40')
  })
})
