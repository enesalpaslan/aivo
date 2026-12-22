import { render, screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { createMemoryRouter } from 'react-router'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { setToken } from '../../api/client'
import { browser } from '../../api/socialAccounts'
import App from '../../App'
import { routes } from '../../routes'
import { apiError, BUSINESS_USER, MODA_PROFILE, mockApi } from '../../test/fetchMock'

function renderAt(path: string) {
  const router = createMemoryRouter(routes, { initialEntries: [path] })
  render(<App router={router} />)
  return router
}

const IG = {
  id: 3,
  platform: 'INSTAGRAM_REELS',
  handle: '@modakahve',
  status: 'ACTIVE',
  token_expires_at: '2027-03-11T09:00:00Z',
  created_at: '2027-01-10T09:00:00Z',
}
const TT = { ...IG, id: 2, platform: 'TIKTOK', handle: '@eski', status: 'EXPIRED' }
const BASE = {
  'GET /api/auth/me': { status: 200, body: BUSINESS_USER },
  'GET /api/brand-profile': { status: 200, body: MODA_PROFILE },
}

beforeEach(() => {
  localStorage.clear()
  setToken('tok')
})
afterEach(() => {
  vi.unstubAllGlobals()
  vi.restoreAllMocks()
})

describe('sosyal hesaplar ekranı (FR-04, MT-07)', () => {
  it('bağlı hesapları durumuyla listeler; belirteç gösterilmez (AC-03.1)', async () => {
    mockApi({ ...BASE, 'GET /api/social-accounts': { status: 200, body: [IG, TT] } })
    renderAt('/hesaplar')
    const ig = await screen.findByTestId('account-3')
    expect(ig).toHaveTextContent('Instagram Reels')
    expect(ig).toHaveTextContent('@modakahve')
    expect(ig).toHaveTextContent('Bağlı')
    expect(ig).toHaveTextContent('11 Mart 2027 Perşembe, 12:00')
    expect(screen.getByTestId('account-2')).toHaveTextContent('Yeniden bağlanmalı')
    expect(document.body.textContent).not.toMatch(/sbx-tok|token/)
  })

  it('kendini yenileyen ve süresiz bağlantıda bitiş saati yerine bunu söyler', async () => {
    const yt = { ...IG, id: 4, platform: 'YOUTUBE_SHORTS', handle: '@kanal', auto_renews: true }
    const forever = { ...IG, id: 5, token_expires_at: '2036-12-20T09:00:00Z' }
    mockApi({ ...BASE, 'GET /api/social-accounts': { status: 200, body: [yt, forever] } })
    renderAt('/hesaplar')
    expect(await screen.findByTestId('account-4')).toHaveTextContent(
      'Bağlantı süresi dolmadan otomatik yenilenir.',
    )
    expect(screen.getByTestId('account-5')).toHaveTextContent('Bağlantının süresi dolmaz.')
    expect(document.body.textContent).not.toMatch(/2036/)
  })

  it('süresi dolan hesapta "Yeniden bağla" bağlamayı yeniden başlatır', async () => {
    const calls = mockApi({
      ...BASE,
      'GET /api/social-accounts': { status: 200, body: [IG, TT] },
      'POST /api/social-accounts/connect': {
        status: 200,
        body: { authorization_url: '/sosyal-hesaplar/geri-donus?code=c&state=s' },
      },
    })
    const go = vi.spyOn(browser, 'go').mockImplementation(() => undefined)
    renderAt('/hesaplar')
    const expired = await screen.findByTestId('account-2')
    expect(expired).toHaveTextContent('Bağlantının süresi doldu')
    expect(
      within(screen.getByTestId('account-3')).queryByRole('button', { name: 'Yeniden bağla' }),
    ).toBeNull()
    await userEvent.click(within(expired).getByRole('button', { name: 'Yeniden bağla' }))
    expect(calls.find((c) => c.key === 'POST /api/social-accounts/connect')?.body).toEqual({
      platform: 'TIKTOK',
    })
    expect(go).toHaveBeenCalled()
  })

  it('hesap yoksa boş durum gösterir', async () => {
    mockApi({ ...BASE, 'GET /api/social-accounts': { status: 200, body: [] } })
    renderAt('/hesaplar')
    expect(await screen.findByText(/Henüz bağlı hesabın yok/)).toBeInTheDocument()
  })

  it('"Bağla" bağlamayı başlatır ve izin sayfasına gider', async () => {
    const go = vi.spyOn(browser, 'go').mockImplementation(() => {})
    const url = '/api/sandbox/oauth/authorize?platform=TIKTOK&state=s&redirect_uri=%2Fx'
    const calls = mockApi({
      ...BASE,
      'GET /api/social-accounts': { status: 200, body: [] },
      'POST /api/social-accounts/connect': { status: 200, body: { authorization_url: url } },
    })
    renderAt('/hesaplar')
    const user = userEvent.setup()
    await user.click(await screen.findByRole('button', { name: 'TikTok hesabını bağla' }))
    await vi.waitFor(() => expect(go).toHaveBeenCalledWith(url))
    expect(calls.find((c) => c.key.startsWith('POST'))?.body).toEqual({ platform: 'TIKTOK' })
  })

  it('kaldırma uygulama içi onay ister; vazgeçince istek gitmez', async () => {
    const calls = mockApi({ ...BASE, 'GET /api/social-accounts': { status: 200, body: [IG] } })
    renderAt('/hesaplar')
    const user = userEvent.setup()
    await user.click(
      await screen.findByRole('button', { name: 'Instagram Reels @modakahve bağlantısını kaldır' }),
    )
    const dialog = screen.getByRole('dialog', { name: 'Hesap bağlantısı kaldırılsın mı?' })
    expect(dialog).toHaveTextContent('paylaşımlar iptal edilir')
    expect(dialog).toHaveTextContent('otomatik planlar bekletilir')
    await user.click(within(dialog).getByRole('button', { name: 'Vazgeç' }))
    expect(screen.queryByRole('dialog')).not.toBeInTheDocument()
    expect(calls.some((c) => c.key.startsWith('DELETE'))).toBe(false)
  })

  it('Escape onay penceresini kapatır', async () => {
    mockApi({ ...BASE, 'GET /api/social-accounts': { status: 200, body: [IG] } })
    renderAt('/hesaplar')
    const user = userEvent.setup()
    await user.click(await screen.findByRole('button', { name: /bağlantısını kaldır/ }))
    await user.keyboard('{Escape}')
    expect(screen.queryByRole('dialog')).not.toBeInTheDocument()
  })

  it('onaylanınca hesap listeden kalkar (AC-03.4)', async () => {
    const calls = mockApi({
      ...BASE,
      'GET /api/social-accounts': { status: 200, body: [IG, TT] },
      'DELETE /api/social-accounts/3': { status: 204 },
    })
    renderAt('/hesaplar')
    const user = userEvent.setup()
    await user.click(
      await screen.findByRole('button', { name: 'Instagram Reels @modakahve bağlantısını kaldır' }),
    )
    await user.click(screen.getByRole('button', { name: 'Bağlantıyı kaldır' }))
    expect(
      await screen.findByText('Hesap bağlantısı kaldırıldı: Instagram Reels @modakahve'),
    ).toBeInTheDocument()
    expect(screen.queryByTestId('account-3')).not.toBeInTheDocument()
    expect(screen.getByTestId('account-2')).toBeInTheDocument()
    expect(calls.filter((c) => c.key === 'DELETE /api/social-accounts/3')).toHaveLength(1)
  })

  it('kaldırma hatası pencerede gösterilir', async () => {
    mockApi({
      ...BASE,
      'GET /api/social-accounts': { status: 200, body: [IG] },
      'DELETE /api/social-accounts/3': apiError(404, 'NOT_FOUND'),
    })
    renderAt('/hesaplar')
    const user = userEvent.setup()
    await user.click(await screen.findByRole('button', { name: /bağlantısını kaldır/ }))
    await user.click(screen.getByRole('button', { name: 'Bağlantıyı kaldır' }))
    expect(await within(screen.getByRole('dialog')).findByRole('alert')).toBeInTheDocument()
  })
})

describe('platform geri dönüşü (UC-01)', () => {
  const CB = '/api/social-accounts/callback?code=sbx.kod&state=st'

  it('başarıda listeye döner ve bağlanan hesabı bildirir', async () => {
    const calls = mockApi({
      ...BASE,
      [`GET ${CB}`]: { status: 200, body: IG },
      'GET /api/social-accounts': { status: 200, body: [IG] },
    })
    const router = renderAt('/sosyal-hesaplar/geri-donus?code=sbx.kod&state=st')
    expect(await screen.findByText('Hesap bağlandı: @modakahve')).toBeInTheDocument()
    expect(router.state.location.pathname).toBe('/hesaplar')
    expect(calls.filter((c) => c.key === `GET ${CB}`)).toHaveLength(1)
    expect(calls.find((c) => c.key === `GET ${CB}`)?.auth).toBe('Bearer tok')
  })

  it('reddedilen izin: "Bağlantı iptal edildi", istek gitmez (E1)', async () => {
    const calls = mockApi(BASE)
    renderAt('/sosyal-hesaplar/geri-donus?error=access_denied&state=st')
    expect(await screen.findByText(/Bağlantı iptal edildi/)).toBeInTheDocument()
    expect(calls.some((c) => c.key.includes('callback'))).toBe(false)
    expect(screen.getByRole('link', { name: 'Bağlı hesaplara dön' })).toBeInTheDocument()
  })

  it.each([
    [
      'ACCOUNT_ALREADY_CONNECTED',
      409,
      'Bu platform hesabı zaten bir AIVO hesabına bağlı; aynı hesap iki kez bağlanamaz.',
    ],
    ['VALIDATION_ERROR', 400, 'Bağlantı doğrulanamadı'],
    ['INTERNAL_ERROR', 500, 'Platforma şu an ulaşılamıyor'],
  ])('%s hatası anlaşılır mesajla gösterilir', async (code, status, text) => {
    mockApi({ ...BASE, [`GET ${CB}`]: apiError(status, code) })
    renderAt('/sosyal-hesaplar/geri-donus?code=sbx.kod&state=st')
    expect(await screen.findByRole('alert')).toHaveTextContent(text)
  })

  it('ağ hatası da platforma ulaşılamıyor sayılır', async () => {
    mockApi(BASE) // callback taklidi yok → fetch reddedilir (NETWORK_ERROR)
    renderAt('/sosyal-hesaplar/geri-donus?code=sbx.kod&state=st')
    expect(await screen.findByRole('alert')).toHaveTextContent('Platforma şu an ulaşılamıyor')
  })
})

describe('gerçek platform bağlantısı (T23.6, FR-22, K-107)', () => {
  const info = (mode: string, platforms: string[]) => ({
    status: 200,
    body: { mode, version: '2.0.0', platforms },
  })

  it('yalnızca ayarlanmış platformlar bağlanabilir; deneme notu yok', async () => {
    mockApi({
      ...BASE,
      'GET /api/system/info': info('GERCEK', ['YOUTUBE_SHORTS']),
      'GET /api/social-accounts': { status: 200, body: [] },
    })
    renderAt('/hesaplar')
    expect(await screen.findByRole('button', { name: 'YouTube hesabını bağla' })).toBeVisible()
    expect(screen.queryByRole('button', { name: 'TikTok hesabını bağla' })).toBeNull()
    expect(document.body.textContent).not.toMatch(/deneme hesabıyla/)
    // Sayfa açıklaması yalnızca bağlanabilen platformları anar (T25.2 öz denetim)
    expect(screen.getByText('Videolarını paylaşacağın hesaplar: YouTube Shorts.')).toBeVisible()
    expect(document.body.textContent).not.toMatch(/TikTok/)
  })

  it('hiç platform ayarlanmamışsa ne yapılacağını söyler', async () => {
    mockApi({
      ...BASE,
      'GET /api/system/info': info('GERCEK', []),
      'GET /api/social-accounts': { status: 200, body: [] },
    })
    renderAt('/hesaplar')
    expect(await screen.findByText(/henüz bağlanabilecek platform yok/i)).toBeVisible()
    expect(screen.queryByRole('button', { name: /hesabını bağla/ })).toBeNull()
  })

  it('deneme modunda deneme notu görünür', async () => {
    mockApi({
      ...BASE,
      'GET /api/system/info': info('DENEME', ['YOUTUBE_SHORTS', 'TIKTOK', 'INSTAGRAM_REELS']),
      'GET /api/social-accounts': { status: 200, body: [] },
    })
    renderAt('/hesaplar')
    expect(await screen.findByText(/deneme hesabıyla/)).toBeVisible()
  })

  it('platformdan dönüşte bağlandı mesajı', async () => {
    mockApi({ ...BASE, 'GET /api/social-accounts': { status: 200, body: [IG] } })
    renderAt('/hesaplar?baglandi=INSTAGRAM_REELS')
    expect(await screen.findByText('Instagram Reels hesabın bağlandı.')).toHaveAttribute(
      'role',
      'status',
    )
  })

  it.each([
    ['ACCESS_DENIED', 'izin verilmediği için hesap bağlanmadı'],
    ['VALIDATION_ERROR', 'bağlamayı baştan başlat'],
    ['INTERNAL_ERROR', 'Platforma şu an ulaşılamıyor'],
    ['ACCOUNT_ALREADY_CONNECTED', 'aynı hesap iki kez bağlanamaz'],
  ])('platformdan hata dönüşü %s anlaşılır mesaj verir', async (code, text) => {
    mockApi({ ...BASE, 'GET /api/social-accounts': { status: 200, body: [] } })
    renderAt(`/hesaplar?hata=${code}`)
    expect(await screen.findByRole('alert')).toHaveTextContent(text)
  })

  it('görünürlük kısıtı hesapta gösterilir (FR-22e)', async () => {
    const limited = { ...TT, status: 'ACTIVE', visibility_limit: 'SELF_ONLY' }
    mockApi({ ...BASE, 'GET /api/social-accounts': { status: 200, body: [limited] } })
    renderAt('/hesaplar')
    expect(await screen.findByTestId('account-2')).toHaveTextContent('Yalnızca gizli paylaşabilir')
  })
})
