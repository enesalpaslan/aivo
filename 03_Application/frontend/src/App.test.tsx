import { render, screen } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'

import App from './App'

describe('Ana sayfa — sunucu durumu', () => {
  afterEach(() => {
    vi.unstubAllGlobals()
  })

  it('sağlık kontrolü başarılıysa "Sunucu çalışıyor" gösterir', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn().mockResolvedValue(new Response(JSON.stringify({ status: 'ok' }), { status: 200 })),
    )

    render(<App />)

    expect(await screen.findByText('Sunucu çalışıyor')).toBeInTheDocument()
  })

  it('sunucuya ulaşılamazsa hata mesajı gösterir', async () => {
    vi.stubGlobal('fetch', vi.fn().mockRejectedValue(new TypeError('Failed to fetch')))

    render(<App />)

    expect(await screen.findByText('Sunucuya ulaşılamadı')).toBeInTheDocument()
  })
})
