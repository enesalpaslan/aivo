import { useQuery } from '@tanstack/react-query'
import type { ReactNode } from 'react'
import { Link, Navigate } from 'react-router'
import { useBrandProfile } from '../../api/brandProfile'
import { apiFetch } from '../../api/client'
import { PLATFORMS, label, STATUS_LABELS, useProjects, useQuota } from '../../api/projects'
import { remainingLabel, usePendingApprovals, usePosts } from '../../api/posts'
import { SERIES_STATUS_LABELS, useSeriesList } from '../../api/series'
import { ErrorState, LoadingState } from '../../components/StateViews'
import { formatDateTime } from '../../lib/datetime'

const UPCOMING = 5
const RECENT = 3

/** SRS 6.1 pano: projeler, seriler, onay bekleyen videolar, yaklaşan yayınlar, kota.
 * Profili olmayan hesap önce marka profili ekranına gönderilir (FR-15b). */
export function HomePage() {
  const profile = useBrandProfile()
  if (profile.isPending) return <LoadingState />
  if (profile.data === null) return <Navigate to="/markam" replace />
  return (
    <section>
      <h1>Ana sayfa</h1>
      <div className="dashboard">
        <QuotaCard />
        <ApprovalsCard />
        <UpcomingCard />
        <ProjectsCard />
        <SeriesCard />
      </div>
      <ServerStatus />
    </section>
  )
}

function Card({ title, to, children }: { title: string; to: string; children: ReactNode }) {
  return (
    <section className="panel card" aria-label={title}>
      <h2>
        <Link to={to}>{title}</Link>
      </h2>
      {children}
    </section>
  )
}

function QuotaCard() {
  const quota = useQuota()
  return (
    <Card title="Video kotası" to="/videolar">
      {quota.isError && <ErrorState error={quota.error} />}
      {quota.data && (
        <p data-testid="dash-quota">
          Bu ay {quota.data.used} / {quota.data.limit} video ({quota.data.plan})
        </p>
      )}
    </Card>
  )
}

function ApprovalsCard() {
  const posts = usePendingApprovals()
  const items = posts.data?.items ?? []
  return (
    <Card title="Onay bekleyen videolar" to="/paylasimlar/kontrol">
      {posts.isError && <ErrorState error={posts.error} />}
      {posts.data && items.length === 0 && <p>Onay bekleyen video yok.</p>}
      <ul data-testid="dash-approvals">
        {items.map((p) => (
          <li key={p.id}>
            <Link to={`/paylasimlar/kontrol/${p.id}`}>{formatDateTime(p.scheduled_at)}</Link> —
            kalan {remainingLabel(p.approval_seconds_left ?? 0)}
          </li>
        ))}
      </ul>
    </Card>
  )
}

function UpcomingCard() {
  const posts = usePosts({ status: 'SCHEDULED' })
  // Liste en yeniden eskiye gelir; yaklaşanlar için en yakın tarihliler öne alınır (K-61).
  const items = [...(posts.data?.items ?? [])]
    .sort((a, b) => a.scheduled_at.localeCompare(b.scheduled_at))
    .slice(0, UPCOMING)
  return (
    <Card title="Yaklaşan yayınlar" to="/paylasimlar">
      {posts.isError && <ErrorState error={posts.error} />}
      {posts.data && items.length === 0 && <p>Planlanmış yayın yok.</p>}
      <ul data-testid="dash-upcoming">
        {items.map((p) => (
          <li key={p.id}>
            <Link to={`/paylasimlar/${p.id}`}>{formatDateTime(p.scheduled_at)}</Link> —{' '}
            {label(PLATFORMS, p.platform)} {p.account_handle}
          </li>
        ))}
      </ul>
    </Card>
  )
}

function ProjectsCard() {
  const projects = useProjects({})
  const items = (projects.data?.items ?? []).slice(0, RECENT)
  return (
    <Card title="Projeler" to="/videolar">
      {projects.isError && <ErrorState error={projects.error} />}
      {projects.data && (
        <p>
          Toplam {projects.data.total} proje. <Link to="/videolar/yeni">Yeni proje</Link>
        </p>
      )}
      <ul data-testid="dash-projects">
        {items.map((p) => (
          <li key={p.id}>
            <Link to={`/videolar/${p.id}`}>{p.script_title ?? p.topic}</Link> —{' '}
            {STATUS_LABELS[p.status]}
          </li>
        ))}
      </ul>
    </Card>
  )
}

function SeriesCard() {
  const series = useSeriesList()
  return (
    <Card title="Seriler" to="/otomatik-planlar">
      {series.isError && <ErrorState error={series.error} />}
      {series.data?.length === 0 && (
        <p>
          Henüz seri yok. <Link to="/otomatik-planlar/yeni">Seri oluştur</Link>
        </p>
      )}
      <ul data-testid="dash-series">
        {series.data?.map((s) => (
          <li key={s.id}>
            <Link to={`/otomatik-planlar/${s.id}`}>{s.name}</Link> —{' '}
            {SERIES_STATUS_LABELS[s.status]}
          </li>
        ))}
      </ul>
    </Card>
  )
}

function ServerStatus() {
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
    <p className="field-hint" data-testid="api-status" role="status">
      {text}
    </p>
  )
}
