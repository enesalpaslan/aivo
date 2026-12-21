import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { render, screen } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { mockApi } from '../test/fetchMock'
import { DemoModeBanner } from './DemoModeBanner'

function renderBanner() {
  const client = new QueryClient({ defaultOptions: { queries: { retry: false } } })
  return render(
    <QueryClientProvider client={client}>
      <DemoModeBanner />
      <p>sayfa</p>
    </QueryClientProvider>,
  )
}

afterEach(() => vi.unstubAllGlobals())

describe('deneme modu şeridi (FR-25a)', () => {
  it('DENEME modunda gösterilir', async () => {
    mockApi({
      'GET /api/system/info': { status: 200, body: { mode: 'DENEME', version: '2.0.0' } },
    })
    renderBanner()
    expect(await screen.findByRole('note', { name: 'Deneme modu' })).toHaveTextContent(
      'gerçek hesaplarda paylaşılmaz',
    )
  })

  it('GERÇEK modda gösterilmez', async () => {
    const calls = mockApi({
      'GET /api/system/info': { status: 200, body: { mode: 'GERCEK', version: '2.0.0' } },
    })
    renderBanner()
    await vi.waitFor(() => expect(calls).toHaveLength(1))
    await screen.findByText('sayfa')
    expect(screen.queryByRole('note')).toBeNull()
  })

  it('bilgi alınamazsa sessizce gizlenir', async () => {
    const calls = mockApi({})
    renderBanner()
    await vi.waitFor(() => expect(calls).toHaveLength(1))
    expect(screen.queryByRole('note')).toBeNull()
    expect(screen.queryByRole('alert')).toBeNull()
  })
})
