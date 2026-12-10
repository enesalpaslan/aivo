import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { ERROR_MESSAGES } from '../lib/errorMessages'
import { ApiError, apiFetch, getToken, setToken, setUnauthorizedHandler } from './client'

function respond(status: number, body?: unknown) {
  return vi.fn().mockResolvedValue(
    new Response(body === undefined ? null : JSON.stringify(body), {
      status,
      headers: { 'Content-Type': 'application/json' },
    }),
  )
}

beforeEach(() => localStorage.clear())
afterEach(() => {
  vi.unstubAllGlobals()
  setUnauthorizedHandler(null)
})

describe('API istemcisi', () => {
  it('belirteç varsa Bearer başlığı ve JSON gövde gönderir', async () => {
    const fetchMock = respond(200, { ok: true })
    vi.stubGlobal('fetch', fetchMock)
    setToken('abc123')
    await expect(apiFetch('/api/x', { method: 'POST', body: { a: 1 } })).resolves.toEqual({
      ok: true,
    })
    const [url, init] = fetchMock.mock.calls[0]
    expect(url).toBe('/api/x')
    expect(init.method).toBe('POST')
    expect(init.headers.Authorization).toBe('Bearer abc123')
    expect(init.headers['Content-Type']).toBe('application/json')
    expect(init.body).toBe('{"a":1}')
  })

  it('belirteç yoksa Authorization başlığı eklenmez', async () => {
    const fetchMock = respond(200, {})
    vi.stubGlobal('fetch', fetchMock)
    await apiFetch('/api/x')
    expect(fetchMock.mock.calls[0][1].headers.Authorization).toBeUndefined()
  })

  it('SRS 6.5 hata gövdesini Türkçe mesaj ve alanlarla ApiError yapar', async () => {
    vi.stubGlobal(
      'fetch',
      respond(409, {
        error: {
          code: 'SCHEDULE_CONFLICT',
          message: 'x',
          fields: { scheduled_at: 'SCHEDULE_CONFLICT' },
        },
      }),
    )
    const err = await apiFetch('/api/x').catch((e: unknown) => e)
    expect(err).toBeInstanceOf(ApiError)
    const apiErr = err as ApiError
    expect(apiErr.status).toBe(409)
    expect(apiErr.code).toBe('SCHEDULE_CONFLICT')
    expect(apiErr.message).toBe(ERROR_MESSAGES.SCHEDULE_CONFLICT)
    expect(apiErr.fieldMessage('scheduled_at')).toBe(ERROR_MESSAGES.SCHEDULE_CONFLICT)
    expect(apiErr.fieldMessage('baska_alan')).toBeUndefined()
  })

  it('401 belirteci siler ve giriş yönlendirmesini çağırır', async () => {
    vi.stubGlobal(
      'fetch',
      respond(401, { error: { code: 'UNAUTHENTICATED', message: '', fields: {} } }),
    )
    const onUnauthorized = vi.fn()
    setUnauthorizedHandler(onUnauthorized)
    setToken('eski')
    await expect(apiFetch('/api/x')).rejects.toMatchObject({ code: 'UNAUTHENTICATED' })
    expect(getToken()).toBeNull()
    expect(onUnauthorized).toHaveBeenCalledOnce()
  })

  it('yanlış giriş (INVALID_CREDENTIALS) yönlendirme yapmaz', async () => {
    vi.stubGlobal(
      'fetch',
      respond(401, { error: { code: 'INVALID_CREDENTIALS', message: '', fields: {} } }),
    )
    const onUnauthorized = vi.fn()
    setUnauthorizedHandler(onUnauthorized)
    await expect(apiFetch('/api/x')).rejects.toMatchObject({ code: 'INVALID_CREDENTIALS' })
    expect(onUnauthorized).not.toHaveBeenCalled()
  })

  it('ağ hatası NETWORK_ERROR olur', async () => {
    vi.stubGlobal('fetch', vi.fn().mockRejectedValue(new TypeError('Failed to fetch')))
    await expect(apiFetch('/api/x')).rejects.toMatchObject({ code: 'NETWORK_ERROR', status: 0 })
  })

  it('beklenmeyen gövdeli hata INTERNAL_ERROR olur', async () => {
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue(new Response('<html>', { status: 502 })))
    await expect(apiFetch('/api/x')).rejects.toMatchObject({ code: 'INTERNAL_ERROR', status: 502 })
  })

  it('204 yanıtında undefined döner', async () => {
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue(new Response(null, { status: 204 })))
    await expect(apiFetch('/api/x', { method: 'DELETE' })).resolves.toBeUndefined()
  })
})
