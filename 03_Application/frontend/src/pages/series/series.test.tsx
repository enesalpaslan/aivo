import { render, screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { createMemoryRouter } from 'react-router'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { setToken } from '../../api/client'
import App from '../../App'
import { seriesErrors, type SeriesDraft } from '../../lib/validation'
import { scheduleSentence } from '../../api/series'
import { routes } from '../../routes'
import { apiError, BUSINESS_USER, MODA_PROFILE, mockApi, quota } from '../../test/fetchMock'

function renderAt(path: string) {
  const router = createMemoryRouter(routes, { initialEntries: [path] })
  render(<App router={router} />)
  return router
}

const ACCOUNTS = [
  {
    id: 3,
    platform: 'INSTAGRAM_REELS',
    handle: '@modakahve',
    status: 'ACTIVE',
    token_expires_at: '2027-03-11T09:00:00Z',
    created_at: '2027-01-10T09:00:00Z',
  },
  {
    id: 4,
    platform: 'YOUTUBE_SHORTS',
    handle: '@modayt',
    status: 'EXPIRED',
    token_expires_at: '2027-01-01T09:00:00Z',
    created_at: '2027-01-10T09:00:00Z',
  },
]
const SERIES = {
  id: 5,
  name: 'Demleme Salıları',
  pillar: 'Kahve demleme ipuçları',
  social_account_id: 3,
  platform: 'INSTAGRAM_REELS',
  account_handle: '@modakahve',
  days: ['TUE', 'FRI'],
  time: '18:00',
  language: 'TR',
  voice: 'TR_FEMALE',
  visual_style: 'MINIMAL',
  target_duration: 30,
  approval_mode: 'MANUAL_APPROVAL',
  status: 'PAUSED',
  pause_reason: null,
  created_at: '2027-01-10T09:00:00Z',
  updated_at: '2027-01-10T09:00:00Z',
}
const topic = (id: number, text: string, position: number | null, status = 'QUEUED') => ({
  id,
  text,
  status,
  position,
  published_at: null,
  created_at: '2027-01-10T09:00:00Z',
})
const TOPICS = [
  topic(1, 'Öğütme inceliği rehberi', null, 'IN_PROGRESS'),
  topic(2, 'V60 ile filtre kahve', 1),
  topic(3, 'Soğuk demleme nasıl yapılır', 2),
]
const BASE = {
  'GET /api/auth/me': { status: 200, body: BUSINESS_USER },
  'GET /api/brand-profile': { status: 200, body: MODA_PROFILE },
  'GET /api/me/quota': quota(1),
  'GET /api/social-accounts': { status: 200, body: ACCOUNTS },
}
const DETAIL = {
  ...BASE,
  'GET /api/series/5': { status: 200, body: SERIES },
  'GET /api/series/5/topics': { status: 200, body: TOPICS },
}

beforeEach(() => {
  localStorage.clear()
  setToken('tok')
})
afterEach(() => {
  vi.unstubAllGlobals()
  vi.restoreAllMocks()
})

describe('seriesErrors (FR-16a, BR-02, BR-14, BR-18; K-46)', () => {
  const ok: SeriesDraft = {
    name: 'Demleme Salıları',
    pillar: 'Kahve demleme ipuçları',
    social_account_id: '3',
    days: ['TUE'],
    time: '18:00',
    language: 'TR',
    voice: 'TR_FEMALE',
    visual_style: 'MINIMAL',
    target_duration: '30',
    approval_mode: 'MANUAL_APPROVAL',
  }
  it('geçerli taslakta hata yok; sınır değerler', () => {
    expect(seriesErrors(ok, 90, 15)).toEqual({})
    expect(seriesErrors({ ...ok, name: 'ab', target_duration: '90' }, 90, 15)).toEqual({})
    expect(seriesErrors({ ...ok, target_duration: '15', time: '23:59' }, 90, 15)).toEqual({})
    expect(seriesErrors({ ...ok, name: 'a'.repeat(80), pillar: 'abc' }, 90, 15)).toEqual({})
  })
  it('her alan için hata', () => {
    const bad = seriesErrors(
      {
        ...ok,
        name: ' a ',
        pillar: 'a'.repeat(201),
        social_account_id: '',
        days: [],
        time: '24:00',
        voice: 'EN_MALE',
        visual_style: '',
        target_duration: '91',
      },
      90,
      15,
    )
    expect(Object.keys(bad).sort()).toEqual(
      [
        'days',
        'name',
        'pillar',
        'social_account_id',
        'target_duration',
        'time',
        'visual_style',
        'voice',
      ].sort(),
    )
    expect(seriesErrors({ ...ok, voice: '' }, 90, 15).voice).toBe('Seslendireni seç.')
    expect(seriesErrors({ ...ok, target_duration: '14' }, 90, 15).target_duration).toContain(
      '15–90',
    )
    expect(seriesErrors({ ...ok, target_duration: '14' }, null, 15).target_duration).toBe(
      'Uzunluk en az 15 saniye olmalı.',
    )
    expect(seriesErrors({ ...ok, target_duration: '3a' }, 90, 15).target_duration).toBe(
      'Uzunluğu tam saniye olarak yaz (örnek: 30).',
    )
  })
})

describe('Seri listesi (FR-16)', () => {
  it('durum rozeti, takvim ve sistem duraklatma nedeni', async () => {
    mockApi({
      ...BASE,
      'GET /api/series': {
        status: 200,
        body: [
          { ...SERIES, status: 'ACTIVE' },
          {
            ...SERIES,
            id: 6,
            name: 'Kış menüsü',
            pause_reason: 'QUEUE_EMPTY',
            social_account_id: null,
            platform: null,
            account_handle: null,
          },
        ],
      },
    })
    renderAt('/otomatik-planlar')
    const row = await screen.findByTestId('plan-5')
    expect(within(row).getByRole('link', { name: 'Demleme Salıları' })).toHaveAttribute(
      'href',
      '/otomatik-planlar/5',
    )
    expect(within(row).getByText('Çalışıyor')).toBeInTheDocument()
    expect(within(row).getByText('Her Salı ve Cuma, 18:00')).toBeInTheDocument()
    expect(within(row).getByText(/Instagram Reels @modakahve/)).toBeInTheDocument()
    const paused = screen.getByTestId('plan-6')
    expect(within(paused).getByText('Beklemede')).toBeInTheDocument()
    expect(within(paused).getByText('Durdu: Sıradaki konular bitti')).toBeInTheDocument()
    expect(within(paused).getByText('Hesap kaldırıldı')).toBeInTheDocument()
    expect(screen.getByRole('link', { name: 'Yeni plan' })).toHaveAttribute(
      'href',
      '/otomatik-planlar/yeni',
    )
  })
  it('boş liste', async () => {
    mockApi({ ...BASE, 'GET /api/series': { status: 200, body: [] } })
    renderAt('/otomatik-planlar')
    expect(await screen.findByText('Henüz otomatik planın yok')).toBeInTheDocument()
    expect(screen.getByRole('link', { name: 'İlk planını kur' })).toHaveAttribute(
      'href',
      '/otomatik-planlar/yeni',
    )
    expect(screen.queryByRole('link', { name: 'Yeni plan' })).toBeNull()
  })
})

describe('Seri formu (FR-16a, c)', () => {
  it('ön doğrulama, sonra doğru gövdeyle oluşturur ve detaya gider', async () => {
    const calls = mockApi({
      ...DETAIL,
      'POST /api/series': { status: 201, body: SERIES },
    })
    const router = renderAt('/otomatik-planlar/yeni')
    const user = userEvent.setup()
    await user.click(await screen.findByRole('button', { name: 'Planı kaydet' }))
    expect(screen.getByText('En az bir paylaşım günü seç.')).toBeInTheDocument()
    expect(screen.getByText('Paylaşılacak hesabı seç.')).toBeInTheDocument()
    expect(screen.getByText('Gün seçince planın burada özetlenir.')).toBeInTheDocument()
    expect(calls.some((c) => c.key === 'POST /api/series')).toBe(false)

    await user.type(screen.getByLabelText('Planın adı'), 'Demleme Salıları')
    await user.type(screen.getByLabelText('Planın konusu'), 'Kahve demleme ipuçları')
    await user.selectOptions(screen.getByLabelText('Hangi hesapta?'), '3')
    await user.click(screen.getByLabelText('Cuma'))
    await user.click(screen.getByLabelText('Salı'))
    expect(screen.getByText('Her Salı ve Cuma, 18:00')).toBeInTheDocument()
    // Varsayılanlar: Kadın sesi (Türkçe), Gerçekçi fotoğraf, 30 sn
    expect(screen.getByLabelText('Seslendiren')).toHaveValue('TR_FEMALE')
    await user.click(screen.getByLabelText(/Sade ve modern/))
    expect(screen.getByText('Bu hesap için 15–90 saniye olabilir.')).toBeInTheDocument()
    await user.click(screen.getByLabelText(/Kontrol etmeden paylaş/))
    await user.click(screen.getByRole('button', { name: 'Planı kaydet' }))

    expect(calls.find((c) => c.key === 'POST /api/series')?.body).toEqual({
      name: 'Demleme Salıları',
      pillar: 'Kahve demleme ipuçları',
      social_account_id: 3,
      days: ['TUE', 'FRI'], // haftanın sırasıyla
      time: '18:00',
      language: 'TR',
      voice: 'TR_FEMALE',
      visual_style: 'MINIMAL',
      target_duration: 30,
      approval_mode: 'AUTO_PUBLISH',
    })
    await screen.findByRole('heading', { name: /Demleme Salıları/ })
    expect(router.state.location.pathname).toBe('/otomatik-planlar/5')
  })

  it('sunucu alan hatası ilgili alanın yanında', async () => {
    mockApi({
      ...DETAIL,
      'PATCH /api/series/5': apiError(422, 'VALIDATION_ERROR', { name: 'VALIDATION_ERROR' }),
    })
    renderAt('/otomatik-planlar/5/duzenle')
    const user = userEvent.setup()
    expect(await screen.findByLabelText('Planın adı')).toHaveValue('Demleme Salıları')
    expect(screen.getByLabelText('Salı')).toBeChecked()
    await user.click(screen.getByRole('button', { name: 'Kaydet' }))
    expect(screen.getByLabelText('Planın adı')).toHaveAttribute('aria-invalid', 'true')
  })

  it.each([
    ['ACTIVE', 'Ayarları değiştirmek için önce planı beklet.'],
    ['STOPPED', 'Sonlandırılmış planın ayarları değiştirilemez.'],
  ])('%s seride düzenleme formu açılmaz', async (status, message) => {
    mockApi({ ...DETAIL, 'GET /api/series/5': { status: 200, body: { ...SERIES, status } } })
    renderAt('/otomatik-planlar/5/duzenle')
    expect(await screen.findByText(message)).toBeInTheDocument()
    expect(screen.queryByRole('button', { name: 'Kaydet' })).toBeNull()
  })

  it('bağlı hesap yoksa yönlendirir', async () => {
    mockApi({ ...BASE, 'GET /api/social-accounts': { status: 200, body: [] } })
    renderAt('/otomatik-planlar/yeni')
    expect(await screen.findByText('Önce bir hesap bağla')).toBeInTheDocument()
    expect(screen.getByRole('link', { name: 'Hesap bağla' })).toHaveAttribute('href', '/hesaplar')
  })
})

describe('Seri durumu (FR-16b, d)', () => {
  it('aktifleştirme hatası Türkçe gösterilir; kuyruk değişince kalkar', async () => {
    const calls = mockApi({
      ...DETAIL,
      'POST /api/series/5/activate': apiError(409, 'QUEUE_EMPTY'),
      'POST /api/series/5/topics': { status: 201, body: [...TOPICS, topic(4, 'Latte art', 3)] },
    })
    renderAt('/otomatik-planlar/5')
    const user = userEvent.setup()
    expect(await screen.findByText('Plan beklemede')).toBeInTheDocument()
    await user.click(await screen.findByRole('button', { name: 'Başlat' }))
    expect(
      await screen.findByText('Sırada konu yok; önce en az bir konu ekle.'),
    ).toBeInTheDocument()
    expect(calls.some((c) => c.key === 'POST /api/series/5/activate')).toBe(true)
    await user.type(screen.getByLabelText('Yeni konu'), 'Latte art için ipuçları')
    await user.click(screen.getByRole('button', { name: 'Konu ekle' }))
    await screen.findByText('Latte art')
    expect(screen.queryByText('Sırada konu yok; önce en az bir konu ekle.')).toBeNull()
  })

  it('aktif seride duraklat; düzenleme yok', async () => {
    const calls = mockApi({
      ...DETAIL,
      'GET /api/series/5': { status: 200, body: { ...SERIES, status: 'ACTIVE' } },
      'POST /api/series/5/pause': { status: 200, body: SERIES },
    })
    renderAt('/otomatik-planlar/5')
    await userEvent.click(await screen.findByRole('button', { name: 'Beklet' }))
    expect(calls.some((c) => c.key === 'POST /api/series/5/pause')).toBe(true)
    expect(screen.queryByRole('link', { name: 'Ayarları düzenle' })).toBeNull()
  })

  it('durdurma uyarıyla onaylanır; vazgeçilebilir', async () => {
    const calls = mockApi({
      ...DETAIL,
      'POST /api/series/5/stop': { status: 200, body: { ...SERIES, status: 'STOPPED' } },
    })
    renderAt('/otomatik-planlar/5')
    const user = userEvent.setup()
    await user.click(await screen.findByRole('button', { name: 'Sonlandır' }))
    const dialog = screen.getByRole('dialog')
    expect(within(dialog).getByText(/yeniden başlatılamaz/)).toBeInTheDocument()
    await user.click(within(dialog).getByRole('button', { name: 'Vazgeç' }))
    expect(calls.some((c) => c.key === 'POST /api/series/5/stop')).toBe(false)
    await user.click(screen.getByRole('button', { name: 'Sonlandır' }))
    await user.click(screen.getByRole('button', { name: 'Planı sonlandır' }))
    expect(calls.some((c) => c.key === 'POST /api/series/5/stop')).toBe(true)
  })

  it('durdurulmuş seride işlem yok, kuyruk salt okunur', async () => {
    mockApi({
      ...DETAIL,
      'GET /api/series/5': {
        status: 200,
        body: { ...SERIES, status: 'STOPPED', pause_reason: null },
      },
    })
    renderAt('/otomatik-planlar/5')
    expect(await screen.findByText('Bu plan sonlandırıldı')).toBeInTheDocument()
    expect(screen.queryByRole('button', { name: 'Sonlandır' })).toBeNull()
    expect(screen.queryByRole('button', { name: 'Konu ekle' })).toBeNull()
    expect(await screen.findByRole('button', { name: /Sil: V60/ })).toBeDisabled()
  })

  it('sistem duraklatma uyarısı', async () => {
    mockApi({
      ...DETAIL,
      'GET /api/series/5': { status: 200, body: { ...SERIES, pause_reason: 'QUOTA_EXCEEDED' } },
    })
    renderAt('/otomatik-planlar/5')
    expect(await screen.findByText('Plan durdu: Bu ayki video hakkın doldu')).toBeInTheDocument()
    expect(screen.getByText(/ayın başında yenilenince/)).toBeInTheDocument()
  })
})

describe('Konu kuyruğu (FR-17a, BR-15)', () => {
  it('üretimdeki konu taşınamaz/silinemez; taşı ve sil isteği', async () => {
    const calls = mockApi({
      ...DETAIL,
      'PATCH /api/series/5/topics/2': { status: 200, body: [TOPICS[0], TOPICS[2], TOPICS[1]] },
      'DELETE /api/series/5/topics/3': { status: 200, body: [TOPICS[0], TOPICS[1]] },
    })
    renderAt('/otomatik-planlar/5')
    const user = userEvent.setup()
    const inProgress = (await screen.findByText('Öğütme inceliği rehberi')).closest('li')!
    expect(within(inProgress).getByText('Hazırlanıyor')).toBeInTheDocument()
    expect(within(inProgress).queryByRole('button')).toBeNull()
    expect(screen.getByRole('button', { name: /Yukarı taşı: V60/ })).toBeDisabled()
    expect(screen.getByRole('button', { name: /Aşağı taşı: Soğuk/ })).toBeDisabled()
    expect(screen.getByTestId('queue-count')).toHaveTextContent('2/100 konu')

    await user.click(screen.getByRole('button', { name: /Aşağı taşı: V60/ }))
    expect(calls.find((c) => c.key === 'PATCH /api/series/5/topics/2')?.body).toEqual({
      position: 2,
    })
    await user.click(await screen.findByRole('button', { name: /Sil: Soğuk/ }))
    expect(calls.some((c) => c.key === 'DELETE /api/series/5/topics/3')).toBe(true)
    await screen.findByText('1/100 konu')
  })

  it('konu ekleme: ön doğrulama, tekrar hatası, başarı', async () => {
    let reply: { status: number; body?: unknown } = apiError(409, 'TOPIC_DUPLICATE')
    const calls = mockApi({
      ...DETAIL,
      'POST /api/series/5/topics': () => reply,
    })
    renderAt('/otomatik-planlar/5')
    const user = userEvent.setup()
    const box = await screen.findByLabelText('Yeni konu')
    await user.type(box, 'kısa')
    await user.click(screen.getByRole('button', { name: 'Konu ekle' }))
    expect(screen.getByText('Konu 10–500 karakter olmalı.')).toBeInTheDocument()
    expect(calls.some((c) => c.key === 'POST /api/series/5/topics')).toBe(false)

    await user.clear(box)
    await user.type(box, '  v60 ile filtre kahve ')
    await user.click(screen.getByRole('button', { name: 'Konu ekle' }))
    expect(await screen.findByText('Bu konu bu planda zaten var.')).toBeInTheDocument()
    expect(calls.find((c) => c.key === 'POST /api/series/5/topics')?.body).toEqual({
      text: 'v60 ile filtre kahve',
    })

    reply = { status: 201, body: [...TOPICS, topic(4, 'Latte art için ipuçları', 3)] }
    await user.clear(box)
    await user.type(box, 'Latte art için ipuçları')
    await user.click(screen.getByRole('button', { name: 'Konu ekle' }))
    expect(await screen.findByText('Latte art için ipuçları')).toBeInTheDocument()
    expect(box).toHaveValue('')
  })
})

describe('AI konu önerisi (FR-17b)', () => {
  it('öneriler kuyruğa eklenmez; seçilen eklenir', async () => {
    const calls = mockApi({
      ...DETAIL,
      'POST /api/series/5/topics/suggest': {
        status: 200,
        body: { suggestions: ['Latte art için ipuçları', 'Espresso ile filtre farkı'] },
      },
      'POST /api/series/5/topics': {
        status: 201,
        body: [...TOPICS, topic(4, 'Espresso ile filtre farkı', 3)],
      },
    })
    renderAt('/otomatik-planlar/5')
    const user = userEvent.setup()
    await user.click(await screen.findByRole('button', { name: 'Konu öner' }))
    const list = await screen.findByLabelText('Konu önerileri')
    expect(within(list).getAllByRole('listitem')).toHaveLength(2)
    expect(calls.some((c) => c.key === 'POST /api/series/5/topics')).toBe(false)

    const item = within(list).getByText('Espresso ile filtre farkı').closest('li')!
    await user.click(within(item).getByRole('button', { name: 'Sıraya ekle' }))
    expect(calls.find((c) => c.key === 'POST /api/series/5/topics')?.body).toEqual({
      text: 'Espresso ile filtre farkı',
    })
    expect(await within(item).findByText('Eklendi')).toBeInTheDocument()
  })

  it('AI hatası ve boş öneri', async () => {
    let reply: { status: number; body?: unknown } = apiError(503, 'AI_SERVICE_UNAVAILABLE')
    mockApi({ ...DETAIL, 'POST /api/series/5/topics/suggest': () => reply })
    renderAt('/otomatik-planlar/5')
    const user = userEvent.setup()
    await user.click(await screen.findByRole('button', { name: 'Konu öner' }))
    expect(await screen.findByText(/Yapay zekâ servisine şu an ulaşılamıyor/)).toBeInTheDocument()
    reply = { status: 200, body: { suggestions: [] } }
    await user.click(screen.getByRole('button', { name: 'Konu öner' }))
    expect(await screen.findByText('Şu an yeni bir öneri bulunamadı.')).toBeInTheDocument()
  })
})

describe('Test modu: sıradaki videoyu şimdi üret (C-07a)', () => {
  const ACTIVE = {
    ...DETAIL,
    'GET /api/series/5': { status: 200, body: { ...SERIES, status: 'ACTIVE' } },
  }

  it('test modu kapalıysa (404) düğme yok', async () => {
    mockApi({ ...ACTIVE, 'GET /api/test/clock': apiError(404, 'NOT_FOUND') })
    renderAt('/otomatik-planlar/5')
    await screen.findByRole('button', { name: 'Beklet' })
    expect(screen.queryByRole('button', { name: 'Sıradaki videoyu şimdi üret' })).toBeNull()
  })

  it('test modunda (işletmeye 403) çalıştırır ve sonucu gösterir', async () => {
    const calls = mockApi({
      ...ACTIVE,
      'GET /api/test/clock': apiError(403, 'FORBIDDEN'),
      'POST /api/test/series/5/run-next': {
        status: 201,
        body: { id: 9, slot_at: '2027-01-12T15:00:00Z', status: 'RUNNING', reason: null },
      },
    })
    renderAt('/otomatik-planlar/5')
    await userEvent.click(
      await screen.findByRole('button', { name: 'Sıradaki videoyu şimdi üret' }),
    )
    expect(calls.some((c) => c.key === 'POST /api/test/series/5/run-next')).toBe(true)
    expect(await screen.findByText(/paylaşımı için üretim: üretim başladı/)).toBeTruthy()
  })

  it('atlanan çalıştırmanın nedeni Türkçe; sunucu hatası gösterilir', async () => {
    let reply = {
      status: 201,
      body: {
        id: 9,
        slot_at: '2027-01-12T15:00:00Z',
        status: 'SKIPPED',
        reason: 'QUEUE_EMPTY',
      } as unknown,
    }
    mockApi({
      ...ACTIVE,
      'GET /api/test/clock': { status: 200, body: { now: '2027-01-10T09:00:00Z' } },
      'POST /api/test/series/5/run-next': () => reply,
    })
    renderAt('/otomatik-planlar/5')
    const button = await screen.findByRole('button', { name: 'Sıradaki videoyu şimdi üret' })
    await userEvent.click(button)
    expect(await screen.findByText(/atlandı — Sırada konu yok/)).toBeTruthy()
    reply = apiError(409, 'SERIES_STATE_INVALID')
    await userEvent.click(button)
    expect(
      await screen.findByText('Otomatik plan şu anki durumunda bu işlem yapılamıyor.'),
    ).toBeTruthy()
  })

  it('aktif olmayan seride panel yok', async () => {
    mockApi({ ...DETAIL, 'GET /api/test/clock': apiError(403, 'FORBIDDEN') })
    renderAt('/otomatik-planlar/5')
    await screen.findByRole('button', { name: 'Başlat' })
    expect(screen.queryByRole('button', { name: 'Sıradaki videoyu şimdi üret' })).toBeNull()
  })
})

describe('Çalıştırma geçmişi (FR-18e)', () => {
  const run = (id: number, extra: object) => ({
    id,
    slot_at: '2027-01-12T15:00:00Z',
    topic_id: null,
    topic_text: null,
    status: 'SKIPPED',
    reason: null,
    project_id: null,
    post_id: null,
    post_status: null,
    created_at: '2027-01-11T15:00:00Z',
    finished_at: '2027-01-11T15:00:00Z',
    ...extra,
  })

  it('boş geçmiş', async () => {
    mockApi({ ...DETAIL, 'GET /api/series/5/runs': { status: 200, body: [] } })
    renderAt('/otomatik-planlar/5')
    expect(await screen.findByText(/Henüz otomatik üretim olmadı/)).toBeTruthy()
  })

  it('slot, konu, durum, Türkçe neden, proje ve yayın bağlantıları', async () => {
    mockApi({
      ...DETAIL,
      'GET /api/series/5/runs': {
        status: 200,
        body: [
          run(3, { reason: 'INTERRUPTED' }),
          run(2, { reason: 'RENDER_TIMEOUT', topic_text: 'Soğuk demleme', project_id: 8 }),
          run(1, {
            status: 'COMPLETED',
            topic_text: 'V60 ile filtre kahve',
            project_id: 7,
            post_id: 11,
            post_status: 'PENDING_APPROVAL',
          }),
          run(4, { status: 'RUNNING', reason: 'QUEUE_EMPTY' }),
          run(5, { reason: 'XYZ' }),
        ],
      },
    })
    renderAt('/otomatik-planlar/5')
    const done = await screen.findByTestId('run-1')
    expect(within(done).getByText('Tamamlandı')).toBeTruthy()
    expect(within(done).getByText('V60 ile filtre kahve')).toBeTruthy()
    expect(within(done).getByRole('link', { name: 'Videoyu aç' }).getAttribute('href')).toBe(
      '/videolar/7',
    )
    const post = within(done).getByRole('link', { name: 'Paylaşım: Kontrolünü bekliyor' })
    expect(post.getAttribute('href')).toBe('/paylasimlar/11')
    expect(within(screen.getByTestId('run-3')).getByText(/yeniden başlatıldığı/)).toBeTruthy()
    expect(within(screen.getByTestId('run-2')).getByText(/10 dakika/)).toBeTruthy()
    expect(
      within(screen.getByTestId('run-4')).getByText('Sırada konu yok; önce en az bir konu ekle.'),
    ).toBeTruthy()
    expect(within(screen.getByTestId('run-5')).getByText('XYZ')).toBeTruthy()
  })

  it('üretim sürerken tablo kendiliğinden yenilenir', async () => {
    let status = 'RUNNING'
    mockApi({
      ...DETAIL,
      'GET /api/series/5/runs': () => ({ status: 200, body: [run(1, { status })] }),
    })
    renderAt('/otomatik-planlar/5')
    expect(await screen.findByText('Üretiliyor')).toBeTruthy()
    status = 'COMPLETED'
    expect(await screen.findByText('Tamamlandı', {}, { timeout: 5000 })).toBeTruthy()
  }, 10000)
})

describe('Planın durumu ve takvim cümlesi (FR-16, BR-16)', () => {
  it('scheduleSentence: gün sırası, her gün, hafta içi', () => {
    expect(scheduleSentence(['FRI', 'TUE'], '18:00')).toBe('Her Salı ve Cuma, 18:00')
    expect(scheduleSentence(['MON', 'WED', 'SUN'], '09:30')).toBe(
      'Her Pazartesi, Çarşamba ve Pazar, 09:30',
    )
    expect(scheduleSentence(['SAT'], '')).toBe('Her Cumartesi')
    expect(scheduleSentence(['MON', 'TUE', 'WED', 'THU', 'FRI', 'SAT', 'SUN'], '12:00')).toBe(
      'Her gün, 12:00',
    )
    expect(scheduleSentence(['MON', 'TUE', 'WED', 'THU', 'FRI'], '12:00')).toBe(
      'Hafta içi her gün, 12:00',
    )
    expect(scheduleSentence([], '12:00')).toBe('')
  })

  it('çalışan plan sıradaki üretimi ve kontrol yükümlülüğünü söyler', async () => {
    vi.useFakeTimers({ toFake: ['Date'] })
    vi.setSystemTime(new Date('2027-01-11T07:00:00Z')) // Pazartesi 10:00
    mockApi({
      ...DETAIL,
      'GET /api/series/5': { status: 200, body: { ...SERIES, status: 'ACTIVE' } },
      'GET /api/series/5/runs': { status: 200, body: [] },
      'GET /api/test/clock': apiError(404, 'NOT_FOUND'),
    })
    renderAt('/otomatik-planlar/5')
    const box = await screen.findByRole('region', { name: 'Planın durumu' })
    expect(within(box).getByText('Plan çalışıyor')).toBeInTheDocument()
    expect(box).toHaveTextContent(
      'Sıradaki video Pazartesi 11 Ocak 18:00 hazırlanır, Salı 12 Ocak 18:00 paylaşılır.',
    )
    expect(within(box).getByRole('link', { name: 'Kontrol bekleyenler' })).toHaveAttribute(
      'href',
      '/paylasimlar/kontrol',
    )
    expect(screen.getByText('Her Salı ve Cuma, 18:00')).toBeInTheDocument()
    vi.useRealTimers()
  })

  it('bekleyen planda konu yoksa önce konu eklemeyi söyler; çalışan planda uyarır', async () => {
    mockApi({
      ...DETAIL,
      'GET /api/series/5/topics': { status: 200, body: [] },
      'GET /api/series/5/runs': { status: 200, body: [] },
    })
    renderAt('/otomatik-planlar/5')
    expect(await screen.findByText(/en az bir konu ekle/)).toBeInTheDocument()
    expect(screen.getByText(/Henüz konu yok/)).toBeInTheDocument()
  })

  it('hesaba ulaşılamayınca hesaplara yönlendirir', async () => {
    mockApi({
      ...DETAIL,
      'GET /api/series/5': {
        status: 200,
        body: { ...SERIES, pause_reason: 'ACCOUNT_NOT_AVAILABLE' },
      },
      'GET /api/series/5/runs': { status: 200, body: [] },
    })
    renderAt('/otomatik-planlar/5')
    const box = await screen.findByRole('region', { name: 'Planın durumu' })
    expect(
      await within(box).findByText('Plan durdu: Paylaşım yapılacak hesaba ulaşılamıyor'),
    ).toBeInTheDocument()
    expect(within(box).getByRole('link', { name: 'Bağlı hesaplar' })).toHaveAttribute(
      'href',
      '/hesaplar',
    )
  })
})
