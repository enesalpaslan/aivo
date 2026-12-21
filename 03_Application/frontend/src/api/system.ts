import { useQuery } from '@tanstack/react-query'
import { apiFetch } from './client'

/** SRS 1.3 çalışma modu: DENEME (mock/sandbox) veya GERÇEK. */
export interface SystemInfo {
  mode: 'DENEME' | 'GERCEK'
  version: string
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

/**
 * Platform bağlantıları şimdilik sandbox'tadır (gerçek OAuth Faz 23'te, K-94). Gerçek
 * bağlantı gelince bu sabit kaldırılır ve hesap ekranındaki uyarı yalnızca DENEME modunda kalır.
 */
export const PLATFORMS_ARE_SANDBOX = true
