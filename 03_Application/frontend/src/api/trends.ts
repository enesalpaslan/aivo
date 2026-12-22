import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { apiFetch } from './client'
import { PROJECTS_KEY, type NewProject, type Project } from './projects'
import { SERIES_KEY, type Topic } from './series'

/** FR-23: trend taraması (SRS 6.4 TrendReport) ve video fikirleri. */
export type TrendStatus = 'QUEUED' | 'RUNNING' | 'COMPLETED' | 'FAILED'
export type TrendStep = 'RESEARCH' | 'COLLECT' | 'ANALYZE' | 'ADAPT'
export type TrendFailReason =
  'NO_SOURCES' | 'ANALYSIS_FAILED' | 'NO_VALID_IDEAS' | 'SOURCE_UNAVAILABLE' | 'AI_UNAVAILABLE'

export interface TrendReport {
  id: number
  status: TrendStatus
  step: TrendStep | null
  reason: TrendFailReason | null
  queries: string[]
  started_at: string
  finished_at: string | null
}

export interface TrendVideo {
  id: number
  platform_video_id: string
  title: string
  channel: string
  duration: number
  views: number
  published_at: string
  thumbnail_url: string | null
  url: string
  analysis: { topic: string; hook: string; style: string; visual: string; why: string } | null
}

export interface TrendIdea {
  id: number
  title: string
  hook: string
  outline: string[]
  source_video_ids: number[]
  use_count: number
  project_ids: number[]
  topics: { series_id: number; topic_id: number }[]
}

export interface TrendReportDetail extends TrendReport {
  videos: TrendVideo[]
  ideas: TrendIdea[]
}

export const TREND_STATUS_LABELS: Record<TrendStatus, string> = {
  QUEUED: 'Taranıyor',
  RUNNING: 'Taranıyor',
  COMPLETED: 'Hazır',
  FAILED: 'Tamamlanamadı',
}

/** Taramanın adımları (FR-23 b–e), kullanıcı diliyle. */
export const TREND_STEPS: { value: TrendStep; label: string }[] = [
  { value: 'RESEARCH', label: 'Aranacak konular' },
  { value: 'COLLECT', label: 'Popüler videolar' },
  { value: 'ANALYZE', label: 'Neden tuttuğu' },
  { value: 'ADAPT', label: 'Sana özel fikirler' },
]

export const TREND_FAIL_LABELS: Record<TrendFailReason, string> = {
  NO_SOURCES: 'Son 30 günde sektörüne uygun popüler kısa video bulunamadı.',
  ANALYSIS_FAILED: 'Bulunan videolar yeterince incelenemedi.',
  NO_VALID_IDEAS: 'Markana uygun fikir çıkarılamadı.',
  SOURCE_UNAVAILABLE: 'YouTube’a şu an ulaşılamadı.',
  AI_UNAVAILABLE: 'Yapay zekâ servisine şu an ulaşılamadı.',
}

export const TRENDS_KEY = ['trends'] as const
/** Tarama sürerken adım bu aralıkla yenilenir. */
export const TREND_POLL_MS = 3000

export function isRunning(status: TrendStatus | undefined) {
  return status === 'QUEUED' || status === 'RUNNING'
}

export function useTrendReports() {
  return useQuery({
    queryKey: TRENDS_KEY,
    queryFn: () => apiFetch<TrendReport[]>('/api/trends'),
    refetchInterval: (q) =>
      q.state.data?.some((r) => isRunning(r.status)) ? TREND_POLL_MS : false,
  })
}

export function useTrendReport(id: number | null) {
  return useQuery({
    queryKey: [...TRENDS_KEY, id],
    queryFn: () => apiFetch<TrendReportDetail>(`/api/trends/${id}`),
    enabled: id !== null,
    refetchInterval: (q) => (isRunning(q.state.data?.status) ? TREND_POLL_MS : false),
  })
}

export function useStartTrendScan() {
  const client = useQueryClient()
  return useMutation({
    mutationFn: () => apiFetch<TrendReport>('/api/trends', { method: 'POST' }),
    onSuccess: () => client.invalidateQueries({ queryKey: TRENDS_KEY }),
  })
}

export type IdeaProjectInput = Omit<NewProject, 'topic'>

export function useProjectFromIdea(ideaId: number) {
  const client = useQueryClient()
  return useMutation({
    mutationFn: (body: IdeaProjectInput) =>
      apiFetch<Project>(`/api/trends/ideas/${ideaId}/project`, { method: 'POST', body }),
    onSuccess: () => {
      void client.invalidateQueries({ queryKey: TRENDS_KEY })
      void client.invalidateQueries({ queryKey: [...PROJECTS_KEY, 'list'] })
    },
  })
}

export function useIdeaToSeries(ideaId: number) {
  const client = useQueryClient()
  return useMutation({
    mutationFn: (seriesId: number) =>
      apiFetch<Topic[]>(`/api/trends/ideas/${ideaId}/series-topic`, {
        method: 'POST',
        body: { series_id: seriesId },
      }),
    onSuccess: () => {
      void client.invalidateQueries({ queryKey: TRENDS_KEY })
      void client.invalidateQueries({ queryKey: SERIES_KEY })
    },
  })
}

/** "12.400 izlenme" gibi; büyük sayılar "1,2 Mn". */
export function viewsLabel(views: number) {
  if (views >= 1_000_000) {
    return `${(views / 1_000_000).toLocaleString('tr-TR', { maximumFractionDigits: 1 })} Mn izlenme`
  }
  return `${views.toLocaleString('tr-TR')} izlenme`
}

/** FR-24(a): fikirden oluşan videonun konusu (sunucudaki kuralla aynı). */
export function ideaTopic(idea: TrendIdea) {
  return `${idea.title} — ${idea.hook}`
}
