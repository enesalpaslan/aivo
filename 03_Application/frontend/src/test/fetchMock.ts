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

const SCENES = [1, 2, 3, 4].map((i) => ({
  position: i,
  narration: `Sahne ${i} anlatımı`,
  visual_description: `Görsel ${i}`,
}))

export const DRAFT_PROJECT = {
  id: 7,
  topic: 'Filtre kahve nasıl demlenir?',
  target_platforms: ['INSTAGRAM_REELS', 'TIKTOK'],
  language: 'TR',
  voice: 'TR_FEMALE',
  visual_style: 'MINIMAL',
  target_duration: 45,
  status: 'DRAFT',
  script_title: null as string | null,
  scenes: [] as typeof SCENES,
  captions: [] as { platform: string; text: string; hashtags: string[] }[],
  video_duration: null as number | null,
  render_error: null as string | null,
  created_at: '2026-12-11T07:00:00Z',
  updated_at: '2026-12-11T07:00:00Z',
}

export const READY_PROJECT = {
  ...DRAFT_PROJECT,
  status: 'SCRIPT_READY',
  script_title: 'Filtre kahve rehberi',
  scenes: SCENES,
  updated_at: '2026-12-11T07:05:00Z',
}

export const RENDERED_PROJECT = {
  ...READY_PROJECT,
  status: 'RENDERED',
  video_duration: 23.6,
  render_cost_usd: '0.64',
  updated_at: '2026-12-11T07:10:00Z',
}

export const quota = (used: number, limit = 10) => ({
  status: 200,
  body: { plan: 'FREE', used, limit, period_start: '2026-11-30T21:00:00Z' },
})
