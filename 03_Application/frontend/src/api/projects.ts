import { keepPreviousData, useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { apiBlob, apiFetch } from './client'

export type Platform = 'YOUTUBE_SHORTS' | 'TIKTOK' | 'INSTAGRAM_REELS'
export type Language = 'TR' | 'EN'
export type Voice = 'TR_FEMALE' | 'TR_MALE' | 'EN_FEMALE' | 'EN_MALE'
export type VisualStyle = 'REALISTIC' | 'ILLUSTRATION' | 'MINIMAL'
export type ProjectStatus = 'DRAFT' | 'SCRIPT_READY' | 'RENDERING' | 'RENDERED' | 'RENDER_FAILED'

/** Kodlar API'de, etiketler arayüzde. Azami süreler SRS 5.2 platform profillerinin
 * istemci kopyasıdır (yalnızca ön doğrulama; kesin denetim sunucuda, C-05). */
export const PLATFORMS: {
  value: Platform
  label: string
  maxDuration: number
  captionMax: number
  maxHashtags: number
}[] = [
  {
    value: 'YOUTUBE_SHORTS',
    label: 'YouTube Shorts',
    maxDuration: 60,
    captionMax: 100,
    maxHashtags: 30,
  },
  { value: 'TIKTOK', label: 'TikTok', maxDuration: 180, captionMax: 2200, maxHashtags: 30 },
  {
    value: 'INSTAGRAM_REELS',
    label: 'Instagram Reels',
    maxDuration: 90,
    captionMax: 2200,
    maxHashtags: 30,
  },
]
export const MIN_DURATION = 15

export const LANGUAGES: { value: Language; label: string }[] = [
  { value: 'TR', label: 'Türkçe' },
  { value: 'EN', label: 'İngilizce' },
]

/** BR-18: ses dili proje diliyle aynı olmalı; liste dile göre süzülür. */
export const VOICES: { value: Voice; label: string; language: Language }[] = [
  { value: 'TR_FEMALE', label: 'Kadın sesi (Türkçe)', language: 'TR' },
  { value: 'TR_MALE', label: 'Erkek sesi (Türkçe)', language: 'TR' },
  { value: 'EN_FEMALE', label: 'Kadın sesi (İngilizce)', language: 'EN' },
  { value: 'EN_MALE', label: 'Erkek sesi (İngilizce)', language: 'EN' },
]

export const VISUAL_STYLES: { value: VisualStyle; label: string; hint: string }[] = [
  {
    value: 'REALISTIC',
    label: 'Gerçekçi fotoğraf',
    hint: 'Gerçek mekân ve ürün fotoğrafları gibi',
  },
  { value: 'ILLUSTRATION', label: 'Çizim', hint: 'Renkli, illüstrasyon tarzında görseller' },
  { value: 'MINIMAL', label: 'Sade ve modern', hint: 'Az öğeli, temiz ve ferah görüntüler' },
]

export const STATUS_LABELS: Record<ProjectStatus, string> = {
  DRAFT: 'Metin bekliyor',
  SCRIPT_READY: 'Metin hazır',
  RENDERING: 'Video hazırlanıyor',
  RENDERED: 'Video hazır',
  RENDER_FAILED: 'Oluşturulamadı',
}

export const label = <T extends string>(list: { value: T; label: string }[], value: T) =>
  list.find((x) => x.value === value)?.label ?? value

export interface Scene {
  position: number
  narration: string
  visual_description: string
}

export interface NewProject {
  topic: string
  target_platforms: Platform[]
  language: Language
  voice: Voice
  visual_style: VisualStyle
  target_duration: number
}

export interface ProjectSummary extends Omit<NewProject, 'voice'> {
  id: number
  status: ProjectStatus
  script_title: string | null
  created_at: string
  updated_at: string
}

export interface Project extends ProjectSummary {
  voice: Voice
  scenes: Scene[]
  captions: Caption[]
  video_duration: number | null
  render_error: string | null
  /** FR-20(e): yalnızca RENDERING iken; 0–100 ve o anki adım. */
  render_progress?: number | null
  render_step?: RenderStep | null
  /** FR-21(d): yalnızca RENDERED iken; gerçekleşen maliyet, ABD doları ("0.64"). */
  render_cost_usd?: string | null
}

export type RenderStep = 'VISUALS' | 'CLIP' | 'SPEECH' | 'COMPOSE'

/** FR-20(e) adım adları (UI_GLOSSARY: "render" yerine "video hazırlama"). */
export const RENDER_STEPS: Record<RenderStep, string> = {
  VISUALS: 'Sahne görselleri hazırlanıyor',
  CLIP: 'Açılış klibi hazırlanıyor',
  SPEECH: 'Seslendirme yapılıyor',
  COMPOSE: 'Video birleştiriliyor',
}

export interface Caption {
  platform: Platform
  text: string
  hashtags: string[]
}

export interface Quota {
  plan: 'FREE' | 'PRO'
  used: number
  limit: number
  period_start: string
}

/** FR-08f render hata nedenleri (K-31) → kullanıcı metni. */
export const RENDER_ERRORS: Record<string, string> = {
  TTS_FAILED: 'Seslendirme hazırlanamadı.',
  VISUAL_FAILED: 'Sahne görüntüleri hazırlanamadı.',
  CLIP_FAILED: 'Açılış klibi hazırlanamadı.',
  COMPOSE_FAILED: 'Sahneler videoda birleştirilemedi.',
  RENDER_TIMEOUT: 'Video 10 dakika içinde tamamlanamadı.',
  INTERRUPTED: 'Sunucu yeniden başlatıldığı için video hazırlığı yarıda kaldı.',
  INTERNAL_ERROR: 'Beklenmeyen bir sorun oluştu.',
}

/** RENDERING sırasında proje durumunun sorgulanma aralığı (ms). */
export const RENDER_POLL_MS = 3000

export interface ProjectPage {
  items: ProjectSummary[]
  page: number
  page_size: number
  total: number
}

export interface ProjectFilters {
  status?: ProjectStatus | ''
  platform?: Platform | ''
  created_from?: string
  created_to?: string
  page?: number
}

export interface EditedScript {
  title: string
  scenes: { narration: string; visual_description: string }[]
}

export const PROJECTS_KEY = ['projects'] as const
const projectKey = (id: number) => [...PROJECTS_KEY, 'detail', id] as const

export function projectsQuery(filters: ProjectFilters): string {
  const params = new URLSearchParams()
  for (const [key, value] of Object.entries(filters)) {
    if (value !== undefined && value !== '' && !(key === 'page' && value === 1)) {
      params.set(key, String(value))
    }
  }
  const query = params.toString()
  return query ? `/api/projects?${query}` : '/api/projects'
}

/** FR-13a: filtreli, sayfa başına 20, en yeniden eskiye. */
export function useProjects(filters: ProjectFilters) {
  return useQuery({
    queryKey: [...PROJECTS_KEY, 'list', filters],
    queryFn: () => apiFetch<ProjectPage>(projectsQuery(filters)),
    placeholderData: keepPreviousData,
  })
}

export function useProject(id: number) {
  return useQuery({
    queryKey: projectKey(id),
    queryFn: () => apiFetch<Project>(`/api/projects/${id}`),
    // Video hazırlanırken durum periyodik sorgulanır (FR-08, T6.4).
    refetchInterval: (query) => (query.state.data?.status === 'RENDERING' ? RENDER_POLL_MS : false),
  })
}

export function useCreateProject() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (body: NewProject) => apiFetch<Project>('/api/projects', { method: 'POST', body }),
    onSuccess: (project) => {
      queryClient.setQueryData(projectKey(project.id), project)
      void queryClient.invalidateQueries({ queryKey: [...PROJECTS_KEY, 'list'] })
    },
  })
}

/** Senaryo işlemlerinin ortak kalıbı: yanıt güncel projedir, önbelleğe yazılır. */
function useScriptMutation<V>(id: number, request: (vars: V) => Promise<Project>) {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: request,
    onSuccess: (project) => {
      queryClient.setQueryData(projectKey(id), project)
      void queryClient.invalidateQueries({ queryKey: [...PROJECTS_KEY, 'list'] })
    },
  })
}

/** FR-06a–d: AI ile senaryo üret. */
export function useGenerateScript(id: number) {
  return useScriptMutation<void>(id, () =>
    apiFetch<Project>(`/api/projects/${id}/script`, { method: 'POST' }),
  )
}

/** FR-06e: kendi senaryosunu gir. */
export function useManualScript(id: number) {
  return useScriptMutation<{ title: string; text: string }>(id, (body) =>
    apiFetch<Project>(`/api/projects/${id}/script/manual`, { method: 'POST', body }),
  )
}

/** FR-07: senaryoyu düzenle (başlık, sahne ekle/sil/sırala). */
export function useEditScript(id: number) {
  return useScriptMutation<EditedScript>(id, (body) =>
    apiFetch<Project>(`/api/projects/${id}/script`, { method: 'PUT', body }),
  )
}

export const QUOTA_KEY = ['quota'] as const

/** BR-03: bu ayki render kullanımı. */
export function useQuota() {
  return useQuery({ queryKey: QUOTA_KEY, queryFn: () => apiFetch<Quota>('/api/me/quota') })
}

/** FR-21(a)(e): videoyu oluşturmadan önce tahmini maliyet ve planın kalemleri. */
export interface CostEstimate {
  estimate_usd: string
  limit_usd: string
  within_limit: boolean
  trial: boolean
  images: number
  clip_seconds: number
  speech_chars: number
}

export function useCostEstimate(id: number, enabled: boolean, version: string) {
  return useQuery({
    queryKey: ['projects', id, 'cost-estimate', version],
    queryFn: () => apiFetch<CostEstimate>(`/api/projects/${id}/cost-estimate`),
    enabled,
    retry: false,
  })
}

/** "0.42" → "0,42 $" */
export const formatUsd = (value: string) =>
  `${Number(value).toLocaleString('tr-TR', { minimumFractionDigits: 2, maximumFractionDigits: 2 })} $`

/** FR-08a: render başlat; proje RENDERING döner, kota yeniden sorgulanır. */
export function useStartRender(id: number) {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: () => apiFetch<Project>(`/api/projects/${id}/render`, { method: 'POST' }),
    onSuccess: (project) => {
      queryClient.setQueryData(projectKey(id), project)
      void queryClient.invalidateQueries({ queryKey: QUOTA_KEY })
      void queryClient.invalidateQueries({ queryKey: [...PROJECTS_KEY, 'list'] })
    },
  })
}

/** Videoyu indirip oynatılabilir nesne URL'si verir (K-32). `version` değişince yeniden alır. */
export function useVideoUrl(id: number, version: string | null) {
  return useQuery({
    queryKey: [...PROJECTS_KEY, 'video', id, version],
    queryFn: async () => URL.createObjectURL(await apiBlob(`/api/projects/${id}/video`)),
    enabled: version !== null,
    staleTime: Infinity,
    gcTime: 0,
  })
}

/** FR-09a: her hedef platform için açıklama/hashtag önerisi üret (kaydedilir, K-34). */
export function useGenerateCaptions(id: number) {
  return useScriptMutation<void>(id, () =>
    apiFetch<Project>(`/api/projects/${id}/captions/generate`, { method: 'POST' }),
  )
}

/** FR-09b: bir platformun açıklamasını kaydet. */
export function useSaveCaption(id: number, platform: Platform) {
  return useScriptMutation<{ text: string; hashtags: string[] }>(id, (body) =>
    apiFetch<Project>(`/api/projects/${id}/captions/${platform}`, { method: 'PUT', body }),
  )
}
