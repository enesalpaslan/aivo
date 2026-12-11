import { render, screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { createMemoryRouter } from 'react-router'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { setToken } from '../../api/client'
import { postsQuery } from '../../api/posts'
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

const ACCOUNT = {
  id: 3,
  platform: 'INSTAGRAM_REELS',
  handle: '@modakahve',
  status: 'ACTIVE',
  token_expires_at: '2027-03-11T09:00:00Z',
  created_at: '2027-01-10T09:00:00Z',
}
const ACCOUNTS = [
  ACCOUNT,
  { ...ACCOUNT, id: 4, platform: 'TIKTOK', handle: '@eski', status: 'EXPIRED' },
  { ...ACCOUNT, id: 5, platform: 'YOUTUBE_SHORTS', handle: '@yt' }, // hedeflenmeyen platform
]
const PROJECT = {
  ...RENDERED_PROJECT,
  captions: [
    { platform: 'INSTAGRAM_REELS', text: 'Kış menümüz', hashtags: ['#kahve', '#kadıköy'] },
  ],
}
const POST = {
  id: 11,
  project_id: 7,
  social_account_id: 3,
  platform: 'INSTAGRAM_REELS',
  account_handle: '@modakahve',
  scheduled_at: '2027-01-11T09:00:00Z',
  caption_text: 'Kış menümüz #kahve #kadıköy',
  status: 'SCHEDULED',
  attempt_count: 0,
  next_attempt_at: null,
  platform_post_id: null,
  platform_url: null,
  created_at: '2027-01-10T09:00:00Z',
}
const page = (items: unknown[]) => ({
  status: 200,
  body: { items, page: 1, page_size: 20, total: items.length },
})
const BASE = {
  'GET /api/auth/me': { status: 200, body: BUSINESS_USER },
  'GET /api/brand-profile': { status: 200, body: MODA_PROFILE },
  'GET /api/me/quota': quota(1),
}
const DETAIL = {
  ...BASE,
  'GET /api/projects/7': { status: 200, body: PROJECT },
  'GET /api/social-accounts': { status: 200, body: ACCOUNTS },
}

beforeEach(() => {
  localStorage.clear()
  setToken('tok')
})
afterEach(() => {
  vi.unstubAllGlobals()
  vi.restoreAllMocks()
})

async function openForm() {
  renderAt('/projeler/7')
  await userEvent.click(await screen.findByRole('button', { name: 'Yayın planla' }))
  return screen.findByRole('form', { name: 'Yayın planla' })
}

describe('yayın planlama (FR-10, UC-04)', () => {
  it('yalnızca hedef platformlardaki hesaplar listelenir; süresi dolan işaretlenir', async () => {
    mockApi(DETAIL)
    const form = await openForm()
    const options = within(form)
      .getAllByRole('option')
      .map((o) => o.textContent)
    expect(options).toEqual([
      'Hesap seçin',
      'Instagram Reels — @modakahve',
      'TikTok — @eski (Süresi doldu)',
    ])
  })

  it('hesap seçilince kayıtlı açıklama forma dolar; planla İstanbul saatini UTC gönderir', async () => {
    const calls = mockApi({ ...DETAIL, 'POST /api/posts': { status: 201, body: POST } })
    const form = await openForm()
    await userEvent.selectOptions(within(form).getByLabelText('Hesap'), '3')
    expect(within(form).getByLabelText('Açıklama')).toHaveValue('Kış menümüz')
    expect(within(form).getByLabelText("Hashtag'ler")).toHaveValue('#kahve #kadıköy')
    await userEvent.type(within(form).getByLabelText('Yayın zamanı'), '2027-01-11T12:00')
    await userEvent.click(within(form).getByRole('button', { name: 'Planla' }))
    expect(await screen.findByRole('status')).toHaveTextContent(
      'Yayın planlandı: Instagram Reels @modakahve, 11.01.2027 12:00',
    )
    expect(calls.find((c) => c.key === 'POST /api/posts')?.body).toEqual({
      project_id: 7,
      social_account_id: 3,
      scheduled_at: '2027-01-11T09:00:00.000Z',
      caption: { text: 'Kış menümüz', hashtags: ['#kahve', '#kadıköy'] },
    })
    expect(screen.getByRole('link', { name: 'Yayınları gör' })).toHaveAttribute('href', '/yayinlar')
  })

  it('hesap ve zaman seçilmeden gönderilmez', async () => {
    const calls = mockApi(DETAIL)
    const form = await openForm()
    await userEvent.click(within(form).getByRole('button', { name: 'Planla' }))
    expect(within(form).getByText('Bir hesap seçin.')).toBeInTheDocument()
    expect(within(form).getByText('Yayın zamanını seçin.')).toBeInTheDocument()
    expect(calls.some((c) => c.key === 'POST /api/posts')).toBe(false)
  })

  it.each([
    ['SCHEDULE_OUT_OF_WINDOW', 'Yayın zamanı', 'Yayın zamanı izin verilen aralığın dışında.'],
    ['SCHEDULE_CONFLICT', 'Yayın zamanı', 'Bu hesapta 60 dakika içinde başka bir yayın var.'],
    ['ACCOUNT_NOT_AVAILABLE', 'Hesap', 'Seçilen sosyal medya hesabı kullanılamıyor.'],
    ['DURATION_OUT_OF_RANGE', 'Hesap', 'Video süresi bu platformun sınırları dışında.'],
  ])('%s hatası ilgili alanın yanında gösterilir', async (code, field, message) => {
    mockApi({ ...DETAIL, 'POST /api/posts': apiError(400, code) })
    const form = await openForm()
    await userEvent.selectOptions(within(form).getByLabelText('Hesap'), '3')
    await userEvent.type(within(form).getByLabelText('Yayın zamanı'), '2027-01-11T12:00')
    await userEvent.click(within(form).getByRole('button', { name: 'Planla' }))
    const input = await within(form).findByLabelText(field)
    await vi.waitFor(() =>
      expect(input).toHaveAccessibleDescription(expect.stringContaining(message)),
    )
  })

  it('açıklama hataları alan bazında gösterilir (yasaklı kelime dâhil)', async () => {
    mockApi({
      ...DETAIL,
      'POST /api/posts': apiError(400, 'CAPTION_INVALID', {
        'caption.text': 'BRAND_WORD_VIOLATION',
        'caption.hashtags.1': 'CAPTION_INVALID',
      }),
    })
    const form = await openForm()
    await userEvent.selectOptions(within(form).getByLabelText('Hesap'), '3')
    await userEvent.type(within(form).getByLabelText('Yayın zamanı'), '2027-01-11T12:00')
    await userEvent.click(within(form).getByRole('button', { name: 'Planla' }))
    await vi.waitFor(() =>
      expect(within(form).getByLabelText('Açıklama')).toHaveAttribute('aria-invalid', 'true'),
    )
    expect(within(form).getByLabelText("Hashtag'ler")).toHaveAttribute('aria-invalid', 'true')
    expect(screen.queryByRole('alert')).not.toBeInTheDocument()
  })

  it('hedef platformda hesap yoksa bağlama önerilir', async () => {
    mockApi({ ...DETAIL, 'GET /api/social-accounts': { status: 200, body: [ACCOUNTS[2]] } })
    await openForm().catch(() => undefined)
    expect(await screen.findByRole('link', { name: 'Sosyal hesap bağlayın' })).toBeInTheDocument()
  })

  it('video hazır değilse planlama paneli görünmez', async () => {
    mockApi({
      ...DETAIL,
      'GET /api/projects/7': { status: 200, body: { ...PROJECT, status: 'SCRIPT_READY' } },
    })
    renderAt('/projeler/7')
    await screen.findByTestId('status')
    expect(screen.queryByRole('button', { name: 'Yayın planla' })).not.toBeInTheDocument()
  })
})

describe('yayın listesi (FR-13a, FR-11)', () => {
  it('sorgu metni filtrelerden kurulur', () => {
    expect(postsQuery({ page: 1 })).toBe('/api/posts')
    expect(
      postsQuery({ status: 'SCHEDULED', platform: '', scheduled_from: '2027-01-11', page: 2 }),
    ).toBe('/api/posts?status=SCHEDULED&scheduled_from=2027-01-11&page=2')
  })

  it('yayınları durum etiketiyle ve İstanbul saatiyle listeler; filtre sorguya eklenir', async () => {
    const calls = mockApi({
      ...BASE,
      'GET /api/posts': page([POST, { ...POST, id: 12, status: 'CANCELLED' }]),
      'GET /api/posts?status=CANCELLED': page([{ ...POST, id: 12, status: 'CANCELLED' }]),
    })
    renderAt('/yayinlar')
    const row = await screen.findByTestId('post-11')
    expect(row).toHaveTextContent('11.01.2027 12:00')
    expect(row).toHaveTextContent('Instagram Reels @modakahve')
    expect(row).toHaveTextContent('Planlandı')
    expect(within(screen.getByTestId('post-12')).queryByRole('button')).toBeNull()
    await userEvent.selectOptions(screen.getByLabelText('Durum'), 'CANCELLED')
    await vi.waitFor(() => expect(screen.queryByTestId('post-11')).not.toBeInTheDocument())
    expect(calls.map((c) => c.key)).toContain('GET /api/posts?status=CANCELLED')
  })

  it('yayın yoksa boş durum', async () => {
    mockApi({ ...BASE, 'GET /api/posts': page([]) })
    renderAt('/yayinlar')
    expect(await screen.findByText(/Bu ölçütlere uyan yayın yok/)).toBeInTheDocument()
  })

  it('iptal onay penceresiyle yapılır (AC-09.1)', async () => {
    let cancelled = false
    const calls = mockApi({
      ...BASE,
      'GET /api/posts': () => page([cancelled ? { ...POST, status: 'CANCELLED' } : POST]),
      'POST /api/posts/11/cancel': () => {
        cancelled = true
        return { status: 200, body: { ...POST, status: 'CANCELLED' } }
      },
    })
    renderAt('/yayinlar')
    await userEvent.click(await screen.findByRole('button', { name: 'İptal et' }))
    const dialog = screen.getByRole('dialog')
    expect(dialog).toHaveTextContent('Yayın iptal edilsin mi?')
    await userEvent.click(within(dialog).getByRole('button', { name: 'Yayını iptal et' }))
    expect(await screen.findByRole('status')).toHaveTextContent('Yayın iptal edildi.')
    expect(await screen.findByText('İptal edildi', { selector: '.badge' })).toBeInTheDocument()
    expect(calls.filter((c) => c.key === 'POST /api/posts/11/cancel')).toHaveLength(1)
  })

  it('iptal penceresi kapandıysa hata gösterilir (AC-09.2)', async () => {
    mockApi({
      ...BASE,
      'GET /api/posts': page([POST]),
      'POST /api/posts/11/cancel': apiError(409, 'CANCEL_WINDOW_CLOSED'),
    })
    renderAt('/yayinlar')
    await userEvent.click(await screen.findByRole('button', { name: 'İptal et' }))
    await userEvent.click(
      within(screen.getByRole('dialog')).getByRole('button', { name: 'Yayını iptal et' }),
    )
    expect(await screen.findByRole('alert')).toHaveTextContent('artık iptal edilemez')
  })

  it('yeniden zamanlama mevcut saati ön doldurur ve yeni zamanı gönderir (AC-09.3)', async () => {
    const calls = mockApi({
      ...BASE,
      'GET /api/posts': page([POST]),
      'PATCH /api/posts/11': {
        status: 200,
        body: { ...POST, scheduled_at: '2027-01-11T15:00:00Z' },
      },
    })
    renderAt('/yayinlar')
    await userEvent.click(await screen.findByRole('button', { name: 'Yeniden zamanla' }))
    const form = screen.getByRole('form', { name: 'Yeniden zamanla' })
    const input = within(form).getByLabelText('Yeni zaman')
    expect(input).toHaveValue('2027-01-11T12:00')
    await userEvent.clear(input)
    await userEvent.type(input, '2027-01-11T18:00')
    await userEvent.click(within(form).getByRole('button', { name: 'Kaydet' }))
    expect(await screen.findByRole('status')).toHaveTextContent(
      'Yayın yeni zamana taşındı: 11.01.2027 18:00',
    )
    expect(calls.find((c) => c.key === 'PATCH /api/posts/11')?.body).toEqual({
      scheduled_at: '2027-01-11T15:00:00.000Z',
    })
  })

  it('yeniden zamanlama hatası formda gösterilir, vazgeç kapatır', async () => {
    mockApi({
      ...BASE,
      'GET /api/posts': page([POST]),
      'PATCH /api/posts/11': apiError(409, 'SCHEDULE_CONFLICT'),
    })
    renderAt('/yayinlar')
    await userEvent.click(await screen.findByRole('button', { name: 'Yeniden zamanla' }))
    const form = screen.getByRole('form', { name: 'Yeniden zamanla' })
    await userEvent.click(within(form).getByRole('button', { name: 'Kaydet' }))
    expect(await within(form).findByRole('alert')).toHaveTextContent('60 dakika')
    await userEvent.click(within(form).getByRole('button', { name: 'Vazgeç' }))
    expect(screen.queryByRole('form', { name: 'Yeniden zamanla' })).not.toBeInTheDocument()
  })
})
