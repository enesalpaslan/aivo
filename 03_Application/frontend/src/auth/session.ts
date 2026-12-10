import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useNavigate } from 'react-router'
import { apiFetch, getToken, setToken } from '../api/client'

export type Role = 'BUSINESS' | 'ADMIN'

export interface CurrentUser {
  id: number
  email: string
  role: Role
  plan: 'FREE' | 'PRO'
  status: 'ACTIVE' | 'SUSPENDED'
}

interface LoginResponse {
  token: string
  expires_at: string
  user: CurrentUser
}

export const ME_KEY = ['me'] as const

/** Rolün ana sayfası (rol bazlı yönlendirme). */
export function homeFor(role: Role): string {
  return role === 'ADMIN' ? '/yonetim' : '/'
}

/** Oturumdaki kullanıcı; belirteç yoksa istek atılmaz (K-17: GET /api/auth/me). */
export function useCurrentUser() {
  const token = getToken()
  return useQuery({
    queryKey: ME_KEY,
    queryFn: () => apiFetch<CurrentUser>('/api/auth/me'),
    enabled: token !== null,
    retry: false,
    staleTime: Infinity,
  })
}

export function useLogin() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (body: { email: string; password: string }) =>
      apiFetch<LoginResponse>('/api/auth/login', { method: 'POST', body }),
    onSuccess: (data) => {
      setToken(data.token)
      queryClient.setQueryData(ME_KEY, data.user)
    },
  })
}

export function useLogout() {
  const queryClient = useQueryClient()
  const navigate = useNavigate()
  return useMutation({
    mutationFn: () => apiFetch<void>('/api/auth/logout', { method: 'POST' }),
    // Sunucu yanıtı ne olursa olsun istemcideki oturum kapanır.
    onSettled: () => {
      setToken(null)
      queryClient.clear()
      void navigate('/giris')
    },
  })
}
