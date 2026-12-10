import { act, render, screen } from '@testing-library/react'
import { createMemoryRouter } from 'react-router'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { apiFetch, setToken } from './api/client'
import App from './App'
import { routes } from './routes'
import { apiError, BUSINESS_USER, MODA_PROFILE, mockApi } from './test/fetchMock'

function renderAt(path: string) {
  const router = createMemoryRouter(routes, { initialEntries: [path] })
  render(<App router={router} />)
  return router
}

/** Giriş yapmış BUSINESS kullanıcı; sağlık kontrolü başarılı veya ağ hatası. */
function loggedIn(healthOk: boolean) {
  setToken('tok')
  mockApi({
    'GET /api/auth/me': { status: 200, body: BUSINESS_USER },
    'GET /api/brand-profile': { status: 200, body: MODA_PROFILE },
    ...(healthOk ? { 'GET /api/health': { status: 200, body: { status: 'ok' } } } : {}),
  })
}

beforeEach(() => localStorage.clear())
afterEach(() => vi.unstubAllGlobals())

describe('uygulama iskeleti', () => {
  it('ana yerleşimde üst çubuk ve menü vardır', async () => {
    loggedIn(true)
    renderAt('/')
    expect(await screen.findByRole('banner')).toHaveTextContent('AIVO')
    const nav = screen.getByRole('navigation', { name: 'Ana menü' })
    for (const item of [
      'Pano',
      'Projeler',
      'Seriler',
      'Onay bekleyenler',
      'Sosyal hesaplar',
      'Bildirimler',
      'Marka profili',
    ]) {
      expect(nav).toHaveTextContent(item)
    }
    expect(await screen.findByText('Sunucu çalışıyor')).toHaveAttribute('data-testid', 'api-status')
  })

  it('sunucuya ulaşılamazsa durum metni bunu söyler', async () => {
    loggedIn(false)
    renderAt('/')
    expect(await screen.findByText('Sunucuya ulaşılamadı')).toHaveAttribute(
      'data-testid',
      'api-status',
    )
  })

  it('bilinmeyen adres için "Sayfa bulunamadı" gösterir', async () => {
    loggedIn(true)
    renderAt('/olmayan-sayfa')
    expect(await screen.findByRole('heading', { name: 'Sayfa bulunamadı' })).toBeInTheDocument()
  })

  it('giriş sayfası açılır', () => {
    mockApi({})
    renderAt('/giris')
    expect(screen.getByRole('heading', { name: 'Giriş' })).toBeInTheDocument()
  })

  it('oturum düşünce (401) girişe yönlendirir', async () => {
    loggedIn(true)
    const router = renderAt('/')
    await screen.findByRole('heading', { name: 'Pano' })
    mockApi({ 'GET /api/korumali': apiError(401, 'UNAUTHENTICATED') })
    await act(async () => {
      await apiFetch('/api/korumali').catch(() => undefined)
    })
    expect(router.state.location.pathname).toBe('/giris')
  })
})
