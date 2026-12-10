import { act, render, screen } from '@testing-library/react'
import { createMemoryRouter } from 'react-router'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { apiFetch } from './api/client'
import App from './App'
import { routes } from './routes'

function renderAt(path: string) {
  const router = createMemoryRouter(routes, { initialEntries: [path] })
  render(<App router={router} />)
  return router
}

function mockHealth(ok: boolean) {
  vi.stubGlobal(
    'fetch',
    vi
      .fn()
      .mockImplementation(() =>
        ok
          ? Promise.resolve(new Response(JSON.stringify({ status: 'ok' }), { status: 200 }))
          : Promise.reject(new TypeError('Failed to fetch')),
      ),
  )
}

afterEach(() => vi.unstubAllGlobals())

describe('uygulama iskeleti', () => {
  it('ana yerleşimde üst çubuk ve menü vardır', async () => {
    mockHealth(true)
    renderAt('/')
    expect(screen.getByRole('banner')).toHaveTextContent('AIVO')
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
    mockHealth(false)
    renderAt('/')
    expect(await screen.findByText('Sunucuya ulaşılamadı')).toHaveAttribute(
      'data-testid',
      'api-status',
    )
  })

  it('bilinmeyen adres için "Sayfa bulunamadı" gösterir', () => {
    mockHealth(true)
    renderAt('/olmayan-sayfa')
    expect(screen.getByRole('heading', { name: 'Sayfa bulunamadı' })).toBeInTheDocument()
  })

  it('giriş sayfası açılır', () => {
    mockHealth(true)
    renderAt('/giris')
    expect(screen.getByRole('heading', { name: 'Giriş' })).toBeInTheDocument()
  })

  it('oturum düşünce (401) girişe yönlendirir', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn().mockResolvedValue(
        new Response(
          JSON.stringify({ error: { code: 'UNAUTHENTICATED', message: '', fields: {} } }),
          {
            status: 401,
          },
        ),
      ),
    )
    const router = renderAt('/')
    await act(async () => {
      await apiFetch('/api/korumali').catch(() => undefined)
    })
    expect(router.state.location.pathname).toBe('/giris')
  })
})
