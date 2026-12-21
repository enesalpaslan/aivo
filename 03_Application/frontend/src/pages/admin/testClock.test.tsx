import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { createMemoryRouter } from 'react-router'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { setToken } from '../../api/client'
import App from '../../App'
import { routes } from '../../routes'
import { ADMIN_USER, apiError, mockApi } from '../../test/fetchMock'

function renderAdmin() {
  render(<App router={createMemoryRouter(routes, { initialEntries: ['/yonetim'] })} />)
}
const ME = {
  'GET /api/auth/me': { status: 200, body: ADMIN_USER },
  'GET /api/admin/users': { status: 200, body: { items: [], page: 1, page_size: 20, total: 0 } },
}

beforeEach(() => {
  localStorage.clear()
  setToken('tok')
})
afterEach(() => {
  vi.unstubAllGlobals()
  vi.restoreAllMocks()
})

describe('test modu saati (C-07b)', () => {
  it('test modu kapalıysa (404) kutu görünmez', async () => {
    mockApi({ ...ME, 'GET /api/test/clock': apiError(404, 'NOT_FOUND') })
    renderAdmin()
    expect(await screen.findByRole('heading', { name: 'Yönetim' })).toBeInTheDocument()
    await new Promise((r) => setTimeout(r, 20))
    expect(screen.queryByRole('region', { name: 'Test modu saati' })).not.toBeInTheDocument()
    expect(screen.queryByRole('alert')).not.toBeInTheDocument()
  })

  it('açıksa saati İstanbul saatiyle gösterir; hızlı düğme ve dakika ile ileri alır', async () => {
    let now = '2027-01-10T09:00:00Z'
    const calls = mockApi({
      ...ME,
      'GET /api/test/clock': () => ({ status: 200, body: { now } }),
      'POST /api/test/clock/advance': () => {
        now = '2027-01-10T09:15:00Z'
        return { status: 200, body: { now } }
      },
    })
    renderAdmin()
    expect(await screen.findByTestId('test-clock')).toHaveTextContent('10 Ocak 2027 Pazar, 12:00')
    await userEvent.click(screen.getByRole('button', { name: '+15 dk' }))
    expect(await screen.findByText('10 Ocak 2027 Pazar, 12:15')).toBeInTheDocument()
    const input = screen.getByLabelText('Dakika')
    await userEvent.clear(input)
    await userEvent.type(input, '90')
    await userEvent.click(screen.getByRole('button', { name: 'Saati ileri al' }))
    await vi.waitFor(() =>
      expect(
        calls.filter((c) => c.key === 'POST /api/test/clock/advance').map((c) => c.body),
      ).toEqual([{ minutes: 15 }, { minutes: 90 }]),
    )
  })

  it('geçersiz dakika gönderilmez', async () => {
    const calls = mockApi({
      ...ME,
      'GET /api/test/clock': { status: 200, body: { now: '2027-01-10T09:00:00Z' } },
    })
    renderAdmin()
    const input = await screen.findByLabelText('Dakika')
    await userEvent.clear(input)
    await userEvent.type(input, '0')
    await userEvent.click(screen.getByRole('button', { name: 'Saati ileri al' }))
    expect(screen.getByText(/1 ile 86400 dakika/)).toBeInTheDocument()
    expect(calls.some((c) => c.key === 'POST /api/test/clock/advance')).toBe(false)
  })
})
