import { keepPreviousData, useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { apiFetch } from './client'

export type NotificationType =
  | 'RENDER_SUCCEEDED'
  | 'RENDER_FAILED'
  | 'POST_PUBLISHED'
  | 'POST_FAILED'
  | 'POST_CANCELLED_BY_SYSTEM'
  | 'APPROVAL_REQUIRED'
  | 'POST_EXPIRED'
  | 'SERIES_RUN_SKIPPED'
  | 'SERIES_PAUSED_BY_SYSTEM'

export interface AppNotification {
  id: number
  type: NotificationType
  related_id: number
  related_kind: 'project' | 'post' | 'series'
  created_at: string
  read_at: string | null
}

export interface NotificationPage {
  items: AppNotification[]
  unread_count: number
  page: number
  page_size: number
  total: number
}

/** FR-13b'deki dokuz olay → kullanıcı metni. */
export const NOTIFICATION_LABELS: Record<NotificationType, string> = {
  RENDER_SUCCEEDED: 'Videonuz hazır.',
  RENDER_FAILED: 'Video üretilemedi.',
  POST_PUBLISHED: 'Videonuz yayınlandı.',
  POST_FAILED: 'Yayın başarısız oldu.',
  POST_CANCELLED_BY_SYSTEM: 'Yayın sistem tarafından iptal edildi.',
  APPROVAL_REQUIRED: 'Onayınızı bekleyen yeni bir seri videosu var.',
  POST_EXPIRED: 'Onay süresi doldu; video paylaşılmayacak.',
  SERIES_RUN_SKIPPED: 'Bir seri paylaşımı atlandı.',
  SERIES_PAUSED_BY_SYSTEM: 'Seri sistem tarafından duraklatıldı.',
}

/** İlgili kaydın sayfası (onay bekleyen video onay ekranına gider). */
export function notificationLink(n: AppNotification): string {
  if (n.related_kind === 'project') return `/videolar/${n.related_id}`
  if (n.related_kind === 'series') return `/otomatik-planlar/${n.related_id}`
  if (n.type === 'APPROVAL_REQUIRED') return `/paylasimlar/kontrol/${n.related_id}`
  return `/paylasimlar/${n.related_id}`
}

export const NOTIFICATIONS_KEY = ['notifications'] as const
/** Okunmamış sayısı ve liste bu aralıkla yenilenir (FR-13b: olaydan ≤ 1 dk). */
export const NOTIFICATION_POLL_MS = 30_000

export function useNotifications(page = 1) {
  return useQuery({
    queryKey: [...NOTIFICATIONS_KEY, page],
    queryFn: () =>
      apiFetch<NotificationPage>(
        page === 1 ? '/api/notifications' : `/api/notifications?page=${page}`,
      ),
    placeholderData: keepPreviousData,
    refetchInterval: NOTIFICATION_POLL_MS,
  })
}

/** FR-13c: okundu işaretle. */
export function useMarkRead() {
  const client = useQueryClient()
  return useMutation({
    mutationFn: (id: number) =>
      apiFetch<AppNotification>(`/api/notifications/${id}/read`, { method: 'POST' }),
    onSuccess: () => client.invalidateQueries({ queryKey: NOTIFICATIONS_KEY }),
  })
}
