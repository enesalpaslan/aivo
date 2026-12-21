import { keepPreviousData, useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { apiFetch } from './client'
import { PROJECTS_KEY, type Platform } from './projects'

export type PostStatus =
  | 'PENDING_APPROVAL'
  | 'SCHEDULED'
  | 'RETRY_WAIT'
  | 'PUBLISHING'
  | 'PUBLISHED'
  | 'FAILED'
  | 'CANCELLED'
  | 'REJECTED'
  | 'EXPIRED'

/** SRS Şekil 3 durumları; arayüz etiketleri. */
export const POST_STATUS_LABELS: Record<PostStatus, string> = {
  PENDING_APPROVAL: 'Kontrolünü bekliyor',
  SCHEDULED: 'Zamanlandı',
  RETRY_WAIT: 'Tekrar denenecek',
  PUBLISHING: 'Paylaşılıyor',
  PUBLISHED: 'Paylaşıldı',
  FAILED: 'Paylaşılamadı',
  CANCELLED: 'İptal edildi',
  REJECTED: 'Paylaşılmadı',
  EXPIRED: 'Kontrol süresi geçti',
}

export interface Post {
  id: number
  project_id: number
  social_account_id: number | null
  platform: Platform
  account_handle: string
  scheduled_at: string
  caption_text: string
  status: PostStatus
  attempt_count: number
  next_attempt_at: string | null
  platform_post_id: string | null
  platform_url: string | null
  created_at: string
  /** FR-19: yalnızca PENDING_APPROVAL'da; kalan süre sunucu saatiyle hesaplanır. */
  approval_deadline?: string | null
  approval_seconds_left?: number | null
}

export type AttemptResult = 'SUCCEEDED' | 'TRANSIENT_ERROR' | 'PERMANENT_ERROR'

export interface PublishAttempt {
  attempt_no: number
  started_at: string
  result: AttemptResult | null
  error_code: string | null
}

export interface PostDetail extends Post {
  attempts: PublishAttempt[]
}

export const ATTEMPT_RESULT_LABELS: Record<AttemptResult, string> = {
  SUCCEEDED: 'Başarılı',
  TRANSIENT_ERROR: 'Geçici hata',
  PERMANENT_ERROR: 'Kalıcı hata',
}

/** Deneme hata kodları (K-43) → kullanıcı metni; bilinmeyen kod olduğu gibi gösterilir. */
export const ATTEMPT_ERROR_LABELS: Record<string, string> = {
  PLATFORM_5XX: 'Platform sunucu hatası (5xx)',
  PLATFORM_429: 'Çok fazla istek (429)',
  PLATFORM_TIMEOUT: 'Zaman aşımı (60 sn içinde yanıt yok)',
  PLATFORM_4XX: 'Platform isteği reddetti (4xx)',
  ACCOUNT_NOT_AVAILABLE: 'Sosyal hesap kullanılamıyor',
  VIDEO_MISSING: 'Video dosyası bulunamadı',
  INTERRUPTED: 'Uygulama yeniden başlatıldığı için yarıda kaldı',
}

export interface PostPage {
  items: Post[]
  page: number
  page_size: number
  total: number
}

export interface PostFilters {
  status?: PostStatus | ''
  platform?: Platform | ''
  scheduled_from?: string
  scheduled_to?: string
  page?: number
}

export interface NewPost {
  project_id: number
  social_account_id: number
  scheduled_at: string // UTC ISO, tam dakika
  caption: { text: string; hashtags: string[] }
}

export const POSTS_KEY = ['posts'] as const

export function postsQuery(filters: PostFilters): string {
  const params = new URLSearchParams()
  for (const [key, value] of Object.entries(filters)) {
    if (value !== undefined && value !== '' && !(key === 'page' && value === 1)) {
      params.set(key, String(value))
    }
  }
  const query = params.toString()
  return query ? `/api/posts?${query}` : '/api/posts'
}

/** FR-13a: filtreli yayın listesi, planlanan zamana göre en yeniden eskiye (K-40). */
export function usePosts(filters: PostFilters) {
  return useQuery({
    queryKey: [...POSTS_KEY, 'list', filters],
    queryFn: () => apiFetch<PostPage>(postsQuery(filters)),
    placeholderData: keepPreviousData,
  })
}

/** FR-12b: yayın ayrıntısı ve deneme geçmişi. Süren yayında birkaç saniyede bir yenilenir. */
export function usePost(id: number) {
  return useQuery({
    queryKey: [...POSTS_KEY, 'detail', id],
    queryFn: () => apiFetch<PostDetail>(`/api/posts/${id}`),
    refetchInterval: (query) => {
      const status = query.state.data?.status ?? ''
      if (status === 'PENDING_APPROVAL') return APPROVAL_POLL_MS
      return ['PUBLISHING', 'RETRY_WAIT', 'SCHEDULED'].includes(status) ? POST_POLL_MS : false
    },
  })
}

export const POST_POLL_MS = 5000

function useInvalidatePosts() {
  const client = useQueryClient()
  return () => {
    void client.invalidateQueries({ queryKey: POSTS_KEY })
    // FR-07d: aktif yayın değişince proje düzenlenebilirliği de değişir.
    void client.invalidateQueries({ queryKey: PROJECTS_KEY })
  }
}

/** FR-10: yayın planla (SRS 5.3 karar tablosu sunucuda). */
export function useSchedulePost() {
  const invalidate = useInvalidatePosts()
  return useMutation({
    mutationFn: (body: NewPost) => apiFetch<Post>('/api/posts', { method: 'POST', body }),
    onSuccess: invalidate,
  })
}

/** FR-11: yeni zamana taşı. */
export function useReschedulePost() {
  const invalidate = useInvalidatePosts()
  return useMutation({
    mutationFn: ({ id, scheduled_at }: { id: number; scheduled_at: string }) =>
      apiFetch<Post>(`/api/posts/${id}`, { method: 'PATCH', body: { scheduled_at } }),
    onSuccess: invalidate,
  })
}

/** FR-11: iptal (BR-08). */
export function useCancelPost() {
  const invalidate = useInvalidatePosts()
  return useMutation({
    mutationFn: (id: number) => apiFetch<Post>(`/api/posts/${id}/cancel`, { method: 'POST' }),
    onSuccess: invalidate,
  })
}

/** Onay bekleyenlerde kalan süre her 30 sn'de bir sunucudan yenilenir. */
export const APPROVAL_POLL_MS = 30_000

/** FR-19: onay bekleyen yayınlar (en fazla 20; seri başına haftada ≤ 7 üretilir). */
export function usePendingApprovals() {
  return useQuery({
    queryKey: [...POSTS_KEY, 'list', { status: 'PENDING_APPROVAL' }],
    queryFn: () => apiFetch<PostPage>(postsQuery({ status: 'PENDING_APPROVAL' })),
    refetchInterval: APPROVAL_POLL_MS,
  })
}

/** FR-19: onayla (→ SCHEDULED) veya reddet (→ REJECTED); BR-17 süresi sunucuda. */
export function useDecidePost() {
  const invalidate = useInvalidatePosts()
  return useMutation({
    mutationFn: ({ id, decision }: { id: number; decision: 'approve' | 'reject' }) =>
      apiFetch<Post>(`/api/posts/${id}/${decision}`, { method: 'POST' }),
    onSuccess: invalidate,
  })
}

/** "2 sa 15 dk" / "45 dk" / "1 dk'dan az". */
export function remainingLabel(seconds: number): string {
  if (seconds <= 0) return 'Süre doldu'
  const minutes = Math.floor(seconds / 60)
  if (minutes === 0) return "1 dk'dan az"
  const days = Math.floor(minutes / 1440)
  const hours = Math.floor((minutes % 1440) / 60)
  const rest = minutes % 60
  return [days && `${days} gün`, hours && `${hours} sa`, rest && `${rest} dk`]
    .filter(Boolean)
    .join(' ')
}
