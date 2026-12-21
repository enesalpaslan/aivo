import { render, screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { createMemoryRouter } from 'react-router'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { accountsQuery } from '../../api/admin'
import { setToken } from '../../api/client'
import App from '../../App'
import { routes } from '../../routes'
import { ADMIN_USER, apiError, mockApi } from '../../test/fetchMock'

function renderAdmin() {
  render(<App router={createMemoryRouter(routes, { initialEntries: ['/yonetim'] })} />)
}

const account = (id: number, extra: object = {}) => ({
  id,
  email: `isletme${id}@test.test`,
  role: 'BUSINESS',
  business_name: `İşletme ${id}`,
  plan: 'FREE',
  status: 'ACTIVE',
  quota_used: 3,
  quota_limit: 10,
  active_series: 1,
  ...extra,
})
const page = (items: unknown[], total = items.length) => ({
  status: 200,
  body: { items, page: 1, page_size: 20, total },
})
const ADMIN_ROW = account(9, {
  email: 'admin@aivo.test',
  role: 'ADMIN',
  business_name: null,
  quota_used: 0,
  active_series: 0,
})
const BASE = {
  'GET /api/auth/me': { status: 200, body: ADMIN_USER },
  'GET /api/test/clock': apiError(404, 'NOT_FOUND'),
}

beforeEach(() => {
  localStorage.clear()
  setToken('tok')
})
afterEach(() => {
  vi.unstubAllGlobals()
  vi.restoreAllMocks()
})

describe('accountsQuery', () => {
  it('filtre ve sayfa', () => {
    expect(accountsQuery('', 1)).toBe('/api/admin/users')
    expect(accountsQuery('SUSPENDED', 2)).toBe('/api/admin/users?status=SUSPENDED&page=2')
  })
})

describe('Yönetim — hesaplar (FR-14)', () => {
  it('tablo sütunları; kendi satırında askıya alma yok', async () => {
    mockApi({
      ...BASE,
      'GET /api/admin/users': page([
        account(1, { plan: 'PRO', quota_limit: 100, quota_used: 42 }),
        ADMIN_ROW,
      ]),
    })
    renderAdmin()
    const row = await screen.findByTestId('account-1')
    for (const text of ['isletme1@test.test', 'İşletme 1', 'Pro', 'Aktif', '42 / 100', '1']) {
      expect(within(row).getByText(text)).toBeTruthy()
    }
    expect(within(row).getByRole('button', { name: 'Ücretsiz pakete geçir' })).toBeTruthy()
    const own = screen.getByTestId('account-9')
    expect(within(own).getByText(/yönetici/)).toBeTruthy()
    expect(within(own).queryByRole('button')).toBeNull()
  })

  it('durum filtresi isteği', async () => {
    const calls = mockApi({
      ...BASE,
      'GET /api/admin/users': page([account(1)]),
      'GET /api/admin/users?status=SUSPENDED': page([account(2, { status: 'SUSPENDED' })]),
    })
    renderAdmin()
    await screen.findByTestId('account-1')
    await userEvent.selectOptions(screen.getByLabelText('Durum'), 'SUSPENDED')
    const row = await screen.findByTestId('account-2')
    expect(within(row).getByText('Askıda')).toBeTruthy()
    expect(within(row).getByRole('button', { name: 'Aktifleştir' })).toBeTruthy()
    expect(calls.some((c) => c.key === 'GET /api/admin/users?status=SUSPENDED')).toBe(true)
  })

  it('askıya alma onay penceresiyle; vazgeçilebilir; doğru gövde', async () => {
    const calls = mockApi({
      ...BASE,
      'GET /api/admin/users': page([account(1)]),
      'PATCH /api/admin/users/1': { status: 200, body: account(1, { status: 'SUSPENDED' }) },
    })
    renderAdmin()
    const row = await screen.findByTestId('account-1')
    await userEvent.click(within(row).getByRole('button', { name: 'Askıya al' }))
    let dialog = screen.getByRole('dialog')
    expect(within(dialog).getByText(/giriş yapamaz/)).toBeTruthy()
    await userEvent.click(within(dialog).getByRole('button', { name: 'Vazgeç' }))
    expect(calls.some((c) => c.key === 'PATCH /api/admin/users/1')).toBe(false)
    await userEvent.click(within(row).getByRole('button', { name: 'Askıya al' }))
    dialog = screen.getByRole('dialog')
    await userEvent.click(within(dialog).getByRole('button', { name: 'Askıya al' }))
    const patch = calls.find((c) => c.key === 'PATCH /api/admin/users/1')
    expect(patch?.body).toEqual({ status: 'SUSPENDED' })
  })

  it('plan değiştir; sunucu hatası Türkçe', async () => {
    const calls = mockApi({
      ...BASE,
      'GET /api/admin/users': page([account(1)]),
      'PATCH /api/admin/users/1': apiError(409, 'CANNOT_SUSPEND_SELF'),
    })
    renderAdmin()
    const row = await screen.findByTestId('account-1')
    await userEvent.click(within(row).getByRole('button', { name: "Pro'ya geçir" }))
    const dialog = screen.getByRole('dialog')
    expect(within(dialog).getByText(/ayda 100 video/)).toBeTruthy()
    await userEvent.click(within(dialog).getByRole('button', { name: 'Planı değiştir' }))
    expect(calls.find((c) => c.key === 'PATCH /api/admin/users/1')?.body).toEqual({ plan: 'PRO' })
    expect(await screen.findByText('Kendi hesabını askıya alamazsın.')).toBeTruthy()
  })

  it('düşürme ve aktifleştirme metinleri; boş liste; sayfalama', async () => {
    mockApi({
      ...BASE,
      'GET /api/admin/users': page(
        [account(1, { plan: 'PRO' }), account(2, { status: 'SUSPENDED' })],
        25,
      ),
      'GET /api/admin/users?page=2': page([], 25),
    })
    renderAdmin()
    const pro = await screen.findByTestId('account-1')
    await userEvent.click(within(pro).getByRole('button', { name: 'Ücretsiz pakete geçir' }))
    expect(
      within(screen.getByRole('dialog')).getByText(/çalışan tüm planları bekletilir/),
    ).toBeTruthy()
    await userEvent.click(
      within(screen.getByRole('dialog')).getByRole('button', { name: 'Vazgeç' }),
    )
    await userEvent.click(
      within(screen.getByTestId('account-2')).getByRole('button', { name: 'Aktifleştir' }),
    )
    expect(within(screen.getByRole('dialog')).getByText(/geri gelmez/)).toBeTruthy()
    await userEvent.click(
      within(screen.getByRole('dialog')).getByRole('button', { name: 'Vazgeç' }),
    )
    expect(screen.getByText('Sayfa 1 / 2')).toBeTruthy()
    await userEvent.click(screen.getByRole('button', { name: 'Sonraki' }))
    expect(await screen.findByText('Bu filtreyle hesap yok.')).toBeTruthy()
  })
})
