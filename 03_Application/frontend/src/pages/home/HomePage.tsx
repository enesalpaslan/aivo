import { useQuery } from '@tanstack/react-query'
import { apiFetch } from '../../api/client'

/** Pano yer tutucusu: Faz 14'te gerçek pano gelir. Şimdilik sunucu durumunu gösterir. */
export function HomePage() {
  const health = useQuery({
    queryKey: ['health'],
    queryFn: () => apiFetch<{ status: string }>('/api/health'),
    retry: false,
  })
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
