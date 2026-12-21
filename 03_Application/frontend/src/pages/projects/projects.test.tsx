import { render, screen, waitFor, within } from '@testing-library/react'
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
  READY_PROJECT,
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

beforeEach(() => {
  localStorage.clear()
  setToken('tok')
})
afterEach(() => vi.unstubAllGlobals())

describe('proje oluşturma (FR-05, MT-04/1–2)', () => {
  it('dil EN iken yalnızca İngilizce sesler listelenir ve TR sesi temizlenir', async () => {
    mockApi(BASE)
    renderAt('/videolar/yeni')
    const user = userEvent.setup()
    const voice = await screen.findByLabelText('Seslendiren')
    await user.selectOptions(voice, 'Kadın sesi (Türkçe)')
    await user.selectOptions(screen.getByLabelText('Video dili'), 'İngilizce')
    const options = within(voice)
      .getAllByRole('option')
      .map((o) => o.textContent)
    expect(options).toEqual(['Seç…', 'Kadın sesi (İngilizce)', 'Erkek sesi (İngilizce)'])
    expect(voice).toHaveValue('')
  })

  it('hatalı alanlar istek gönderilmeden işaretlenir; süre sınırı platformdan gelir', async () => {
    const calls = mockApi(BASE)
    renderAt('/videolar/yeni')
    const user = userEvent.setup()
    await user.type(await screen.findByLabelText('Video ne hakkında?'), 'Yeni menü')
    await user.click(screen.getByLabelText(/YouTube Shorts/))
    await user.click(screen.getByLabelText(/TikTok/))
    const duration = screen.getByLabelText('Video uzunluğu (saniye)')
    await user.clear(duration)
    await user.type(duration, '61')
    expect(duration).toHaveAccessibleDescription(/15–60 saniye/)
    await user.click(screen.getByRole('button', { name: 'Devam et: video metni' }))
    expect(screen.getByLabelText('Video ne hakkında?')).toHaveAccessibleDescription(
      /10–500 karakter/,
    )
    expect(duration).toHaveAccessibleDescription(/uzunluk 15–60 saniye olmalı/)
    expect(screen.getByLabelText('Seslendiren')).toHaveValue('TR_FEMALE')
    expect(screen.getByLabelText(/Gerçekçi fotoğraf/)).toBeChecked()
    expect(calls.filter((c) => c.key === 'POST /api/projects')).toHaveLength(0)
  })

  it('platform seçilmezse hata gösterilir', async () => {
    mockApi(BASE)
    renderAt('/videolar/yeni')
    const user = userEvent.setup()
    await user.click(await screen.findByRole('button', { name: 'Devam et: video metni' }))
    expect(screen.getByText('En az bir platform seç.')).toHaveAttribute('role', 'alert')
  })

  it('geçerli form gönderilir ve proje sayfasına gidilir', async () => {
    const calls = mockApi({
      ...BASE,
      'POST /api/projects': { status: 201, body: DRAFT_PROJECT },
      'GET /api/projects/7': { status: 200, body: DRAFT_PROJECT },
    })
    const router = renderAt('/videolar/yeni')
    const user = userEvent.setup()
    await user.type(
      await screen.findByLabelText('Video ne hakkında?'),
      '  Filtre kahve nasıl demlenir? ',
    )
    await user.click(screen.getByLabelText(/Instagram Reels/))
    await user.click(screen.getByLabelText(/TikTok/))
    await user.selectOptions(screen.getByLabelText('Seslendiren'), 'Kadın sesi (Türkçe)')
    await user.click(screen.getByLabelText(/Sade ve modern/))
    const duration = screen.getByLabelText('Video uzunluğu (saniye)')
    await user.clear(duration)
    await user.type(duration, '45')
    await user.click(screen.getByRole('button', { name: 'Devam et: video metni' }))
    expect(await screen.findByTestId('status')).toHaveTextContent('Metin bekliyor')
    expect(router.state.location.pathname).toBe('/videolar/7')
    expect(calls.find((c) => c.key === 'POST /api/projects')?.body).toEqual({
      topic: 'Filtre kahve nasıl demlenir?',
      target_platforms: ['INSTAGRAM_REELS', 'TIKTOK'],
      language: 'TR',
      voice: 'TR_FEMALE',
      visual_style: 'MINIMAL',
      target_duration: 45,
    })
  })

  it('sunucu alan hatası alanın yanında, genel hata kutuda gösterilir', async () => {
    let reply = apiError(400, 'VALIDATION_ERROR', { target_duration: 'VALIDATION_ERROR' })
    mockApi({ ...BASE, 'POST /api/projects': () => reply })
    renderAt('/videolar/yeni')
    const user = userEvent.setup()
    await user.type(
      await screen.findByLabelText('Video ne hakkında?'),
      'Filtre kahve nasıl demlenir?',
    )
    await user.click(screen.getByLabelText(/TikTok/))
    await user.selectOptions(screen.getByLabelText('Seslendiren'), 'Erkek sesi (Türkçe)')
    await user.click(screen.getByLabelText(/Gerçekçi fotoğraf/))
    await user.click(screen.getByRole('button', { name: 'Devam et: video metni' }))
    expect(await screen.findByLabelText('Video uzunluğu (saniye)')).toHaveAccessibleDescription(
      /işaretli alanları düzelt/,
    )
    reply = apiError(500, 'INTERNAL_ERROR')
    await user.click(screen.getByRole('button', { name: 'Devam et: video metni' }))
    expect(await screen.findByRole('alert')).toHaveTextContent('Beklenmeyen bir sorun')
  })

  it('marka profili yoksa profil ekranına yönlenir', async () => {
    mockApi({ ...BASE, 'GET /api/brand-profile': { status: 200, body: null } })
    const router = renderAt('/videolar/yeni')
    await screen.findByRole('heading', { name: 'Markam' })
    expect(router.state.location.pathname).toBe('/markam')
  })
})

describe('proje listesi (FR-13a, MT-04/7)', () => {
  const page = (items: unknown[], total = items.length, p = 1) => ({
    status: 200,
    body: { items, page: p, page_size: 20, total },
  })

  it('durum filtresi sorguya eklenir; sayfalama çalışır', async () => {
    const calls = mockApi({
      ...BASE,
      'GET /api/projects': page([DRAFT_PROJECT, { ...READY_PROJECT, id: 8 }], 45),
      'GET /api/projects?status=SCRIPT_READY': page([{ ...READY_PROJECT, id: 8 }]),
      'GET /api/projects?status=SCRIPT_READY&platform=TIKTOK&created_from=2026-12-01&created_to=2026-12-31':
        page([]),
      'GET /api/projects?page=2': page([{ ...DRAFT_PROJECT, id: 30 }], 45, 2),
    })
    renderAt('/videolar')
    const user = userEvent.setup()
    expect(await screen.findByText('Filtre kahve nasıl demlenir?')).toBeInTheDocument()
    expect(screen.getByText('Sayfa 1 / 3 (45 video)')).toBeInTheDocument()
    await user.click(screen.getByRole('button', { name: 'Sonraki' }))
    expect(await screen.findByText('Sayfa 2 / 3 (45 video)')).toBeInTheDocument()
    await user.click(screen.getByRole('button', { name: 'Önceki' }))
    await screen.findByText('Sayfa 1 / 3 (45 video)')
    await user.selectOptions(screen.getByLabelText('Durum'), 'Metin hazır')
    await waitFor(() => expect(screen.queryByText('Filtre kahve nasıl demlenir?')).toBeNull())
    expect(screen.getByRole('link', { name: 'Filtre kahve rehberi' })).toHaveAttribute(
      'href',
      '/videolar/8',
    )
    await user.selectOptions(screen.getByLabelText('Platform'), 'TikTok')
    mockApi({
      ...BASE,
      'GET /api/projects?status=SCRIPT_READY&platform=TIKTOK': page([]),
      'GET /api/projects?status=SCRIPT_READY&platform=TIKTOK&created_from=2026-12-01': page([]),
      'GET /api/projects?status=SCRIPT_READY&platform=TIKTOK&created_from=2026-12-01&created_to=2026-12-31':
        page([]),
    })
    await user.type(screen.getByLabelText('Başlangıç tarihi'), '2026-12-01')
    await user.type(screen.getByLabelText('Bitiş tarihi'), '2026-12-31')
    expect(await screen.findByText('Bu seçimlere uyan video yok')).toBeInTheDocument()
    expect(calls.some((c) => c.key === 'GET /api/projects?status=SCRIPT_READY')).toBe(true)
    mockApi({ ...BASE, 'GET /api/projects': page([{ ...DRAFT_PROJECT, id: 31 }], 1) })
    await user.click(screen.getByRole('button', { name: 'Filtreleri temizle' }))
    expect(await screen.findByText('Filtre kahve nasıl demlenir?')).toBeInTheDocument()
    expect(screen.getByLabelText('Durum')).toHaveValue('')
  })

  it('hiç video yoksa ilk videoyu oluşturmaya yönlendirir; tek sayfada sayfalama gizli', async () => {
    mockApi({ ...BASE, 'GET /api/projects': page([]) })
    renderAt('/videolar')
    expect(await screen.findByText('Henüz videon yok')).toBeInTheDocument()
    expect(screen.getByRole('link', { name: 'İlk videonu oluştur' })).toHaveAttribute(
      'href',
      '/videolar/yeni',
    )
    expect(screen.queryByRole('navigation', { name: 'Sayfalar' })).toBeNull()
    expect(screen.queryByRole('form', { name: 'Filtreler' })).toBeNull()
  })

  it('liste hatası gösterilir', async () => {
    mockApi({ ...BASE, 'GET /api/projects': apiError(500, 'INTERNAL_ERROR') })
    renderAt('/videolar')
    expect(await screen.findByRole('alert')).toHaveTextContent('Beklenmeyen bir sorun')
  })
})

describe('proje detayı ve senaryo (FR-06, FR-07, MT-04/3–6)', () => {
  it('AI ile senaryo üretilir; durum ve sahneler güncellenir', async () => {
    mockApi({
      ...BASE,
      'GET /api/projects/7': { status: 200, body: DRAFT_PROJECT },
      'POST /api/projects/7/script': { status: 200, body: READY_PROJECT },
    })
    renderAt('/videolar/7')
    const user = userEvent.setup()
    expect(await screen.findByText('Videonun metnini hazırla')).toBeInTheDocument()
    await user.click(screen.getByRole('button', { name: 'Yapay zekâ yazsın' }))
    expect(await screen.findByTestId('status')).toHaveTextContent('Metin hazır')
    expect(screen.getAllByRole('listitem', { name: /Sahne \d/ })).toHaveLength(4)
    expect(screen.getByRole('button', { name: 'Yapay zekâ yeniden yazsın' })).toBeInTheDocument()
  })

  it('AI hatası mesajla gösterilir, proje taslak kalır (AC-04.4)', async () => {
    mockApi({
      ...BASE,
      'GET /api/projects/7': { status: 200, body: DRAFT_PROJECT },
      'POST /api/projects/7/script': apiError(503, 'AI_SERVICE_UNAVAILABLE'),
    })
    renderAt('/videolar/7')
    const user = userEvent.setup()
    await user.click(await screen.findByRole('button', { name: 'Yapay zekâ yazsın' }))
    expect(await screen.findByRole('alert')).toHaveTextContent('Yapay zekâ servisine şu an')
    expect(screen.getByTestId('status')).toHaveTextContent('Metin bekliyor')
  })

  it('kendi senaryosu: 4 paragraf gönderilir; yasaklı kelime işaretlenir (AC-04.6, AC-12.5)', async () => {
    let reply: unknown = apiError(400, 'BRAND_WORD_VIOLATION', { text: 'BRAND_WORD_VIOLATION' })
    const calls = mockApi({
      ...BASE,
      'GET /api/projects/7': { status: 200, body: DRAFT_PROJECT },
      'POST /api/projects/7/script/manual': () => reply as { status: number },
    })
    renderAt('/videolar/7')
    const user = userEvent.setup()
    await user.click(await screen.findByRole('button', { name: 'Kendim yazacağım' }))
    await user.type(screen.getByLabelText('Video başlığı'), 'Kış menüsü')
    const text = screen.getByLabelText('Video metni')
    await user.click(screen.getByRole('button', { name: 'Metni kaydet' }))
    expect(text).toHaveAccessibleDescription(/50–1600 karakter/)
    const body = [
      'Kahvelerimiz artık daha ucuza geliyor.',
      'İkinci paragraf.',
      'Üçüncü paragraf.',
      'Dördüncü paragraf.',
    ].join('\n\n')
    await user.click(text)
    await user.paste(body)
    expect(text).toHaveAccessibleDescription(/4 paragraf/)
    await user.click(screen.getByRole('button', { name: 'Metni kaydet' }))
    expect(await screen.findByText('Markanda kullanılmayan kelime: “ucuza”')).toBeInTheDocument()
    expect(text).toHaveAccessibleDescription(/Asla kullanılmasın/)
    reply = { status: 200, body: READY_PROJECT }
    await user.clear(text)
    await user.click(text)
    await user.paste(body.replace('ucuza', 'uygun'))
    await user.click(screen.getByRole('button', { name: 'Metni kaydet' }))
    expect(await screen.findByTestId('status')).toHaveTextContent('Metin hazır')
    const sent = calls.filter((c) => c.key === 'POST /api/projects/7/script/manual')
    expect(sent.at(-1)?.body).toEqual({ title: 'Kış menüsü', text: body.replace('ucuza', 'uygun') })
  })

  it('kendi senaryosu formu vazgeç ile kapanır; sunucu genel hatası gösterilir', async () => {
    mockApi({
      ...BASE,
      'GET /api/projects/7': { status: 200, body: DRAFT_PROJECT },
      'POST /api/projects/7/script/manual': apiError(409, 'PROJECT_STATE_INVALID'),
    })
    renderAt('/videolar/7')
    const user = userEvent.setup()
    await user.click(await screen.findByRole('button', { name: 'Kendim yazacağım' }))
    await user.type(screen.getByLabelText('Video başlığı'), 'Başlık')
    await user.click(screen.getByLabelText('Video metni'))
    await user.paste(['a'.repeat(20), 'b'.repeat(20), 'c'.repeat(20)].join('\n\n'))
    await user.click(screen.getByRole('button', { name: 'Metni kaydet' }))
    expect(await screen.findByRole('alert')).toHaveTextContent('Video şu anki durumunda')
    await user.click(screen.getByRole('button', { name: 'Vazgeç' }))
    expect(screen.queryByLabelText('Video metni')).toBeNull()
  })

  it('sahne ekle, sil, taşı ve kaydet (MT-04/5)', async () => {
    const calls = mockApi({
      ...BASE,
      'GET /api/projects/7': { status: 200, body: READY_PROJECT },
      'PUT /api/projects/7/script': { status: 200, body: { ...READY_PROJECT, updated_at: 'x' } },
    })
    renderAt('/videolar/7')
    const user = userEvent.setup()
    await user.click(await screen.findByRole('button', { name: 'Sahne 2 aşağı taşı' }))
    await user.click(screen.getByRole('button', { name: 'Sahne 1 sil' }))
    await user.click(screen.getByRole('button', { name: 'Sahne ekle' }))
    await user.type(screen.getByLabelText('Sahne 4: seslendirilecek cümle'), 'Yeni sahne')
    await user.click(screen.getByRole('button', { name: 'Metni kaydet' }))
    expect(screen.getByLabelText('Sahne 4: ekranda görünecek')).toHaveAccessibleDescription(
      /Ekranda görünecek şey 1–200/,
    )
    await user.type(screen.getByLabelText('Sahne 4: ekranda görünecek'), 'Fincan')
    await user.click(screen.getByRole('button', { name: 'Metni kaydet' }))
    expect(await screen.findByText('Video metni kaydedildi.')).toBeInTheDocument()
    expect(calls.find((c) => c.key === 'PUT /api/projects/7/script')?.body).toEqual({
      title: 'Filtre kahve rehberi',
      scenes: [
        { narration: 'Sahne 3 anlatımı', visual_description: 'Görsel 3' },
        { narration: 'Sahne 2 anlatımı', visual_description: 'Görsel 2' },
        { narration: 'Sahne 4 anlatımı', visual_description: 'Görsel 4' },
        { narration: 'Yeni sahne', visual_description: 'Fincan' },
      ],
    })
  })

  it('en az 3 sahnede silme, 8 sahnede ekleme kapalıdır; sahne sayısı hatası', async () => {
    mockApi({
      ...BASE,
      'GET /api/projects/7': {
        status: 200,
        body: { ...READY_PROJECT, scenes: READY_PROJECT.scenes.slice(0, 3) },
      },
      'PUT /api/projects/7/script': apiError(400, 'VALIDATION_ERROR', {
        scenes: 'VALIDATION_ERROR',
      }),
    })
    renderAt('/videolar/7')
    const user = userEvent.setup()
    expect(await screen.findByRole('button', { name: 'Sahne 1 sil' })).toBeDisabled()
    for (let i = 0; i < 5; i++) await user.click(screen.getByRole('button', { name: 'Sahne ekle' }))
    expect(screen.getByRole('button', { name: 'Sahne ekle' })).toBeDisabled()
    for (let i = 8; i > 3; i--)
      await user.click(screen.getByRole('button', { name: `Sahne ${i} sil` }))
    await user.click(screen.getByRole('button', { name: 'Metni kaydet' }))
    expect(await screen.findByText(/işaretli alanları düzelt/)).toBeInTheDocument()
  })

  it('düzenlemede yasaklı kelime anlatımın yanında işaretlenir (MT-04/4)', async () => {
    mockApi({
      ...BASE,
      'GET /api/projects/7': { status: 200, body: READY_PROJECT },
      'PUT /api/projects/7/script': apiError(400, 'BRAND_WORD_VIOLATION', {
        'scenes.2.narration': 'BRAND_WORD_VIOLATION',
      }),
    })
    renderAt('/videolar/7')
    const user = userEvent.setup()
    await user.type(
      await screen.findByLabelText('Sahne 2: seslendirilecek cümle'),
      ' en ucuz kahve',
    )
    await user.click(screen.getByRole('button', { name: 'Metni kaydet' }))
    expect(await screen.findByText('Markanda kullanılmayan kelime: “ucuz”')).toBeInTheDocument()
    expect(screen.getByLabelText('Sahne 2: seslendirilecek cümle')).toHaveAccessibleDescription(
      /Asla kullanılmasın/,
    )
  })

  it('D-004: aktif yayın varken kayıt reddinde önce yayını iptal etmesi söylenir (AC-05.4)', async () => {
    mockApi({
      ...BASE,
      'GET /api/projects/7': { status: 200, body: READY_PROJECT },
      'PUT /api/projects/7/script': apiError(409, 'PROJECT_HAS_ACTIVE_POSTS'),
    })
    renderAt('/videolar/7')
    const user = userEvent.setup()
    await user.click(await screen.findByRole('button', { name: 'Metni kaydet' }))
    const alert = await screen.findByRole('alert')
    expect(alert).toHaveTextContent(
      'Bu videonun zamanlanmış veya süren paylaşımları var; önce onları iptal et.',
    )
    expect(alert).toHaveTextContent('Düzenlemek için önce bu videonun paylaşımlarını iptal et')
    expect(within(alert).getByRole('link', { name: 'Paylaşımlar' })).toHaveAttribute(
      'href',
      '/paylasimlar',
    )
  })

  it('video hazır projede düzenleme uyarısı; render sırasında salt okunur', async () => {
    mockApi({
      ...BASE,
      'GET /api/projects/7': { status: 200, body: { ...READY_PROJECT, status: 'RENDERED' } },
      'GET /api/projects/8': {
        status: 200,
        body: { ...READY_PROJECT, id: 8, status: 'RENDERING' },
      },
    })
    renderAt('/videolar/7')
    expect(await screen.findByRole('note')).toHaveTextContent('mevcut video silinir')
    expect(screen.queryByRole('button', { name: 'Yapay zekâ yeniden yazsın' })).toBeNull()
    vi.unstubAllGlobals()
  })

  it('render sırasında senaryo salt okunurdur', async () => {
    mockApi({
      ...BASE,
      'GET /api/projects/8': {
        status: 200,
        body: { ...READY_PROJECT, id: 8, status: 'RENDERING' },
      },
    })
    renderAt('/videolar/8')
    expect(await screen.findByLabelText('Video başlığı')).toHaveAttribute('readonly')
    expect(screen.queryByRole('button', { name: 'Metni kaydet' })).toBeNull()
    expect(screen.getByTestId('status')).toHaveTextContent('Video hazırlanıyor')
  })

  it.each([
    [DRAFT_PROJECT, 'Video metni', 'Videonun metnini hazırla'],
    [READY_PROJECT, 'Videoyu oluştur', 'Metni oku, beğendiysen videoyu oluştur'],
    [{ ...READY_PROJECT, status: 'RENDERING' }, 'Videoyu oluştur', 'Video hazırlanıyor'],
    [{ ...READY_PROJECT, status: 'RENDER_FAILED' }, 'Videoyu oluştur', 'Video oluşturulamadı'],
    [{ ...READY_PROJECT, status: 'RENDERED' }, 'Paylaşım yazısı', 'Videon hazır!'],
    [
      {
        ...READY_PROJECT,
        status: 'RENDERED',
        target_platforms: ['TIKTOK'],
        captions: [{ platform: 'TIKTOK', text: 'Kış menüsü', hashtags: [] }],
      },
      'Paylaş',
      'Her şey hazır',
    ],
  ])(
    'adım göstergesi ve "şimdi ne yapmalısın?" duruma göre değişir (%#)',
    async (body, step, hint) => {
      mockApi({ ...BASE, 'GET /api/projects/7': { status: 200, body } })
      renderAt('/videolar/7')
      const region = await screen.findByRole('region', { name: 'Şimdi ne yapmalısın?' })
      expect(region).toHaveTextContent(hint)
      const current = within(screen.getByRole('list', { name: 'Adımlar' })).getByText(step)
      expect(current.closest('li')).toHaveAttribute('aria-current', 'step')
      expect(screen.getByText('Konu').closest('li')).toHaveClass('step-done')
    },
  )

  it('olmayan proje bulunamadı mesajı gösterir', async () => {
    mockApi({ ...BASE, 'GET /api/projects/99': apiError(404, 'NOT_FOUND') })
    renderAt('/videolar/99')
    expect(await screen.findByRole('alert')).toHaveTextContent('Aradığın kayıt bulunamadı')
  })
})
