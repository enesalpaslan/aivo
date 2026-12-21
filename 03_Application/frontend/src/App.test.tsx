import { act, render, screen, waitFor } from '@testing-library/react'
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
      'Ana sayfa',
      'Videolarım',
      'Paylaşımlar',
      'Otomatik planlar',
      'Bağlı hesaplar',
      'Markam',
    ]) {
      expect(nav).toHaveTextContent(item)
    }
    // Bildirimler menüde değil, üst çubukta zil simgesi (UI_GLOSSARY §4.1).
    expect(screen.getByRole('link', { name: 'Bildirimler' })).toHaveAttribute(
      'href',
      '/bildirimler',
    )
    // Sunucu çalışırken durum satırı gösterilmez (yalnızca sorun varsa uyarı).
    await screen.findByRole('heading', { name: 'Merhaba, Moda Kahve' })
    await waitFor(() => expect(fetch).toHaveBeenCalledWith('/api/health', expect.anything()))
    expect(screen.queryByTestId('api-status')).toBeNull()
  })

  it('sunucuya ulaşılamazsa durum metni bunu söyler', async () => {
    loggedIn(false)
    renderAt('/')
    expect(await screen.findByTestId('api-status')).toHaveTextContent(
      'Sunucuya ulaşılamıyor. İnternet bağlantını kontrol edip sayfayı yenile.',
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
    expect(screen.getByRole('heading', { name: 'Giriş yap', level: 1 })).toBeInTheDocument()
  })

  it('oturum düşünce (401) girişe yönlendirir', async () => {
    loggedIn(true)
    const router = renderAt('/')
    await screen.findByRole('heading', { name: 'Merhaba, Moda Kahve' })
    mockApi({ 'GET /api/korumali': apiError(401, 'UNAUTHENTICATED') })
    await act(async () => {
      await apiFetch('/api/korumali').catch(() => undefined)
    })
    expect(router.state.location.pathname).toBe('/giris')
  })
})

describe('yerleşim (T21.2)', () => {
  it('"Daha fazla" ikincil maddeleri açar/kapatır, sayfa değişince kapanır', async () => {
    loggedIn(true)
    const { default: userEvent } = await import('@testing-library/user-event')
    const user = userEvent.setup()
    renderAt('/')
    const nav = await screen.findByRole('navigation', { name: 'Ana menü' })
    const more = screen.getByRole('button', { name: 'Daha fazla' })
    expect(more).toHaveAttribute('aria-expanded', 'false')
    await user.click(more)
    expect(nav).toHaveClass('more-open')
    expect(screen.getByRole('button', { name: 'Kapat' })).toHaveAttribute('aria-expanded', 'true')
    await user.click(screen.getByRole('button', { name: 'Menüyü kapat' }))
    expect(nav).not.toHaveClass('more-open')
    await user.click(screen.getByRole('button', { name: 'Daha fazla' }))
    await user.click(screen.getByRole('link', { name: /Markam/ }))
    expect(await screen.findByRole('button', { name: 'Daha fazla' })).toHaveAttribute(
      'aria-expanded',
      'false',
    )
    expect(nav).not.toHaveClass('more-open')
  })

  it('çıkış düğmesi erişilebilir adla üst çubukta', async () => {
    loggedIn(true)
    renderAt('/')
    expect(await screen.findByRole('button', { name: 'Çıkış yap' })).toBeInTheDocument()
  })
})
