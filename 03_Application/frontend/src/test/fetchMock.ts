import { vi } from 'vitest'

type Reply = { status: number; body?: unknown } | (() => { status: number; body?: unknown })

/** "METHOD /yol" → yanıt eşlemesiyle fetch taklidi; çağrılar `calls`'ta tutulur. */
export function mockApi(routes: Record<string, Reply>) {
  const calls: { key: string; body: unknown; auth: string | null }[] = []
  const fetchMock = vi.fn((url: string, init: RequestInit = {}) => {
    const key = `${init.method ?? 'GET'} ${url}`
    const headers = (init.headers ?? {}) as Record<string, string>
    calls.push({
      key,
      body: init.body ? JSON.parse(String(init.body)) : undefined,
      auth: headers.Authorization ?? null,
    })
    const route = routes[key]
    if (!route) return Promise.reject(new TypeError(`taklit yok: ${key}`))
    const reply = typeof route === 'function' ? route() : route
    const body = reply.body === undefined ? null : JSON.stringify(reply.body)
    return Promise.resolve(new Response(body, { status: reply.status }))
  })
  vi.stubGlobal('fetch', fetchMock)
  return calls
}

export function apiError(status: number, code: string, fields: Record<string, string> = {}) {
  return { status, body: { error: { code, message: 'sunucu metni', fields } } }
}

export const BUSINESS_USER = {
  id: 1,
  email: 'elif@kahveci.test',
  role: 'BUSINESS',
  plan: 'FREE',
  status: 'ACTIVE',
}
export const ADMIN_USER = { ...BUSINESS_USER, id: 9, email: 'admin@aivo.test', role: 'ADMIN' }

export const MODA_PROFILE = {
  business_name: 'Moda Kahve',
  sector: 'FOOD_BEVERAGE',
  audience: "Kadıköy'de yaşayan ve çalışan 20–40 yaş kahve severler",
  tone: 'FRIENDLY',
  cta: 'Siparişler için profildeki linke tıklayın',
  banned_words: ['ucuz'],
}
