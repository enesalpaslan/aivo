import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { apiFetch } from './client'

export type Sector =
  | 'FOOD_BEVERAGE'
  | 'RETAIL'
  | 'BEAUTY_CARE'
  | 'HEALTH_SPORT'
  | 'REAL_ESTATE'
  | 'EDUCATION'
  | 'SERVICE'
  | 'OTHER'
export type Tone = 'INFORMATIVE' | 'ENTERTAINING' | 'PERSUASIVE' | 'FRIENDLY'

/** FR-15a listeleri; kodlar API'de, etiketler arayüzde (K-18). */
export const SECTORS: { value: Sector; label: string }[] = [
  { value: 'FOOD_BEVERAGE', label: 'Yiyecek-İçecek' },
  { value: 'RETAIL', label: 'Perakende' },
  { value: 'BEAUTY_CARE', label: 'Güzellik-Bakım' },
  { value: 'HEALTH_SPORT', label: 'Sağlık-Spor' },
  { value: 'REAL_ESTATE', label: 'Emlak' },
  { value: 'EDUCATION', label: 'Eğitim' },
  { value: 'SERVICE', label: 'Hizmet' },
  { value: 'OTHER', label: 'Diğer' },
]

export const TONES: { value: Tone; label: string }[] = [
  { value: 'INFORMATIVE', label: 'Bilgilendirici' },
  { value: 'ENTERTAINING', label: 'Eğlenceli' },
  { value: 'PERSUASIVE', label: 'İkna edici' },
  { value: 'FRIENDLY', label: 'Samimi' },
]

export interface BrandProfile {
  business_name: string
  sector: Sector
  audience: string
  tone: Tone
  cta: string | null
  banned_words: string[]
}

export const BRAND_PROFILE_KEY = ['brand-profile'] as const

/** Hesabın marka profili; henüz yoksa `null` (K-18). */
export function useBrandProfile() {
  return useQuery({
    queryKey: BRAND_PROFILE_KEY,
    queryFn: () => apiFetch<BrandProfile | null>('/api/brand-profile'),
  })
}

export function useSaveBrandProfile() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (body: BrandProfile) =>
      apiFetch<BrandProfile>('/api/brand-profile', { method: 'PUT', body }),
    onSuccess: (saved) => queryClient.setQueryData(BRAND_PROFILE_KEY, saved),
  })
}
