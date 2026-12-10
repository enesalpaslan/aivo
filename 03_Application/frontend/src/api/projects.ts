import { keepPreviousData, useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { apiFetch } from './client'

export type Platform = 'YOUTUBE_SHORTS' | 'TIKTOK' | 'INSTAGRAM_REELS'
export type Language = 'TR' | 'EN'
export type Voice = 'TR_FEMALE' | 'TR_MALE' | 'EN_FEMALE' | 'EN_MALE'
export type VisualStyle = 'REALISTIC' | 'ILLUSTRATION' | 'MINIMAL'
export type ProjectStatus = 'DRAFT' | 'SCRIPT_READY' | 'RENDERING' | 'RENDERED' | 'RENDER_FAILED'

/** Kodlar API'de, etiketler arayüzde. Azami süreler SRS 5.2 platform profillerinin
 * istemci kopyasıdır (yalnızca ön doğrulama; kesin denetim sunucuda, C-05). */
export const PLATFORMS: { value: Platform; label: string; maxDuration: number }[] = [
  { value: 'YOUTUBE_SHORTS', label: 'YouTube Shorts', maxDuration: 60 },
  { value: 'TIKTOK', label: 'TikTok', maxDuration: 180 },
  { value: 'INSTAGRAM_REELS', label: 'Instagram Reels', maxDuration: 90 },
]
export const MIN_DURATION = 15

export const LANGUAGES: { value: Language; label: string }[] = [
  { value: 'TR', label: 'Türkçe' },
  { value: 'EN', label: 'İngilizce' },
]

/** BR-18: ses dili proje diliyle aynı olmalı; liste dile göre süzülür. */
export const VOICES: { value: Voice; label: string; language: Language }[] = [
  { value: 'TR_FEMALE', label: 'Türkçe — kadın', language: 'TR' },
  { value: 'TR_MALE', label: 'Türkçe — erkek', language: 'TR' },
  { value: 'EN_FEMALE', label: 'İngilizce — kadın', language: 'EN' },
  { value: 'EN_MALE', label: 'İngilizce — erkek', language: 'EN' },
]

export const VISUAL_STYLES: { value: VisualStyle; label: string }[] = [
  { value: 'REALISTIC', label: 'Gerçekçi' },
  { value: 'ILLUSTRATION', label: 'İllüstrasyon' },
  { value: 'MINIMAL', label: 'Minimal' },
]

export const STATUS_LABELS: Record<ProjectStatus, string> = {
  DRAFT: 'Taslak',
  SCRIPT_READY: 'Senaryo hazır',
  RENDERING: 'Video hazırlanıyor',
  RENDERED: 'Video hazır',
  RENDER_FAILED: 'Video üretilemedi',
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
  video_duration: number | null
}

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
