import { useQuery } from '@tanstack/react-query'
import { apiFetch } from './client'
import type { Platform } from './projects'

/** SRS 1.3 çalışma modu: DENEME (mock/sandbox) veya GERÇEK. */
export interface SystemInfo {
  mode: 'DENEME' | 'GERCEK'
  version: string
  /** Bağlanabilen platformlar; GERÇEK modda yalnızca uygulama kimliği girilmiş olanlar (K-107). */
  platforms: Platform[]
  /** FR-23 (K-114): trend taraması kullanılabilir mi (GERÇEK modda YouTube anahtarı gerekir). */
  trends: boolean
}

/** FR-25(a): çalışma modu uygulama açıkken değişmez; bir kez okunur. */
export function useSystemInfo() {
  return useQuery({
    queryKey: ['system-info'],
    queryFn: () => apiFetch<SystemInfo>('/api/system/info'),
    staleTime: Infinity,
    retry: false,
  })
}
