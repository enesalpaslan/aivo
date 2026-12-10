import { errorMessage } from '../lib/errorMessages'

const TOKEN_KEY = 'aivo.token'

export function getToken(): string | null {
  return localStorage.getItem(TOKEN_KEY)
}

export function setToken(token: string | null): void {
  if (token === null) localStorage.removeItem(TOKEN_KEY)
  else localStorage.setItem(TOKEN_KEY, token)
}

let onUnauthorized: (() => void) | null = null

/** Oturum düştüğünde (401 UNAUTHENTICATED) çağrılır; uygulama girişe yönlendirir. */
export function setUnauthorizedHandler(handler: (() => void) | null): void {
  onUnauthorized = handler
}

/** SRS 6.5 hata yanıtı; mesaj istemcinin Türkçe sözlüğünden gelir. */
export class ApiError extends Error {
  readonly status: number
  readonly code: string
  readonly fields: Record<string, string>

  constructor(status: number, code: string, fields: Record<string, string> = {}) {
    super(errorMessage(code))
    this.name = 'ApiError'
    this.status = status
    this.code = code
    this.fields = fields
  }

  /** Alanın yanında gösterilecek mesaj (alan hatası yoksa undefined). */
  fieldMessage(field: string): string | undefined {
    const code = this.fields[field]
    return code === undefined ? undefined : errorMessage(code)
  }
}

interface RequestOptions {
  method?: 'GET' | 'POST' | 'PUT' | 'PATCH' | 'DELETE'
  body?: unknown
}

async function toApiError(res: Response): Promise<ApiError> {
  try {
    const data = (await res.json()) as {
      error?: { code?: string; fields?: Record<string, string> }
    }
    if (data.error?.code) return new ApiError(res.status, data.error.code, data.error.fields ?? {})
  } catch {
    // JSON değil (ör. vekil sunucu hatası) → genel hata
  }
  return new ApiError(res.status, 'INTERNAL_ERROR')
}

async function send(path: string, options: RequestOptions, accept: string): Promise<Response> {
  const headers: Record<string, string> = { Accept: accept }
  const token = getToken()
  if (token) headers.Authorization = `Bearer ${token}`
  if (options.body !== undefined) headers['Content-Type'] = 'application/json'

  let res: Response
  try {
    res = await fetch(path, {
      method: options.method ?? 'GET',
      headers,
      body: options.body === undefined ? undefined : JSON.stringify(options.body),
    })
  } catch {
    throw new ApiError(0, 'NETWORK_ERROR')
  }

  if (!res.ok) {
    const err = await toApiError(res)
    if (err.code === 'UNAUTHENTICATED') {
      setToken(null)
      onUnauthorized?.()
    }
    throw err
  }
  return res
}

export async function apiFetch<T>(path: string, options: RequestOptions = {}): Promise<T> {
  const res = await send(path, options, 'application/json')
  if (res.status === 204) return undefined as T
  return (await res.json()) as T
}

/** Dosya indirme (ör. video): oturum başlığıyla alır, içeriği Blob olarak döner (K-32). */
export async function apiBlob(path: string): Promise<Blob> {
  const res = await send(path, {}, '*/*')
  return res.blob()
}
