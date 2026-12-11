import { keepPreviousData, useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { apiFetch } from './client'

export type AccountStatus = 'ACTIVE' | 'SUSPENDED'
export type PlanName = 'FREE' | 'PRO'

export interface Account {
  id: number
  email: string
  role: 'BUSINESS' | 'ADMIN'
  business_name: string | null
  plan: PlanName
  status: AccountStatus
  quota_used: number
  quota_limit: number
  active_series: number
}

export interface AccountPage {
  items: Account[]
  page: number
  page_size: number
  total: number
}

export const ACCOUNT_STATUS_TEXT: Record<AccountStatus, string> = {
  ACTIVE: 'Aktif',
  SUSPENDED: 'Askıda',
}
export const PLAN_TEXT: Record<PlanName, string> = { FREE: 'Free', PRO: 'Pro' }

export const ACCOUNTS_KEY = ['admin', 'users'] as const

export function accountsQuery(status: AccountStatus | '', page: number): string {
  const params = new URLSearchParams()
  if (status) params.set('status', status)
  if (page > 1) params.set('page', String(page))
  const query = params.toString()
  return query ? `/api/admin/users?${query}` : '/api/admin/users'
}

/** FR-14a: hesaplar, durum filtresiyle. */
export function useAccounts(status: AccountStatus | '', page: number) {
  return useQuery({
    queryKey: [...ACCOUNTS_KEY, status, page],
    queryFn: () => apiFetch<AccountPage>(accountsQuery(status, page)),
    placeholderData: keepPreviousData,
  })
}

export type AccountChange = { status: AccountStatus } | { plan: PlanName }

/** FR-14b–d: askıya al / aktifleştir / plan değiştir. */
export function useChangeAccount() {
  const client = useQueryClient()
  return useMutation({
    mutationFn: ({ id, change }: { id: number; change: AccountChange }) =>
      apiFetch<Account>(`/api/admin/users/${id}`, { method: 'PATCH', body: change }),
    onSuccess: () => client.invalidateQueries({ queryKey: ACCOUNTS_KEY }),
  })
}
