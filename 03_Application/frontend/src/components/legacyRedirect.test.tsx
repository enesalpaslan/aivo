import { render, screen } from '@testing-library/react'
import { createMemoryRouter } from 'react-router'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { setToken } from '../api/client'
import App from '../App'
import { routes } from '../routes'
import { BUSINESS_USER, MODA_PROFILE, mockApi } from '../test/fetchMock'

afterEach(() => vi.unstubAllGlobals())

function renderAt(path: string) {
  setToken('tok')
  mockApi({
    'GET /api/auth/me': { status: 200, body: BUSINESS_USER },
    'GET /api/brand-profile': { status: 200, body: MODA_PROFILE },
  })
  const router = createMemoryRouter(routes, { initialEntries: [path] })
  render(<App router={router} />)
  return router
}

describe('v1 adresleri v2 adreslerine yönlenir (K-87)', () => {
  it.each([
    ['/projeler', '/videolar'],
    ['/projeler/yeni', '/videolar/yeni'],
    ['/projeler/42', '/videolar/42'],
    ['/yayinlar/7', '/paylasimlar/7'],
    ['/onay-bekleyenler', '/paylasimlar/kontrol'],
    ['/onay-bekleyenler/9', '/paylasimlar/kontrol/9'],
    ['/seriler/3/duzenle', '/otomatik-planlar/3/duzenle'],
    ['/sosyal-hesaplar', '/hesaplar'],
    ['/marka-profili', '/markam'],
  ])('%s → %s', async (from, to) => {
    const router = renderAt(from)
    await vi.waitFor(() => expect(router.state.location.pathname).toBe(to))
  })

  it('sorgu dizesi korunur', async () => {
    const router = renderAt('/yayinlar?durum=FAILED')
    await vi.waitFor(() => expect(router.state.location.pathname).toBe('/paylasimlar'))
    expect(router.state.location.search).toBe('?durum=FAILED')
  })

  it('OAuth dönüş adresi yönlenmez, kendi sayfasını açar', async () => {
    const router = renderAt('/sosyal-hesaplar/geri-donus?error=access_denied&state=st')
    await screen.findByRole('heading')
    expect(router.state.location.pathname).toBe('/sosyal-hesaplar/geri-donus')
  })
})
