import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { apiFetch } from './client'
import type { Platform } from './projects'

export type AccountStatus = 'ACTIVE' | 'EXPIRED'

/** FR-04 / K-35: belirteç ve platform hesap kimliği API'de yok. */
export interface SocialAccount {
  id: number
  platform: Platform
  handle: string
  status: AccountStatus
  token_expires_at: string
  created_at: string
  /** FR-22e: platformun uygulamaya tanıdığı görünürlük kısıtı (ör. TikTok SELF_ONLY). */
  visibility_limit?: string | null
  /** Yenileme kimliği var: bağlantı süresi dolmadan kendiliğinden yenilenir. */
  auto_renews?: boolean
}

/** Kısıt → kullanıcı metni; bilinmeyen kısıt genel metinle gösterilir. */
export function visibilityLimitLabel(limit: string | null | undefined): string | null {
  if (!limit) return null
  return limit === 'SELF_ONLY' ? 'Yalnızca gizli paylaşabilir' : 'Görünürlüğü kısıtlı'
}

export const ACCOUNT_STATUS_LABELS: Record<AccountStatus, string> = {
  ACTIVE: 'Bağlı',
  EXPIRED: 'Yeniden bağlanmalı',
}

export const SOCIAL_ACCOUNTS_KEY = ['social-accounts']

export function useSocialAccounts() {
  return useQuery({
    queryKey: SOCIAL_ACCOUNTS_KEY,
    queryFn: () => apiFetch<SocialAccount[]>('/api/social-accounts'),
  })
}

/** Tarayıcıyı platformun (sandbox) izin sayfasına götürür. Testte değiştirilebilir. */
export const browser = {
  go: (url: string) => window.location.assign(url),
}

/** FR-04a: bağlamayı başlat → yetkilendirme sayfasına git. */
export function useConnectAccount() {
  return useMutation({
    mutationFn: (platform: Platform) =>
      apiFetch<{ authorization_url: string }>('/api/social-accounts/connect', {
        method: 'POST',
        body: { platform },
      }),
    onSuccess: (data) => browser.go(data.authorization_url),
  })
}

/** Platform geri dönüşü (K-35): `code` + `state` sunucuya oturum belirteciyle iletilir. */
export function useCompleteConnect() {
  const client = useQueryClient()
  return useMutation({
    mutationFn: ({ code, state }: { code: string; state: string }) =>
      apiFetch<SocialAccount>(
        `/api/social-accounts/callback?${new URLSearchParams({ code, state })}`,
      ),
    onSuccess: () => client.invalidateQueries({ queryKey: SOCIAL_ACCOUNTS_KEY }),
  })
}

/** FR-04d: bağlantıyı kaldır. */
export function useRemoveAccount() {
  const client = useQueryClient()
  return useMutation({
    mutationFn: (id: number) => apiFetch<void>(`/api/social-accounts/${id}`, { method: 'DELETE' }),
    onSuccess: (_, id) =>
      client.setQueryData<SocialAccount[]>(SOCIAL_ACCOUNTS_KEY, (list) =>
        list?.filter((a) => a.id !== id),
      ),
  })
}
