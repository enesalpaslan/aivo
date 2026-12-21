import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { render, screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { createMemoryRouter } from 'react-router'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { setToken } from '../../api/client'
import type { Project } from '../../api/projects'
import App from '../../App'
import { routes } from '../../routes'
import { captionErrors, parseHashtags, publishLength } from '../../lib/validation'
import {
  apiError,
  BUSINESS_USER,
  DRAFT_PROJECT,
  MODA_PROFILE,
  mockApi,
  quota,
  READY_PROJECT,
} from '../../test/fetchMock'
import { CaptionEditor } from './CaptionEditor'

function renderAt(path: string) {
  const router = createMemoryRouter(routes, { initialEntries: [path] })
  render(<App router={router} />)
  return router
}

// YouTube (100) + TikTok hedefli, senaryosu hazır proje
const PROJECT = { ...READY_PROJECT, target_platforms: ['YOUTUBE_SHORTS', 'TIKTOK'] }
const WITH_CAPTIONS = {
  ...PROJECT,
  captions: [
    { platform: 'TIKTOK', text: 'TikTok metni', hashtags: ['#ModaKahve', '#tiktok'] },
    {
      platform: 'YOUTUBE_SHORTS',
      text: 'Filtre kahve rehberi',
      hashtags: ['#ModaKahve', '#shorts'],
    },
  ],
}
const BASE = {
  'GET /api/auth/me': { status: 200, body: BUSINESS_USER },
  'GET /api/brand-profile': { status: 200, body: MODA_PROFILE },
  'GET /api/me/quota': quota(0),
}
const YT = { captionMax: 100, maxHashtags: 30 }

beforeEach(() => {
  localStorage.clear()
  setToken('tok')
})
afterEach(() => vi.unstubAllGlobals())

describe('yayın metni ön doğrulaması (BR-07, K-33)', () => {
  it('yayın metni uzunluğu açıklama + boşluk + hashtag', () => {
    expect(publishLength(' abc ', ['#a', '#b'])).toBe(9)
    expect(publishLength('ç', [])).toBe(1)
    expect(parseHashtags('  #a   #b\n#c ')).toEqual(['#a', '#b', '#c'])
  })

  it.each([
    [99, true],
    [100, true],
    [101, false],
  ])('YouTube sınırı %i karakter', (n, ok) => {
    expect('text' in captionErrors('a'.repeat(n), [], YT)).toBe(!ok)
  })

  it('hashtag deseni, sayı ve tekrar (Türkçe büyük/küçük harf)', () => {
    expect(captionErrors('a', ['#İstanbul', '#istanbul'], YT)).toHaveProperty('hashtags.1')
    expect(captionErrors('a', ['#kıyı', '#kiyi'], YT)).toEqual({})
    expect(captionErrors('a', ['#' + 'a'.repeat(49)], { ...YT, captionMax: 2200 })).toEqual({})
    expect(captionErrors('a', ['#' + 'a'.repeat(50)], { ...YT, captionMax: 2200 })).toHaveProperty(
      'hashtags.0',
    )
    expect(captionErrors('a', ['kahve', '#', '#a-b'], YT)).toEqual({
      'hashtags.0': expect.any(String),
      'hashtags.1': expect.any(String),
      'hashtags.2': expect.any(String),
    })
    const tags = Array.from({ length: 31 }, (_, i) => `#t${i}`)
    expect(captionErrors('a', tags.slice(0, 30), { ...YT, captionMax: 2200 })).toEqual({})
    expect(captionErrors('a', tags, { ...YT, captionMax: 2200 })).toHaveProperty('hashtags')
    expect(captionErrors('  ', [], YT)).toHaveProperty('text')
  })
})

describe('açıklama düzenleyici (FR-09, MT-06)', () => {
  it('taslak projede gösterilmez', async () => {
    mockApi({ ...BASE, 'GET /api/projects/7': { status: 200, body: DRAFT_PROJECT } })
    renderAt('/videolar/7')
    await screen.findByText('Videonun metnini hazırla')
    expect(screen.queryByRole('button', { name: 'Yapay zekâ önersin' })).not.toBeInTheDocument()
  })

  it('"Öneri üret" her platform sekmesini doldurur (MT-06/1)', async () => {
    mockApi({
      ...BASE,
      'GET /api/projects/7': { status: 200, body: PROJECT },
      'POST /api/projects/7/captions/generate': { status: 200, body: WITH_CAPTIONS },
    })
    renderAt('/videolar/7')
    const user = userEvent.setup()
    await user.click(await screen.findByRole('button', { name: 'Yapay zekâ önersin' }))
    expect(await screen.findByLabelText('Paylaşım yazısı')).toHaveValue('Filtre kahve rehberi')
    expect(screen.getByLabelText('Etiketler')).toHaveValue('#ModaKahve #shorts')
    expect(screen.getByTestId('caption-length')).toHaveTextContent('Uzunluk: 39/100 karakter')
    expect(screen.getByTestId('hashtag-count')).toHaveTextContent('2/30 etiket')
    await user.click(screen.getByRole('tab', { name: 'TikTok' }))
    expect(screen.getByLabelText('Paylaşım yazısı')).toHaveValue('TikTok metni')
    expect(screen.getByTestId('caption-length')).toHaveTextContent('/2200')
  })

  it('AI hatası gösterilir', async () => {
    mockApi({
      ...BASE,
      'GET /api/projects/7': { status: 200, body: WITH_CAPTIONS },
      'POST /api/projects/7/captions/generate': apiError(503, 'AI_SERVICE_UNAVAILABLE'),
    })
    renderAt('/videolar/7')
    const user = userEvent.setup()
    await user.click(await screen.findByRole('button', { name: 'Yapay zekâ önersin' }))
    expect(await screen.findByRole('alert')).toHaveTextContent('Yapay zekâ servisine şu an')
    expect(screen.getByLabelText('Paylaşım yazısı')).toHaveValue('Filtre kahve rehberi')
  })

  it('YouTube sınırı aşılınca sayaç kırmızı, kayıt gitmez (MT-06/2)', async () => {
    const calls = mockApi({ ...BASE, 'GET /api/projects/7': { status: 200, body: PROJECT } })
    renderAt('/videolar/7')
    const user = userEvent.setup()
    const text = await screen.findByLabelText('Paylaşım yazısı')
    await user.click(text)
    await user.paste('a'.repeat(101))
    expect(screen.getByTestId('caption-length')).toHaveClass('over')
    await user.click(screen.getByRole('button', { name: 'Yazıyı kaydet' }))
    expect(screen.getByText(/en fazla 100 karakter/)).toBeInTheDocument()
    expect(calls.some((c) => c.key.startsWith('PUT'))).toBe(false)
  })

  it('tekrarlanan hashtag hata verir (MT-06/3)', async () => {
    mockApi({ ...BASE, 'GET /api/projects/7': { status: 200, body: PROJECT } })
    renderAt('/videolar/7')
    const user = userEvent.setup()
    await user.type(await screen.findByLabelText('Paylaşım yazısı'), 'Kahve')
    await user.type(screen.getByLabelText('Etiketler'), '#Kahve #kahve')
    await user.click(screen.getByRole('button', { name: 'Yazıyı kaydet' }))
    expect(screen.getByText(/“#kahve” birden fazla kez yazılmış/)).toBeInTheDocument()
  })

  it('yasaklı kelime sunucudan döner ve işaretlenir (MT-06/4)', async () => {
    mockApi({
      ...BASE,
      'GET /api/projects/7': { status: 200, body: PROJECT },
      'PUT /api/projects/7/captions/YOUTUBE_SHORTS': apiError(400, 'BRAND_WORD_VIOLATION', {
        text: 'BRAND_WORD_VIOLATION',
      }),
    })
    renderAt('/videolar/7')
    const user = userEvent.setup()
    await user.type(await screen.findByLabelText('Paylaşım yazısı'), 'En ucuz kahve')
    await user.click(screen.getByRole('button', { name: 'Yazıyı kaydet' }))
    expect(await screen.findByText('Markanda kullanılmayan kelime: “ucuz”')).toBeInTheDocument()
    expect(
      screen.getByText('Metinde Markam’da “Asla kullanılmasın” dediğin bir kelime var.'),
    ).toBeInTheDocument()
  })

  it('sunucu hashtag hatası ilgili etiketle gösterilir', async () => {
    mockApi({
      ...BASE,
      'GET /api/projects/7': { status: 200, body: PROJECT },
      'PUT /api/projects/7/captions/YOUTUBE_SHORTS': apiError(400, 'BRAND_WORD_VIOLATION', {
        'hashtags.1': 'BRAND_WORD_VIOLATION',
      }),
    })
    renderAt('/videolar/7')
    const user = userEvent.setup()
    await user.type(await screen.findByLabelText('Paylaşım yazısı'), 'Kahve')
    await user.type(screen.getByLabelText('Etiketler'), '#kahve #ucuzluk')
    await user.click(screen.getByRole('button', { name: 'Yazıyı kaydet' }))
    expect(await screen.findByText(/“#ucuzluk”: Metinde Markam’da/)).toBeInTheDocument()
  })

  it('geçerli metin kaydedilir; istek kırpılmış metin ve hashtag listesi gönderir (MT-06/5)', async () => {
    const saved = {
      ...PROJECT,
      captions: [{ platform: 'YOUTUBE_SHORTS', text: 'Kış menümüz', hashtags: ['#kahve', '#çay'] }],
    }
    const calls = mockApi({
      ...BASE,
      'GET /api/projects/7': { status: 200, body: PROJECT },
      'PUT /api/projects/7/captions/YOUTUBE_SHORTS': { status: 200, body: saved },
    })
    renderAt('/videolar/7')
    const user = userEvent.setup()
    await user.type(await screen.findByLabelText('Paylaşım yazısı'), '  Kış menümüz ')
    await user.type(screen.getByLabelText('Etiketler'), ' #kahve   #çay ')
    await user.click(screen.getByRole('button', { name: 'Yazıyı kaydet' }))
    const put = calls.find((c) => c.key.startsWith('PUT'))
    expect(put?.body).toEqual({ text: 'Kış menümüz', hashtags: ['#kahve', '#çay'] })
    expect(await screen.findByLabelText('Paylaşım yazısı')).toHaveValue('Kış menümüz')
    // D-002: form yeni içerikle yeniden kurulsa da onay mesajı görünür
    expect(await screen.findByText('Paylaşım yazısı kaydedildi.')).toBeInTheDocument()
    const panel = screen.getByRole('tabpanel')
    expect(within(panel).getByLabelText('Etiketler')).toHaveValue('#kahve #çay')
  })

  it.each(['RENDERING', 'RENDER_FAILED'])(
    'düzenlenemediği durumda (%s) gösterilmez',
    async (status) => {
      mockApi({
        ...BASE,
        'GET /api/projects/7': { status: 200, body: { ...WITH_CAPTIONS, status } },
      })
      renderAt('/videolar/7')
      await screen.findByTestId('status')
      expect(screen.queryByLabelText('Paylaşım yazısı')).not.toBeInTheDocument()
      expect(screen.queryByRole('button', { name: 'Yapay zekâ önersin' })).not.toBeInTheDocument()
    },
  )

  it('salt okunur modda kayıt düğmeleri yoktur', async () => {
    mockApi(BASE)
    render(
      <QueryClientProvider client={new QueryClient()}>
        <CaptionEditor project={{ ...WITH_CAPTIONS, status: 'RENDERING' } as Project} />
      </QueryClientProvider>,
    )
    expect(screen.getByLabelText('Paylaşım yazısı')).toHaveAttribute('readonly')
    expect(screen.queryByRole('button', { name: 'Yazıyı kaydet' })).not.toBeInTheDocument()
    expect(screen.queryByRole('button', { name: 'Yapay zekâ önersin' })).not.toBeInTheDocument()
  })

  it('D-002: onay mesajı düzenlemeye başlayınca ve sekme değişince kalkar', async () => {
    const saved = {
      ...PROJECT,
      captions: [{ platform: 'YOUTUBE_SHORTS', text: 'Kış menümüz', hashtags: [] }],
    }
    mockApi({
      ...BASE,
      'GET /api/projects/7': { status: 200, body: PROJECT },
      'PUT /api/projects/7/captions/YOUTUBE_SHORTS': { status: 200, body: saved },
    })
    renderAt('/videolar/7')
    const user = userEvent.setup()
    await user.type(await screen.findByLabelText('Paylaşım yazısı'), 'Kış menümüz')
    await user.click(screen.getByRole('button', { name: 'Yazıyı kaydet' }))
    expect(await screen.findByText('Paylaşım yazısı kaydedildi.')).toBeInTheDocument()
    await user.type(screen.getByLabelText('Paylaşım yazısı'), '!')
    expect(screen.queryByText('Paylaşım yazısı kaydedildi.')).not.toBeInTheDocument()
    await user.click(screen.getByRole('button', { name: 'Yazıyı kaydet' }))
    expect(await screen.findByText('Paylaşım yazısı kaydedildi.')).toBeInTheDocument()
    await user.click(screen.getByRole('tab', { name: 'TikTok' }))
    expect(screen.queryByText('Paylaşım yazısı kaydedildi.')).not.toBeInTheDocument()
  })
})
