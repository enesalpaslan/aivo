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
  | 'ACCOUNT_RECONNECT_REQUIRED'
  | 'TREND_COMPLETED'
  | 'TREND_FAILED'

export interface AppNotification {
  id: number
  type: NotificationType
  related_id: number
  related_kind: 'project' | 'post' | 'series' | 'account' | 'trend'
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

/** FR-13b'deki dokuz olay + FR-22(b) yeniden bağlama + FR-23(g) trend → kullanıcı metni. */
export const NOTIFICATION_LABELS: Record<NotificationType, string> = {
  RENDER_SUCCEEDED: 'Videon hazır; izleyip paylaşabilirsin.',
  RENDER_FAILED: 'Video oluşturulamadı; tekrar deneyebilirsin.',
  POST_PUBLISHED: 'Videon paylaşıldı.',
  POST_FAILED: 'Bir paylaşım yapılamadı.',
  POST_CANCELLED_BY_SYSTEM: 'Bir paylaşım otomatik olarak iptal edildi.',
  APPROVAL_REQUIRED: 'Otomatik planın yeni bir video hazırladı; paylaşılmadan önce kontrol et.',
  POST_EXPIRED: 'Kontrol süresi geçti; video paylaşılmadı.',
  SERIES_RUN_SKIPPED: 'Otomatik planın bir videoyu hazırlayamadı.',
  SERIES_PAUSED_BY_SYSTEM: 'Otomatik planın durdu; nedenini görmek için aç.',
  ACCOUNT_RECONNECT_REQUIRED: 'Bir hesabının bağlantısı koptu; paylaşım için yeniden bağla.',
  TREND_COMPLETED: 'Trend taraman bitti; yeni video fikirlerin hazır.',
  TREND_FAILED: 'Trend taraması tamamlanamadı; nedenini görmek için aç.',
}

/** Bildirim türü → renk tonu ve simge. */
export const NOTIFICATION_TONE: Record<NotificationType, 'success' | 'danger' | 'warning'> = {
  RENDER_SUCCEEDED: 'success',
  RENDER_FAILED: 'danger',
  POST_PUBLISHED: 'success',
  POST_FAILED: 'danger',
  POST_CANCELLED_BY_SYSTEM: 'warning',
  APPROVAL_REQUIRED: 'warning',
  POST_EXPIRED: 'warning',
  SERIES_RUN_SKIPPED: 'warning',
  SERIES_PAUSED_BY_SYSTEM: 'warning',
  ACCOUNT_RECONNECT_REQUIRED: 'warning',
  TREND_COMPLETED: 'success',
  TREND_FAILED: 'danger',
}

/** İlgili kaydın sayfası (onay bekleyen video onay ekranına gider). */
export function notificationLink(n: AppNotification): string {
  if (n.related_kind === 'project') return `/videolar/${n.related_id}`
  if (n.related_kind === 'account') return '/hesaplar'
  if (n.related_kind === 'trend') return `/fikirler?rapor=${n.related_id}`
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
