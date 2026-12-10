import { useQuery } from '@tanstack/react-query'
import { Navigate } from 'react-router'
import { useBrandProfile } from '../../api/brandProfile'
import { apiFetch } from '../../api/client'
import { LoadingState } from '../../components/StateViews'

/** Pano yer tutucusu: Faz 14'te gerçek pano gelir. Profili olmayan hesap önce
 * marka profili ekranına gönderilir (FR-15b, MT-03 adım 1). */
export function HomePage() {
  const profile = useBrandProfile()
  const health = useQuery({
    queryKey: ['health'],
    queryFn: () => apiFetch<{ status: string }>('/api/health'),
    retry: false,
  })
  if (profile.isPending) return <LoadingState />
  if (profile.data === null) return <Navigate to="/marka-profili" replace />
  const text = health.isPending
    ? 'Sunucu kontrol ediliyor…'
    : health.data?.status === 'ok'
      ? 'Sunucu çalışıyor'
      : 'Sunucuya ulaşılamadı'
  return (
    <section>
      <h1>Pano</h1>
      <p>KOBİ'ler için yapay zekâ ile kısa video otomasyonu.</p>
      <p data-testid="api-status" role="status">
        {text}
      </p>
    </section>
  )
}
