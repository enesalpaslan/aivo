import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { apiFetch } from './client'
import type { PostStatus } from './posts'
import {
  RENDER_POLL_MS,
  type Language,
  type Platform,
  type VisualStyle,
  type Voice,
} from './projects'

export type Weekday = 'MON' | 'TUE' | 'WED' | 'THU' | 'FRI' | 'SAT' | 'SUN'
export type ApprovalMode = 'MANUAL_APPROVAL' | 'AUTO_PUBLISH'
export type SeriesStatus = 'ACTIVE' | 'PAUSED' | 'STOPPED'
export type PauseReason =
  | 'QUEUE_EMPTY'
  | 'QUOTA_EXCEEDED'
  | 'ACCOUNT_NOT_AVAILABLE'
  | 'PLAN_DOWNGRADE'
  | 'ACCOUNT_SUSPENDED'
export type TopicStatus = 'QUEUED' | 'IN_PROGRESS' | 'PUBLISHED' | 'REMOVED'

export const WEEKDAYS: { value: Weekday; label: string; short: string }[] = [
  { value: 'MON', label: 'Pazartesi', short: 'Pzt' },
  { value: 'TUE', label: 'Salı', short: 'Sal' },
  { value: 'WED', label: 'Çarşamba', short: 'Çar' },
  { value: 'THU', label: 'Perşembe', short: 'Per' },
  { value: 'FRI', label: 'Cuma', short: 'Cum' },
  { value: 'SAT', label: 'Cumartesi', short: 'Cmt' },
  { value: 'SUN', label: 'Pazar', short: 'Paz' },
]

export const APPROVAL_MODES: { value: ApprovalMode; label: string; hint: string }[] = [
  {
    value: 'MANUAL_APPROVAL',
    label: 'Bana göster, ben onaylayayım',
    hint: 'Her video Kontrol bekleyenler’e düşer; paylaşımdan en geç 60 dakika önce onaylamazsan paylaşılmaz.',
  },
  {
    value: 'AUTO_PUBLISH',
    label: 'Kontrol etmeden paylaş',
    hint: 'Video hazır olunca zamanı gelince kendiliğinden paylaşılır.',
  },
]

export const SERIES_STATUS_LABELS: Record<SeriesStatus, string> = {
  ACTIVE: 'Çalışıyor',
  PAUSED: 'Beklemede',
  STOPPED: 'Sonlandırıldı',
}

/** Sistem duraklatma nedenleri (FR-16b, Şekil 4). */
export const PAUSE_REASON_LABELS: Record<PauseReason, string> = {
  QUEUE_EMPTY: 'Sıradaki konular bitti',
  QUOTA_EXCEEDED: 'Bu ayki video hakkın doldu',
  ACCOUNT_NOT_AVAILABLE: 'Paylaşım yapılacak hesaba ulaşılamıyor',
  PLAN_DOWNGRADE: 'Paketin otomatik planları kapsamıyor',
  ACCOUNT_SUSPENDED: 'Hesabın askıya alındı',
}

/** Duraklatma nedenine göre kullanıcının yapacağı iş. */
export const PAUSE_REASON_FIX: Record<PauseReason, string> = {
  QUEUE_EMPTY: 'Sıradaki konulara yeni konu ekle, sonra planı yeniden başlat.',
  QUOTA_EXCEEDED: 'Hakların ayın başında yenilenince planı yeniden başlatabilirsin.',
  ACCOUNT_NOT_AVAILABLE:
    'Bağlı hesaplar sayfasından hesabı yeniden bağla, sonra planı yeniden başlat.',
  PLAN_DOWNGRADE: 'Otomatik planları kullanmak için paketini yükseltmen gerekir.',
  ACCOUNT_SUSPENDED: 'Ayrıntı için destek ekibiyle iletişime geç.',
}

export interface SeriesInput {
  name: string
  pillar: string
  social_account_id: number
  days: Weekday[]
  time: string
  language: Language
  voice: Voice
  visual_style: VisualStyle
  target_duration: number
  approval_mode: ApprovalMode
}

export interface Series extends SeriesInput {
  id: number
  social_account_id: number
  platform: Platform | null
  account_handle: string | null
  status: SeriesStatus
  pause_reason: PauseReason | null
  created_at: string
  updated_at: string
}

export interface Topic {
  id: number
  text: string
  status: TopicStatus
  position: number | null
  published_at: string | null
  created_at: string
}

export const SERIES_KEY = ['series']
const topicsKey = (id: number) => [...SERIES_KEY, id, 'topics']

export function useSeriesList() {
  return useQuery({ queryKey: SERIES_KEY, queryFn: () => apiFetch<Series[]>('/api/series') })
}

export function useSeries(id: number) {
  return useQuery({
    queryKey: [...SERIES_KEY, id],
    queryFn: () => apiFetch<Series>(`/api/series/${id}`),
  })
}

type Method = 'POST' | 'PATCH' | 'DELETE'
const json = (method: Method, body?: unknown) => ({ method, body })

function useInvalidateSeries() {
  const client = useQueryClient()
  return () => client.invalidateQueries({ queryKey: SERIES_KEY })
}

export function useCreateSeries() {
  const invalidate = useInvalidateSeries()
  return useMutation({
    mutationFn: (input: SeriesInput) => apiFetch<Series>('/api/series', json('POST', input)),
    onSuccess: () => invalidate(),
  })
}

export function useUpdateSeries(id: number) {
  const invalidate = useInvalidateSeries()
  return useMutation({
    mutationFn: (input: Partial<SeriesInput>) =>
      apiFetch<Series>(`/api/series/${id}`, json('PATCH', input)),
    onSuccess: () => invalidate(),
  })
}

export type SeriesAction = 'activate' | 'pause' | 'stop'

export function useSeriesAction(id: number) {
  const invalidate = useInvalidateSeries()
  return useMutation({
    mutationFn: (action: SeriesAction) =>
      apiFetch<Series>(`/api/series/${id}/${action}`, json('POST')),
    onSuccess: () => invalidate(),
  })
}

export function useTopics(id: number) {
  return useQuery({
    queryKey: topicsKey(id),
    queryFn: () => apiFetch<Topic[]>(`/api/series/${id}/topics`),
  })
}

/** Ekle/taşı/sil yanıtı güncel kuyruktur; önbelleğe doğrudan yazılır. */
function useTopicMutation<T>(id: number, request: (arg: T) => Promise<Topic[]>) {
  const client = useQueryClient()
  return useMutation({
    mutationFn: request,
    onSuccess: (topics) => client.setQueryData(topicsKey(id), topics),
  })
}

export function useAddTopic(id: number) {
  return useTopicMutation(id, (text: string) =>
    apiFetch<Topic[]>(`/api/series/${id}/topics`, json('POST', { text })),
  )
}

export function useMoveTopic(id: number) {
  return useTopicMutation(id, ({ topicId, position }: { topicId: number; position: number }) =>
    apiFetch<Topic[]>(`/api/series/${id}/topics/${topicId}`, json('PATCH', { position })),
  )
}

export function useRemoveTopic(id: number) {
  return useTopicMutation(id, (topicId: number) =>
    apiFetch<Topic[]>(`/api/series/${id}/topics/${topicId}`, json('DELETE')),
  )
}

export function useSuggestTopics(id: number) {
  return useMutation({
    mutationFn: () =>
      apiFetch<{ suggestions: string[] }>(`/api/series/${id}/topics/suggest`, json('POST')),
  })
}

export const daysLabel = (days: Weekday[]) =>
  WEEKDAYS.filter((d) => days.includes(d.value))
    .map((d) => d.short)
    .join(', ')

const WORKDAYS: Weekday[] = ['MON', 'TUE', 'WED', 'THU', 'FRI']

/** "Her Pazartesi ve Perşembe, 18:00" · "Her gün, 09:30" · "Hafta içi her gün, 12:00". */
export function scheduleSentence(days: readonly string[], time: string): string {
  const picked = WEEKDAYS.filter((d) => days.includes(d.value))
  if (!picked.length) return ''
  let when: string
  if (picked.length === 7) when = 'Her gün'
  else if (picked.length === 5 && WORKDAYS.every((d) => days.includes(d))) {
    when = 'Hafta içi her gün'
  } else {
    const names = picked.map((d) => d.label)
    const last = names.pop()
    when = `Her ${names.length ? `${names.join(', ')} ve ${last}` : last}`
  }
  return time ? `${when}, ${time}` : when
}

// --- Çalıştırma geçmişi (FR-18e; T12.6) ---

export type SeriesRunStatus = 'RUNNING' | 'COMPLETED' | 'SKIPPED'

export const TOPIC_STATUS_LABELS: Record<TopicStatus, string> = {
  QUEUED: 'Sırada',
  IN_PROGRESS: 'Hazırlanıyor',
  PUBLISHED: 'Paylaşıldı',
  REMOVED: 'Kaldırıldı',
}

export const RUN_STATUS_LABELS: Record<SeriesRunStatus, string> = {
  RUNNING: 'Üretiliyor',
  COMPLETED: 'Tamamlandı',
  SKIPPED: 'Atlandı',
}

/** Atlama nedenlerinden hata metinlerinde olmayanlar (K-53). */
export const RUN_REASON_LABELS: Record<string, string> = {
  INTERRUPTED: 'Sunucu yeniden başlatıldığı için yarıda kaldı.',
  SERIES_STATE_INVALID: 'Plan sonlandırıldığı için üretim bırakıldı.',
}

export interface SeriesRun {
  id: number
  slot_at: string
  topic_id: number | null
  topic_text: string | null
  status: SeriesRunStatus
  reason: string | null
  project_id: number | null
  post_id: number | null
  post_status: PostStatus | null
  created_at: string
  finished_at: string | null
}

export function useSeriesRuns(id: number) {
  return useQuery({
    queryKey: [...SERIES_KEY, id, 'runs'],
    queryFn: () => apiFetch<SeriesRun[]>(`/api/series/${id}/runs`),
    // Üretim sürerken sonucu (tamamlandı/atlandı) görmek için düzenli yeniden okunur.
    refetchInterval: (query) =>
      query.state.data?.some((r) => r.status === 'RUNNING') ? RENDER_POLL_MS : false,
  })
}
