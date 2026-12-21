import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { createMemoryRouter } from 'react-router'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { getToken, setToken } from '../api/client'
import App from '../App'
import { routes } from '../routes'
import { ADMIN_USER, apiError, BUSINESS_USER, MODA_PROFILE, mockApi } from '../test/fetchMock'

function renderAt(path: string) {
  const router = createMemoryRouter(routes, { initialEntries: [path] })
  render(<App router={router} />)
  return router
}

const HEALTH = {
  'GET /api/health': { status: 200, body: { status: 'ok' } },
  'GET /api/brand-profile': { status: 200, body: MODA_PROFILE },
}
const login = (user: object) => ({
  'POST /api/auth/login': { status: 200, body: { token: 'tok-1', expires_at: 'x', user } },
})

beforeEach(() => localStorage.clear())
afterEach(() => vi.unstubAllGlobals())

describe('korumalı rotalar (FR-03)', () => {
  it('giriş yapmamış kullanıcı panodan girişe yönlenir', async () => {
    mockApi(HEALTH)
    const router = renderAt('/')
    expect(await screen.findByRole('heading', { name: 'Giriş yap', level: 1 })).toBeInTheDocument()
    expect(router.state.location.pathname).toBe('/giris')
  })

  it('ADMIN içerik sayfasını açarsa yönetime yönlenir, içerik menüsü görünmez', async () => {
    setToken('tok')
    mockApi({ ...HEALTH, 'GET /api/auth/me': { status: 200, body: ADMIN_USER } })
    const router = renderAt('/videolar')
    expect(await screen.findByRole('heading', { name: 'Yönetim' })).toBeInTheDocument()
    expect(router.state.location.pathname).toBe('/yonetim')
    expect(screen.queryByRole('link', { name: 'Projeler' })).not.toBeInTheDocument()
  })

  it('BUSINESS yönetim sayfasını açarsa panoya yönlenir', async () => {
    setToken('tok')
    mockApi({ ...HEALTH, 'GET /api/auth/me': { status: 200, body: BUSINESS_USER } })
    const router = renderAt('/yonetim')
    await waitFor(() => expect(router.state.location.pathname).toBe('/'))
  })

  it('süresi dolmuş belirteç (401) girişe döndürür ve belirteci siler', async () => {
    setToken('eski')
    mockApi({ ...HEALTH, 'GET /api/auth/me': apiError(401, 'UNAUTHENTICATED') })
    const router = renderAt('/')
    await waitFor(() => expect(router.state.location.pathname).toBe('/giris'))
    expect(getToken()).toBeNull()
  })

  it('askıdaki hesabın belirteci hata mesajı gösterir ve silinir', async () => {
    setToken('tok')
    mockApi({ 'GET /api/auth/me': apiError(403, 'ACCOUNT_SUSPENDED') })
    renderAt('/')
    expect(await screen.findByRole('alert')).toHaveTextContent(
      'Hesabın askıya alındı; ayrıntı için destek ekibiyle iletişime geç.',
    )
    expect(getToken()).toBeNull()
  })

  it('giriş yapmış kullanıcı giriş sayfasını açarsa kendi ana sayfasına gider', async () => {
    setToken('tok')
    mockApi({ ...HEALTH, 'GET /api/auth/me': { status: 200, body: BUSINESS_USER } })
    const router = renderAt('/giris')
    await waitFor(() => expect(router.state.location.pathname).toBe('/'))
  })
})

describe('giriş (FR-02, BR-10)', () => {
  async function submit(email: string, password: string) {
    const user = userEvent.setup()
    await user.type(await screen.findByLabelText('E-posta'), email)
    await user.type(screen.getByLabelText('Parola'), password)
    await user.click(screen.getByRole('button', { name: 'Giriş yap' }))
  }

  it('BUSINESS girişte panoya, belirteç saklanır', async () => {
    const calls = mockApi({ ...HEALTH, ...login(BUSINESS_USER) })
    const router = renderAt('/giris')
    await submit('elif@kahveci.test', 'GucluParola1')
    await waitFor(() => expect(router.state.location.pathname).toBe('/'))
    expect(getToken()).toBe('tok-1')
    expect(calls.find((c) => c.key === 'POST /api/auth/login')?.body).toEqual({
      email: 'elif@kahveci.test',
      password: 'GucluParola1',
    })
    expect(await screen.findByTestId('current-user')).toHaveTextContent('elif@kahveci.test')
  })

  it('ADMIN girişte yönetime gider', async () => {
    mockApi(login(ADMIN_USER))
    const router = renderAt('/giris')
    await submit('admin@aivo.test', 'GucluParola1')
    await waitFor(() => expect(router.state.location.pathname).toBe('/yonetim'))
  })

  it('hatalı bilgide genel hata mesajı', async () => {
    mockApi({ 'POST /api/auth/login': apiError(401, 'INVALID_CREDENTIALS') })
    renderAt('/giris')
    await submit('elif@kahveci.test', 'Yanlis1parola')
    expect(await screen.findByRole('alert')).toHaveTextContent('E-posta veya parola hatalı.')
    expect(getToken()).toBeNull()
  })

  it('kilitte 15 dakika bilgisi verilir', async () => {
    mockApi({ 'POST /api/auth/login': apiError(423, 'ACCOUNT_LOCKED') })
    renderAt('/giris')
    await submit('elif@kahveci.test', 'Yanlis1parola')
    expect(await screen.findByRole('alert')).toHaveTextContent('hesap 15 dakika kilitlendi')
  })

  it('eksik alan sunucu hatası alanın yanında gösterilir', async () => {
    mockApi({
      'POST /api/auth/login': apiError(400, 'VALIDATION_ERROR', { password: 'VALIDATION_ERROR' }),
    })
    renderAt('/giris')
    const user = userEvent.setup()
    await user.type(await screen.findByLabelText('E-posta'), 'elif@kahveci.test')
    await user.click(screen.getByRole('button', { name: 'Giriş yap' }))
    expect(await screen.findByLabelText('Parola')).toHaveAttribute('aria-invalid', 'true')
    expect(screen.queryByRole('alert')).not.toBeInTheDocument()
  })
})

describe('kayıt (FR-01, BR-11)', () => {
  async function fill(email: string, password: string) {
    const user = userEvent.setup()
    await user.type(await screen.findByLabelText('E-posta'), email)
    await user.type(screen.getByLabelText('Parola'), password)
    await user.click(screen.getByRole('button', { name: 'Ücretsiz hesap oluştur' }))
  }

  it('zayıf parola sunucuya gitmeden alanın yanında hata verir', async () => {
    const calls = mockApi({})
    renderAt('/kayit')
    await fill('elif@kahveci.test', 'abc')
    const field = screen.getByLabelText('Parola')
    expect(field).toHaveAttribute('aria-invalid', 'true')
    expect(field).toHaveAccessibleDescription(/Parola kurala uymuyor/)
    expect(calls.filter((c) => c.key !== 'GET /api/system/info')).toHaveLength(0)
  })

  it('geçersiz e-posta alanın yanında hata verir', async () => {
    mockApi({})
    renderAt('/kayit')
    await fill('elifkahveci', 'GucluParola1')
    expect(screen.getByLabelText('E-posta')).toHaveAccessibleDescription(
      /Geçerli bir e-posta adresi girin/,
    )
  })

  it('başarılı kayıttan sonra giriş yapılır ve panoya gidilir', async () => {
    const calls = mockApi({
      ...HEALTH,
      'POST /api/auth/register': { status: 201, body: BUSINESS_USER },
      ...login(BUSINESS_USER),
    })
    const router = renderAt('/kayit')
    await fill('elif@kahveci.test', 'Kahve2026')
    await waitFor(() => expect(router.state.location.pathname).toBe('/'))
    expect(
      calls
        .map((c) => c.key)
        .filter((k) => k !== 'GET /api/system/info')
        .slice(0, 2),
    ).toEqual(['POST /api/auth/register', 'POST /api/auth/login'])
    expect(getToken()).toBe('tok-1')
  })

  it('kayıtlı e-posta sunucu hatası e-posta alanının yanında', async () => {
    mockApi({
      'POST /api/auth/register': apiError(409, 'EMAIL_ALREADY_EXISTS', {
        email: 'EMAIL_ALREADY_EXISTS',
      }),
    })
    renderAt('/kayit')
    await fill('ELIF@KAHVECI.TEST', 'Kahve2026')
    expect(await screen.findByLabelText('E-posta')).toHaveAccessibleDescription(
      'Bu e-postayla zaten bir hesap var; giriş yapmayı dene.',
    )
  })

  it('sunucuya ulaşılamazsa genel hata', async () => {
    mockApi({})
    renderAt('/kayit')
    await fill('elif@kahveci.test', 'Kahve2026')
    expect(await screen.findByRole('alert')).toHaveTextContent(/Sunucuya ulaşılamıyor|ulaşıla/)
  })
})

describe('çıkış (FR-02e)', () => {
  it('çıkış sunucuya bildirilir, belirteç silinir ve girişe dönülür', async () => {
    setToken('tok')
    const calls = mockApi({
      ...HEALTH,
      'GET /api/auth/me': { status: 200, body: BUSINESS_USER },
      'POST /api/auth/logout': { status: 204 },
    })
    const router = renderAt('/')
    await userEvent.setup().click(await screen.findByRole('button', { name: 'Çıkış yap' }))
    await waitFor(() => expect(router.state.location.pathname).toBe('/giris'))
    expect(getToken()).toBeNull()
    expect(calls.find((c) => c.key === 'POST /api/auth/logout')?.auth).toBe('Bearer tok')
  })
})

describe('D-001: geçersiz belirteç herkese açık sayfadan atmaz', () => {
  it.each(['/kayit', '/giris'])('%s açık kalır ve eski belirteç silinir', async (path) => {
    setToken('eski')
    mockApi({ 'GET /api/auth/me': apiError(401, 'UNAUTHENTICATED') })
    const router = renderAt(path)
    await waitFor(() => expect(getToken()).toBeNull())
    expect(router.state.location.pathname).toBe(path)
    expect(
      screen.getByRole('heading', { name: path === '/kayit' ? 'Hesabını oluştur' : 'Giriş yap' }),
    ).toBeInTheDocument()
  })
})
