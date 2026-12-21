import { render, screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { createMemoryRouter } from 'react-router'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { setToken } from '../../api/client'
import App from '../../App'
import { routes } from '../../routes'
import { apiError, BUSINESS_USER, MODA_PROFILE, mockApi } from '../../test/fetchMock'

function renderAt(path: string) {
  const router = createMemoryRouter(routes, { initialEntries: [path] })
  render(<App router={router} />)
  return router
}

const ME = { 'GET /api/auth/me': { status: 200, body: BUSINESS_USER } }

beforeEach(() => {
  localStorage.clear()
  setToken('tok')
})
afterEach(() => vi.unstubAllGlobals())

async function fillValid(user: ReturnType<typeof userEvent.setup>) {
  await user.type(await screen.findByLabelText('İşletme adı'), "Elif'in Kahvecisi")
  await user.selectOptions(screen.getByLabelText('Sektör'), 'Yiyecek-İçecek')
  await user.type(screen.getByLabelText('Hedef kitle'), 'Kadıköy’de 20–40 yaş kahve severler')
  await user.selectOptions(screen.getByLabelText('Ton'), 'Samimi')
  await user.type(
    screen.getByLabelText('Kapanış çağrısı (isteğe bağlı)'),
    'Siparişler için profildeki linke tıklayın',
  )
  await user.type(screen.getByLabelText('Yasaklı kelime ekle (isteğe bağlı)'), 'ucuz{Enter}')
}

describe('marka profili ekranı (FR-15a, BR-12)', () => {
  it('profili olmayan hesap rehberden profil ekranına gider (MT-03/1, FR-25b)', async () => {
    mockApi({
      ...ME,
      'GET /api/brand-profile': { status: 200, body: null },
      'GET /api/social-accounts': { status: 200, body: [] },
      'GET /api/projects': { status: 200, body: { items: [], page: 1, page_size: 20, total: 0 } },
      'GET /api/health': { status: 200, body: { status: 'ok' } },
    })
    const router = renderAt('/')
    await userEvent.setup().click(await screen.findByRole('link', { name: 'Markanı tanıt' }))
    expect(await screen.findByRole('heading', { name: 'Marka profili' })).toBeInTheDocument()
    expect(router.state.location.pathname).toBe('/markam')
    expect(screen.getByRole('note')).toHaveTextContent('işletmenizi tanıtın')
  })

  it('profili olan hesap panoda kalır', async () => {
    mockApi({
      ...ME,
      'GET /api/brand-profile': { status: 200, body: MODA_PROFILE },
      'GET /api/health': { status: 200, body: { status: 'ok' } },
    })
    renderAt('/')
    expect(await screen.findByRole('heading', { name: 'Merhaba, Moda Kahve' })).toBeInTheDocument()
  })

  it('kısa ad ve boş hedef kitle iki alanda hata verir, istek gitmez (MT-03/2)', async () => {
    const calls = mockApi({ ...ME, 'GET /api/brand-profile': { status: 200, body: null } })
    renderAt('/markam')
    const user = userEvent.setup()
    await user.type(await screen.findByLabelText('İşletme adı'), 'M')
    await user.click(screen.getByRole('button', { name: 'Kaydet' }))
    expect(screen.getByLabelText('İşletme adı')).toHaveAccessibleDescription(
      /İşletme adı 2–80 karakter olmalı/,
    )
    expect(screen.getByLabelText('Hedef kitle')).toHaveAccessibleDescription(
      /Hedef kitle 10–300 karakter olmalı/,
    )
    expect(screen.getByLabelText('Sektör')).toHaveAttribute('aria-invalid', 'true')
    expect(calls.filter((c) => c.key === 'PUT /api/brand-profile')).toHaveLength(0)
  })

  it('geçerli profil kaydedilir ve gönderilen veri doğrudur (MT-03/3)', async () => {
    const calls = mockApi({
      ...ME,
      'GET /api/brand-profile': { status: 200, body: null },
      'PUT /api/brand-profile': { status: 200, body: MODA_PROFILE },
    })
    renderAt('/markam')
    const user = userEvent.setup()
    await fillValid(user)
    await user.click(screen.getByRole('button', { name: 'Kaydet' }))
    expect(await screen.findByRole('status')).toHaveTextContent('Marka profili kaydedildi.')
    expect(calls.find((c) => c.key === 'PUT /api/brand-profile')?.body).toEqual({
      business_name: "Elif'in Kahvecisi",
      sector: 'FOOD_BEVERAGE',
      audience: 'Kadıköy’de 20–40 yaş kahve severler',
      tone: 'FRIENDLY',
      cta: 'Siparişler için profildeki linke tıklayın',
      banned_words: ['ucuz'],
    })
  })

  it('kayıtlı profil formda gösterilir (MT-03/4)', async () => {
    mockApi({ ...ME, 'GET /api/brand-profile': { status: 200, body: MODA_PROFILE } })
    renderAt('/markam')
    expect(await screen.findByLabelText('İşletme adı')).toHaveValue('Moda Kahve')
    expect(screen.getByLabelText('Sektör')).toHaveValue('FOOD_BEVERAGE')
    expect(screen.getByLabelText('Ton')).toHaveValue('FRIENDLY')
    expect(screen.getByLabelText('İşletme adı')).toHaveAccessibleDescription('10/80')
    const tags = screen.getByRole('list', { name: 'Yasaklı kelimeler' })
    expect(within(tags).getByText('ucuz')).toBeInTheDocument()
    expect(screen.queryByRole('note')).not.toBeInTheDocument()
  })

  it('boşluklu yasaklı kelime eklenmez ve hata verir (MT-03/5)', async () => {
    mockApi({ ...ME, 'GET /api/brand-profile': { status: 200, body: MODA_PROFILE } })
    renderAt('/markam')
    const user = userEvent.setup()
    const input = await screen.findByLabelText('Yasaklı kelime ekle (isteğe bağlı)')
    await user.type(input, 'çok ucuz')
    await user.click(screen.getByRole('button', { name: 'Ekle' }))
    expect(input).toHaveAccessibleDescription(/boşluk içeremez/)
    expect(
      within(screen.getByRole('list', { name: 'Yasaklı kelimeler' })).queryByText('çok ucuz'),
    ).toBeNull()
  })

  it('tek harfli kelime eklenmez; kelime kaldırılabilir', async () => {
    mockApi({ ...ME, 'GET /api/brand-profile': { status: 200, body: MODA_PROFILE } })
    renderAt('/markam')
    const user = userEvent.setup()
    const input = await screen.findByLabelText('Yasaklı kelime ekle (isteğe bağlı)')
    await user.type(input, 'u{Enter}')
    expect(input).toHaveAccessibleDescription(/2–30 karakter/)
    await user.click(screen.getByRole('button', { name: 'ucuz kelimesini kaldır' }))
    expect(screen.queryByRole('list', { name: 'Yasaklı kelimeler' })).not.toBeInTheDocument()
  })

  it('sunucu alan hatası alanın yanında gösterilir', async () => {
    mockApi({
      ...ME,
      'GET /api/brand-profile': { status: 200, body: MODA_PROFILE },
      'PUT /api/brand-profile': apiError(400, 'VALIDATION_ERROR', { audience: 'VALIDATION_ERROR' }),
    })
    renderAt('/markam')
    const user = userEvent.setup()
    await user.click(await screen.findByRole('button', { name: 'Kaydet' }))
    await waitFor(() =>
      expect(screen.getByLabelText('Hedef kitle')).toHaveAttribute('aria-invalid', 'true'),
    )
  })

  it('sunucu genel hatası uyarı kutusunda', async () => {
    mockApi({
      ...ME,
      'GET /api/brand-profile': { status: 200, body: MODA_PROFILE },
      'PUT /api/brand-profile': apiError(500, 'INTERNAL_ERROR'),
    })
    renderAt('/markam')
    await userEvent.setup().click(await screen.findByRole('button', { name: 'Kaydet' }))
    expect(await screen.findByRole('alert')).toBeInTheDocument()
  })
})
