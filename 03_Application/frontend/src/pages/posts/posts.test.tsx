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
  renderAt('/videolar/7')
  await userEvent.click(await screen.findByRole('button', { name: 'Paylaşımı zamanla' }))
  return screen.findByRole('form', { name: 'Paylaşımı zamanla' })
}

describe('yayın planlama (FR-10, UC-04)', () => {
  it('yalnızca hedef platformlardaki hesaplar listelenir; süresi dolan işaretlenir', async () => {
    mockApi(DETAIL)
    const form = await openForm()
    const options = within(form)
      .getAllByRole('option')
      .map((o) => o.textContent)
    expect(options).toEqual([
      'Hesap seç',
      'Instagram Reels — @modakahve',
      'TikTok — @eski (Yeniden bağlanmalı)',
    ])
  })

  it('tek uygun hesap varsa seçili ve kayıtlı yazısı dolu gelir (K-95)', async () => {
    mockApi({ ...DETAIL, 'GET /api/social-accounts': { status: 200, body: [ACCOUNT] } })
    const form = await openForm()
    expect(within(form).getByLabelText('Hesap')).toHaveValue('3')
    expect(within(form).getByLabelText('Paylaşım yazısı')).toHaveValue('Kış menümüz')
    expect(within(form).getByLabelText('Etiketler')).toHaveValue('#kahve #kadıköy')
  })

  it('hesap seçilince kayıtlı açıklama forma dolar; planla İstanbul saatini UTC gönderir', async () => {
    const calls = mockApi({ ...DETAIL, 'POST /api/posts': { status: 201, body: POST } })
    const form = await openForm()
    await userEvent.selectOptions(within(form).getByLabelText('Hesap'), '3')
    expect(within(form).getByLabelText('Paylaşım yazısı')).toHaveValue('Kış menümüz')
    expect(within(form).getByLabelText('Etiketler')).toHaveValue('#kahve #kadıköy')
    await userEvent.type(within(form).getByLabelText('Paylaşım zamanı'), '2027-01-11T12:00')
    await userEvent.click(within(form).getByRole('button', { name: 'Zamanla' }))
    expect(await screen.findByRole('status')).toHaveTextContent(
      'Paylaşım zamanlandı: Instagram Reels @modakahve, 11 Ocak 2027 Pazartesi, 12:00',
    )
    expect(calls.find((c) => c.key === 'POST /api/posts')?.body).toEqual({
      project_id: 7,
      social_account_id: 3,
      scheduled_at: '2027-01-11T09:00:00.000Z',
      caption: { text: 'Kış menümüz', hashtags: ['#kahve', '#kadıköy'] },
    })
    expect(screen.getByRole('link', { name: 'Paylaşımlara git' })).toHaveAttribute(
      'href',
      '/paylasimlar',
    )
  })

  it('hesap ve zaman seçilmeden gönderilmez', async () => {
    const calls = mockApi(DETAIL)
    const form = await openForm()
    await userEvent.click(within(form).getByRole('button', { name: 'Zamanla' }))
    expect(within(form).getByText('Paylaşılacak hesabı seç.')).toBeInTheDocument()
    expect(within(form).getByText('Paylaşım zamanını seç.')).toBeInTheDocument()
    expect(calls.some((c) => c.key === 'POST /api/posts')).toBe(false)
  })

  it.each([
    [
      'SCHEDULE_OUT_OF_WINDOW',
      'Paylaşım zamanı',
      'Paylaşım zamanı en erken 15 dakika, en geç 30 gün sonrası olabilir.',
    ],
    [
      'SCHEDULE_CONFLICT',
      'Paylaşım zamanı',
      'Bu hesapta 60 dakika içinde başka bir paylaşım var; başka bir saat seç.',
    ],
    [
      'ACCOUNT_NOT_AVAILABLE',
      'Hesap',
      'Seçtiğin hesaba şu an ulaşılamıyor; Bağlı hesaplar sayfasından yeniden bağla.',
    ],
    ['DURATION_OUT_OF_RANGE', 'Hesap', 'Videonun uzunluğu bu platformun sınırlarına uymuyor.'],
  ])('%s hatası ilgili alanın yanında gösterilir', async (code, field, message) => {
    mockApi({ ...DETAIL, 'POST /api/posts': apiError(400, code) })
    const form = await openForm()
    await userEvent.selectOptions(within(form).getByLabelText('Hesap'), '3')
    await userEvent.type(within(form).getByLabelText('Paylaşım zamanı'), '2027-01-11T12:00')
    await userEvent.click(within(form).getByRole('button', { name: 'Zamanla' }))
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
    await userEvent.type(within(form).getByLabelText('Paylaşım zamanı'), '2027-01-11T12:00')
    await userEvent.click(within(form).getByRole('button', { name: 'Zamanla' }))
    await vi.waitFor(() =>
      expect(within(form).getByLabelText('Paylaşım yazısı')).toHaveAttribute(
        'aria-invalid',
        'true',
      ),
    )
    expect(within(form).getByLabelText('Etiketler')).toHaveAttribute('aria-invalid', 'true')
    expect(screen.queryByRole('alert')).not.toBeInTheDocument()
  })

  it('hedef platformda hesap yoksa bağlama önerilir', async () => {
    mockApi({ ...DETAIL, 'GET /api/social-accounts': { status: 200, body: [ACCOUNTS[2]] } })
    renderAt('/videolar/7')
    expect(await screen.findByRole('link', { name: 'Hesap bağla' })).toHaveAttribute(
      'href',
      '/hesaplar',
    )
    expect(screen.queryByRole('button', { name: 'Paylaşımı zamanla' })).not.toBeInTheDocument()
  })

  it('video hazır değilse planlama paneli görünmez', async () => {
    mockApi({
      ...DETAIL,
      'GET /api/projects/7': { status: 200, body: { ...PROJECT, status: 'SCRIPT_READY' } },
    })
    renderAt('/videolar/7')
    await screen.findByTestId('status')
    expect(screen.queryByRole('button', { name: 'Paylaşımı zamanla' })).not.toBeInTheDocument()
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
    renderAt('/paylasimlar?gorunum=liste')
    const row = await screen.findByTestId('post-11')
    expect(row).toHaveTextContent('11 Ocak 2027 Pazartesi, 12:00')
    expect(row).toHaveTextContent('Instagram Reels @modakahve')
    expect(row).toHaveTextContent('Zamanlandı')
    expect(within(screen.getByTestId('post-12')).queryByRole('button')).toBeNull()
    await userEvent.selectOptions(screen.getByLabelText('Durum'), 'CANCELLED')
    await vi.waitFor(() => expect(screen.queryByTestId('post-11')).not.toBeInTheDocument())
    expect(calls.map((c) => c.key)).toContain('GET /api/posts?status=CANCELLED')
  })

  it('yayın yoksa boş durum', async () => {
    mockApi({ ...BASE, 'GET /api/posts': page([]) })
    renderAt('/paylasimlar?gorunum=liste')
    expect(await screen.findByText('Henüz paylaşımın yok')).toBeInTheDocument()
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
    renderAt('/paylasimlar?gorunum=liste')
    await userEvent.click(await screen.findByRole('button', { name: 'İptal et' }))
    const dialog = screen.getByRole('dialog')
    expect(dialog).toHaveTextContent('Paylaşım iptal edilsin mi?')
    await userEvent.click(within(dialog).getByRole('button', { name: 'Paylaşımı iptal et' }))
    expect(await screen.findByRole('status')).toHaveTextContent('Paylaşım iptal edildi.')
    expect(
      await within(screen.getByTestId('post-11')).findByText('İptal edildi'),
    ).toBeInTheDocument()
    expect(calls.filter((c) => c.key === 'POST /api/posts/11/cancel')).toHaveLength(1)
  })

  it('iptal penceresi kapandıysa hata gösterilir (AC-09.2)', async () => {
    mockApi({
      ...BASE,
      'GET /api/posts': page([POST]),
      'POST /api/posts/11/cancel': apiError(409, 'CANCEL_WINDOW_CLOSED'),
    })
    renderAt('/paylasimlar?gorunum=liste')
    await userEvent.click(await screen.findByRole('button', { name: 'İptal et' }))
    await userEvent.click(
      within(screen.getByRole('dialog')).getByRole('button', { name: 'Paylaşımı iptal et' }),
    )
    expect(await screen.findByRole('alert')).toHaveTextContent(
      'artık değiştirilemez veya iptal edilemez',
    )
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
    renderAt('/paylasimlar?gorunum=liste')
    await userEvent.click(await screen.findByRole('button', { name: 'Zamanı değiştir' }))
    const form = screen.getByRole('form', { name: 'Zamanı değiştir' })
    const input = within(form).getByLabelText('Yeni paylaşım zamanı')
    expect(input).toHaveValue('2027-01-11T12:00')
    await userEvent.clear(input)
    await userEvent.type(input, '2027-01-11T18:00')
    await userEvent.click(within(form).getByRole('button', { name: 'Kaydet' }))
    expect(await screen.findByRole('status')).toHaveTextContent(
      'Paylaşım yeni zamana taşındı: 11 Ocak 2027 Pazartesi, 18:00',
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
    renderAt('/paylasimlar?gorunum=liste')
    await userEvent.click(await screen.findByRole('button', { name: 'Zamanı değiştir' }))
    const form = screen.getByRole('form', { name: 'Zamanı değiştir' })
    await userEvent.click(within(form).getByRole('button', { name: 'Kaydet' }))
    expect(await within(form).findByRole('alert')).toHaveTextContent('60 dakika')
    await userEvent.click(within(form).getByRole('button', { name: 'Vazgeç' }))
    expect(screen.queryByRole('form', { name: 'Zamanı değiştir' })).not.toBeInTheDocument()
  })
})

describe('yayın ayrıntısı (T10.4, FR-12b)', () => {
  const PUBLISHED = {
    ...POST,
    status: 'PUBLISHED',
    attempt_count: 3,
    platform_post_id: 'sbx-000003',
    platform_url: 'https://sandbox.aivo.test/instagram_reels/sbx-000003',
    attempts: [
      {
        attempt_no: 1,
        started_at: '2027-01-11T09:00:00Z',
        result: 'TRANSIENT_ERROR',
        error_code: 'PLATFORM_5XX',
      },
      {
        attempt_no: 2,
        started_at: '2027-01-11T09:01:00Z',
        result: 'TRANSIENT_ERROR',
        error_code: 'YENI_KOD',
      },
      { attempt_no: 3, started_at: '2027-01-11T09:06:00Z', result: 'SUCCEEDED', error_code: null },
    ],
  }

  it('listeden ayrıntıya gidilir; deneme geçmişi ve platform bağlantısı görünür', async () => {
    mockApi({
      ...BASE,
      'GET /api/posts': page([PUBLISHED]),
      'GET /api/posts/11': { status: 200, body: PUBLISHED },
    })
    renderAt('/paylasimlar?gorunum=liste')
    await userEvent.click(
      await screen.findByRole('link', { name: '11 Ocak 2027 Pazartesi, 12:00' }),
    )
    expect(await screen.findByTestId('status')).toHaveTextContent('Paylaşıldı')
    expect(screen.getByText('3 kez denendi (en fazla 4)')).toBeInTheDocument()
    expect(screen.getByTestId('attempt-1')).toHaveTextContent(
      'Geçici sorunPlatformda geçici bir sorun vardı.',
    )
    expect(screen.getByTestId('attempt-2')).toHaveTextContent('YENI_KOD')
    expect(screen.getByTestId('attempt-3')).toHaveTextContent('Paylaşıldı')
    const link = screen.getByRole('link', { name: 'Gönderiyi platformda aç' })
    expect(link).toHaveAttribute('href', PUBLISHED.platform_url)
    expect(link).toHaveAttribute('rel', 'noreferrer')
  })

  it.each([
    ['ACCOUNT_NOT_AVAILABLE', true],
    ['PLATFORM_4XX', true],
    ['PLATFORM_5XX', false],
  ])('başarısız paylaşım çözüm yolunu gösterir (%s, T23.7)', async (code, accountLink) => {
    const FAILED = {
      ...PUBLISHED,
      status: 'FAILED',
      platform_post_id: null,
      platform_url: null,
      attempts: [
        {
          attempt_no: 1,
          started_at: '2027-01-11T09:00:00Z',
          result: 'PERMANENT_ERROR',
          error_code: code,
        },
      ],
    }
    mockApi({ ...BASE, 'GET /api/posts/11': { status: 200, body: FAILED } })
    renderAt('/paylasimlar/11')
    const retry = await screen.findByRole('link', { name: 'Videoyu aç ve yeniden zamanla' })
    expect(retry).toHaveAttribute('href', `/videolar/${FAILED.project_id}`)
    const accounts = screen.queryByRole('link', { name: 'Bağlı hesaplara git' })
    if (accountLink) expect(accounts).toHaveAttribute('href', '/hesaplar')
    else expect(accounts).toBeNull()
  })

  it('platformun uyguladığı görünürlük gösterilir (FR-22e, K-108)', async () => {
    const PRIVATE = { ...PUBLISHED, platform_visibility: 'private' }
    mockApi({ ...BASE, 'GET /api/posts/11': { status: 200, body: PRIVATE } })
    renderAt('/paylasimlar/11')
    expect(await screen.findByTestId('platform-visibility')).toHaveTextContent(
      'Gizli: yalnızca sen görebilirsin',
    )
  })

  it('yeniden denenecek yayında sonraki deneme zamanı ve süren deneme', async () => {
    mockApi({
      ...BASE,
      'GET /api/posts/11': {
        status: 200,
        body: {
          ...POST,
          status: 'RETRY_WAIT',
          attempt_count: 1,
          next_attempt_at: '2027-01-11T09:02:00Z',
          attempts: [
            { attempt_no: 1, started_at: '2027-01-11T09:00:00Z', result: null, error_code: null },
          ],
        },
      },
    })
    renderAt('/paylasimlar/11')
    expect(await screen.findByTestId('next-attempt')).toHaveTextContent(
      '11 Ocak 2027 Pazartesi, 12:02',
    )
    expect(screen.getByTestId('attempt-1')).toHaveTextContent('Sürüyor')
    expect(screen.queryByText('Platformdaki gönderi')).not.toBeInTheDocument()
  })

  it('deneme yoksa boş durum; başkasının yayını 404 mesajı', async () => {
    mockApi({ ...BASE, 'GET /api/posts/11': { status: 200, body: { ...POST, attempts: [] } } })
    renderAt('/paylasimlar/11')
    expect(await screen.findByText(/Henüz paylaşma denemesi yapılmadı/)).toBeInTheDocument()
  })

  it('bulunamayan yayın', async () => {
    mockApi({ ...BASE, 'GET /api/posts/99': apiError(404, 'NOT_FOUND') })
    renderAt('/paylasimlar/99')
    expect(await screen.findByRole('alert')).toHaveTextContent('bulunamadı')
  })
})

describe('paylaşım takvimi (FR-13a)', () => {
  const WEEK = 'GET /api/posts?scheduled_from=2027-01-11&scheduled_to=2027-01-17'

  it('hafta parametresiyle açılır; paylaşımlar İstanbul gününe yerleşir; sayfalar birleştirilir', async () => {
    const late = { ...POST, id: 12, scheduled_at: '2027-01-11T21:30:00Z', status: 'PUBLISHED' }
    const calls = mockApi({
      ...BASE,
      [WEEK]: {
        status: 200,
        body: {
          items: [{ ...POST, id: 13, scheduled_at: '2027-01-11T15:00:00Z' }],
          page: 1,
          page_size: 1,
          total: 3,
        },
      },
      [`${WEEK}&page=2`]: { status: 200, body: { items: [late], page: 2, page_size: 1, total: 3 } },
      [`${WEEK}&page=3`]: { status: 200, body: { items: [POST], page: 3, page_size: 1, total: 3 } },
    })
    renderAt('/paylasimlar?hafta=2027-01-13')
    expect(await screen.findByRole('heading', { name: '11 – 17 Ocak 2027' })).toBeInTheDocument()
    const monday = await screen.findByTestId('day-2027-01-11')
    const times = within(monday)
      .getAllByRole('link')
      .map((a) => a.textContent)
    expect(times).toEqual([expect.stringContaining('12:00'), expect.stringContaining('18:00')])
    expect(within(monday).getAllByRole('link')[0]).toHaveAttribute('href', '/paylasimlar/11')
    // UTC 21:30 → İstanbul salı 00:30
    expect(screen.getByTestId('day-2027-01-12')).toHaveTextContent('00:30')
    expect(screen.getByTestId('day-2027-01-12')).toHaveTextContent('Paylaşıldı')
    expect(screen.getByTestId('day-2027-01-17')).toHaveTextContent('Paylaşım yok')
    expect(calls.filter((c) => c.key.startsWith(WEEK))).toHaveLength(3)
  })

  it('hafta düğmeleri adresi değiştirir; boş hafta mesajı', async () => {
    mockApi({
      ...BASE,
      [WEEK]: page([]),
      'GET /api/posts?scheduled_from=2027-01-18&scheduled_to=2027-01-24': page([]),
      'GET /api/posts?scheduled_from=2027-01-04&scheduled_to=2027-01-10': page([]),
    })
    const router = renderAt('/paylasimlar?hafta=2027-01-11')
    expect(await screen.findByText('Bu hafta zamanlanmış paylaşım yok.')).toBeInTheDocument()
    await userEvent.click(screen.getByRole('button', { name: 'Sonraki hafta →' }))
    expect(router.state.location.search).toBe('?hafta=2027-01-18')
    expect(await screen.findByRole('heading', { name: '18 – 24 Ocak 2027' })).toBeInTheDocument()
    await userEvent.click(screen.getByRole('button', { name: '← Önceki hafta' }))
    await userEvent.click(screen.getByRole('button', { name: '← Önceki hafta' }))
    expect(await screen.findByRole('heading', { name: '4 – 10 Ocak 2027' })).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Bu hafta' })).toBeInTheDocument()
  })

  it('görünüm takvim ↔ liste arasında değişir; kontrol bekleyen varsa uyarı', async () => {
    mockApi({
      ...BASE,
      [WEEK]: page([]),
      'GET /api/posts': page([POST]),
      'GET /api/posts?status=PENDING_APPROVAL': page([
        { ...POST, id: 20 },
        { ...POST, id: 21 },
      ]),
    })
    const router = renderAt('/paylasimlar?hafta=2027-01-11')
    const notice = await screen.findByText('2 video kontrolünü bekliyor.')
    expect(notice.closest('[role="status"]')).toBeTruthy()
    expect(screen.getByRole('link', { name: 'Kontrol et' })).toHaveAttribute(
      'href',
      '/paylasimlar/kontrol',
    )
    expect(screen.getByRole('link', { name: /Takvim/ })).toHaveAttribute('aria-current', 'page')
    await userEvent.click(screen.getByRole('link', { name: /Liste/ }))
    expect(router.state.location.search).toBe('?hafta=2027-01-11&gorunum=liste')
    expect(await screen.findByTestId('post-11')).toBeInTheDocument()
    expect(screen.getByRole('link', { name: /Liste/ })).toHaveAttribute('aria-current', 'page')
  })

  it('filtreye uyan paylaşım yoksa filtre temizlenebilir', async () => {
    mockApi({
      ...BASE,
      'GET /api/posts': page([POST]),
      'GET /api/posts?status=FAILED': page([]),
    })
    renderAt('/paylasimlar?gorunum=liste')
    await screen.findByTestId('post-11')
    await userEvent.selectOptions(screen.getByLabelText('Durum'), 'FAILED')
    expect(await screen.findByText('Bu seçimlere uyan paylaşım yok')).toBeInTheDocument()
    await userEvent.click(screen.getByRole('button', { name: 'Filtreleri temizle' }))
    expect(await screen.findByTestId('post-11')).toBeInTheDocument()
  })

  it('ayrıntıda durum sade dille anlatılır; kontrol bekleyen paylaşım kontrol ekranına yönlenir', async () => {
    mockApi({
      ...BASE,
      'GET /api/posts/11': {
        status: 200,
        body: { ...POST, status: 'PENDING_APPROVAL', attempts: [] },
      },
    })
    renderAt('/paylasimlar/11')
    expect(await screen.findByText(/senin kontrolünü bekliyor/)).toBeInTheDocument()
    expect(screen.getByRole('link', { name: 'Videoyu kontrol et' })).toHaveAttribute(
      'href',
      '/paylasimlar/kontrol/11',
    )
  })

  it('ayrıntıda zamanlanmış paylaşımın zamanı değiştirilir ve iptal edilir', async () => {
    let status = 'SCHEDULED'
    const calls = mockApi({
      ...BASE,
      'GET /api/posts/11': () => ({ status: 200, body: { ...POST, status, attempts: [] } }),
      'PATCH /api/posts/11': {
        status: 200,
        body: { ...POST, scheduled_at: '2027-01-11T15:00:00Z' },
      },
      'POST /api/posts/11/cancel': () => {
        status = 'CANCELLED'
        return { status: 200, body: { ...POST, status } }
      },
    })
    renderAt('/paylasimlar/11')
    await userEvent.click(await screen.findByRole('button', { name: 'Zamanı değiştir' }))
    const form = screen.getByRole('form', { name: 'Zamanı değiştir' })
    const input = within(form).getByLabelText('Yeni paylaşım zamanı')
    await userEvent.clear(input)
    await userEvent.type(input, '2027-01-11T18:00')
    await userEvent.click(within(form).getByRole('button', { name: 'Kaydet' }))
    expect(await screen.findByText(/Paylaşım yeni zamana taşındı/)).toBeInTheDocument()
    await userEvent.click(screen.getByRole('button', { name: 'İptal et' }))
    await userEvent.click(
      within(screen.getByRole('dialog')).getByRole('button', { name: 'Paylaşımı iptal et' }),
    )
    expect(await screen.findByText(/video paylaşılmayacak/)).toBeInTheDocument()
    expect(screen.queryByRole('button', { name: 'Zamanı değiştir' })).toBeNull()
    expect(calls.filter((c) => c.key === 'POST /api/posts/11/cancel')).toHaveLength(1)
  })
})
