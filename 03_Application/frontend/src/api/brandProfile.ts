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
  { value: 'FOOD_BEVERAGE', label: 'Kafe ve restoran' },
  { value: 'RETAIL', label: 'Mağaza ve butik' },
  { value: 'BEAUTY_CARE', label: 'Güzellik ve bakım' },
  { value: 'HEALTH_SPORT', label: 'Sağlık ve spor' },
  { value: 'REAL_ESTATE', label: 'Emlak' },
  { value: 'EDUCATION', label: 'Eğitim' },
  { value: 'SERVICE', label: 'Hizmet' },
  { value: 'OTHER', label: 'Diğer' },
]

/** UI_GLOSSARY: "Nasıl konuşalım?"; her ton örnek bir cümleyle anlatılır (T21.4). */
export const TONES: { value: Tone; label: string; example: string }[] = [
  {
    value: 'FRIENDLY',
    label: 'Samimi',
    example: 'Bugün seni bekliyoruz, bir uğra da sohbet edelim!',
  },
  {
    value: 'INFORMATIVE',
    label: 'Bilgilendirici',
    example: 'Ürünlerimizi seçerken nelere dikkat ettiğimizi üç adımda anlatalım.',
  },
  {
    value: 'ENTERTAINING',
    label: 'Eğlenceli',
    example: 'Pazartesi sendromuna birebir çözümümüz var!',
  },
  {
    value: 'PERSUASIVE',
    label: 'İkna edici',
    example: 'Bu hafta sonuna kadar ikinci ürün yarı fiyatına, kaçırma!',
  },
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
