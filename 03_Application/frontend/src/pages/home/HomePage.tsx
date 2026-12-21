import { useQuery } from '@tanstack/react-query'
import type { ReactNode } from 'react'
import { Link } from 'react-router'
import { useBrandProfile } from '../../api/brandProfile'
import { apiFetch } from '../../api/client'
import { PLATFORMS, label, STATUS_LABELS, useProjects, useQuota } from '../../api/projects'
import { remainingLabel, usePendingApprovals, usePosts } from '../../api/posts'
import { SERIES_STATUS_LABELS, useSeriesList } from '../../api/series'
import { useSocialAccounts } from '../../api/socialAccounts'
import { ErrorState, LoadingState } from '../../components/StateViews'
import { formatDateTime } from '../../lib/datetime'
import { PROJECT_TONE, SERIES_TONE } from '../../lib/statusTone'
import { Badge, ButtonLink, Card, Icon, PageHeader, StatusPill } from '../../ui'
import { SetupGuide, type GuideStep } from './SetupGuide'

const UPCOMING = 3 // ana sayfada kartlar dengeli kalsın; tamamı Paylaşımlar takviminde
const RECENT = 4

/**
 * Ana sayfa (SRS 6.1 pano, FR-25b): ilk kurulum rehberi, video hakkı, kontrol bekleyenler,
 * yaklaşan paylaşımlar, son videolar, otomatik planlar. Marka profili yoksa yalnızca rehber
 * gösterilir (zorla yönlendirme yok; K-89).
 */
export function HomePage() {
  const profile = useBrandProfile()
  const accounts = useSocialAccounts()
  const projects = useProjects({})

  if (profile.isPending) return <LoadingState />
  if (profile.isError) return <ErrorState error={profile.error} />

  const brand = profile.data
  const hasProfile = brand !== null
  const steps: GuideStep[] = [
    {
      title: 'Markanı tanıt',
      description:
        'İşletmenin adını, müşterilerini ve nasıl konuşmak istediğini yaz. Videolar buna göre hazırlanır.',
      to: '/markam',
      action: 'Markanı tanıt',
      done: hasProfile,
    },
    {
      title: 'Hesabını bağla',
      description: 'Videolarını paylaşacağın YouTube, TikTok veya Instagram hesabını bağla.',
      to: '/hesaplar',
      action: 'Hesap bağla',
      done: (accounts.data?.length ?? 0) > 0,
    },
    {
      title: 'İlk videonu oluştur',
      description: 'Videonun konusunu yaz; metni, sesi ve görüntüleri yapay zekâ hazırlasın.',
      to: '/videolar/yeni',
      action: 'Video oluştur',
      done: (projects.data?.total ?? 0) > 0,
      blockedHint: hasProfile ? undefined : 'Önce markanı tanıtmalısın.',
    },
  ]
  // Rehber, hesap ve video sayıları gelmeden gösterilmez (yanlış "tamamlanmadı" görünmesin).
  const guideReady = accounts.isSuccess && projects.isSuccess
  const showGuide = guideReady && steps.some((s) => !s.done)

  return (
    <section>
      <PageHeader
        title={brand ? `Merhaba, ${brand.business_name}` : 'Hoş geldin'}
        description={
          hasProfile
            ? 'Bugün ne paylaşmak istersin?'
            : 'Birkaç adımda ilk videonu hazırlayıp paylaşmaya başlayalım.'
        }
        actions={
          hasProfile && (
            <ButtonLink to="/videolar/yeni" icon="plus">
              Yeni video
            </ButtonLink>
          )
        }
      />
      {showGuide && <SetupGuide steps={steps} />}
      {hasProfile && (
        <div className="dashboard">
          <QuotaCard />
          <ApprovalsCard />
          <UpcomingCard />
          <ProjectsCard />
          <SeriesCard />
        </div>
      )}
      <ServerStatus />
    </section>
  )
}

function DashCard({
  title,
  to,
  linkText,
  children,
}: {
  title: string
  to: string
  linkText: string
  children: ReactNode
}) {
  return (
    <Card
      title={title}
      actions={
        <Link to={to} className="card-link">
          {linkText}
        </Link>
      }
    >
      {children}
    </Card>
  )
}

function QuotaCard() {
  const quota = useQuota()
  const q = quota.data
  const left = q ? Math.max(q.limit - q.used, 0) : 0
  return (
    <DashCard title="Video hakkın" to="/videolar" linkText="Videolarım">
      {quota.isError && <ErrorState error={quota.error} />}
      {q && (
        <div data-testid="dash-quota">
          <p className="quota-line">
            <strong>{left}</strong> video hakkın kaldı{' '}
            <Badge tone={q.plan === 'PRO' ? 'primary' : 'neutral'}>
              {q.plan === 'PRO' ? 'Pro' : 'Ücretsiz'}
            </Badge>
          </p>
          <div
            className="meter"
            role="progressbar"
            aria-label="Bu ay kullanılan video hakkı"
            aria-valuemin={0}
            aria-valuemax={q.limit}
            aria-valuenow={q.used}
          >
            <span style={{ width: `${Math.min((q.used / q.limit) * 100, 100)}%` }} />
          </div>
          <p className="field-hint">
            Bu ay {q.limit} hakkından {q.used} tanesini kullandın. Haklar her ayın 1'inde yenilenir.
          </p>
        </div>
      )}
    </DashCard>
  )
}

function ApprovalsCard() {
  const posts = usePendingApprovals()
  const items = posts.data?.items ?? []
  return (
    <DashCard title="Kontrol bekleyenler" to="/paylasimlar/kontrol" linkText="Tümü">
      {posts.isError && <ErrorState error={posts.error} />}
      {posts.data && items.length === 0 && (
        <p className="card-empty">Kontrolünü bekleyen video yok.</p>
      )}
      <ul className="dash-list" data-testid="dash-approvals">
        {items.map((p) => (
          <li key={p.id}>
            <Link to={`/paylasimlar/kontrol/${p.id}`}>
              {formatDateTime(p.scheduled_at)} paylaşımı
            </Link>
            <span className="dash-meta">
              Karar için kalan {remainingLabel(p.approval_seconds_left ?? 0)}
            </span>
          </li>
        ))}
      </ul>
    </DashCard>
  )
}

function UpcomingCard() {
  const posts = usePosts({ status: 'SCHEDULED' })
  // Liste en yeniden eskiye gelir; yaklaşanlar için en yakın tarihliler öne alınır (K-61).
  const items = [...(posts.data?.items ?? [])]
    .sort((a, b) => a.scheduled_at.localeCompare(b.scheduled_at))
    .slice(0, UPCOMING)
  return (
    <DashCard title="Yaklaşan paylaşımlar" to="/paylasimlar" linkText="Takvim">
      {posts.isError && <ErrorState error={posts.error} />}
      {posts.data && items.length === 0 && (
        <p className="card-empty">
          Zamanlanmış paylaşım yok. Hazır bir videonu açıp paylaşım zamanı seçebilirsin.
        </p>
      )}
      <ul className="dash-list" data-testid="dash-upcoming">
        {items.map((p) => (
          <li key={p.id}>
            <Link to={`/paylasimlar/${p.id}`}>{formatDateTime(p.scheduled_at)}</Link>
            <span className="dash-meta">
              {label(PLATFORMS, p.platform)} · {p.account_handle}
            </span>
          </li>
        ))}
      </ul>
    </DashCard>
  )
}

function ProjectsCard() {
  const projects = useProjects({})
  const items = (projects.data?.items ?? []).slice(0, RECENT)
  return (
    <DashCard title="Son videolar" to="/videolar" linkText="Tümü">
      {projects.isError && <ErrorState error={projects.error} />}
      {projects.data?.total === 0 && (
        <p className="card-empty">
          Henüz videon yok. <Link to="/videolar/yeni">İlk videonu oluştur</Link>
        </p>
      )}
      <ul className="dash-list" data-testid="dash-projects">
        {items.map((p) => (
          <li key={p.id}>
            <Link to={`/videolar/${p.id}`}>{p.script_title ?? p.topic}</Link>
            <StatusPill tone={PROJECT_TONE[p.status]}>{STATUS_LABELS[p.status]}</StatusPill>
          </li>
        ))}
      </ul>
    </DashCard>
  )
}

function SeriesCard() {
  const series = useSeriesList()
  return (
    <DashCard title="Otomatik planlar" to="/otomatik-planlar" linkText="Tümü">
      {series.isError && <ErrorState error={series.error} />}
      {series.data?.length === 0 && (
        <p className="card-empty">
          Belirlediğin günlerde kendiliğinden video hazırlayan bir plan kur.{' '}
          <Link to="/otomatik-planlar/yeni">Plan oluştur</Link>
        </p>
      )}
      <ul className="dash-list" data-testid="dash-series">
        {series.data?.map((s) => (
          <li key={s.id}>
            <Link to={`/otomatik-planlar/${s.id}`}>{s.name}</Link>
            <StatusPill tone={SERIES_TONE[s.status]}>{SERIES_STATUS_LABELS[s.status]}</StatusPill>
          </li>
        ))}
      </ul>
    </DashCard>
  )
}

/** Sunucuya ulaşılamıyorsa uyarır; her şey yolundaysa hiçbir şey göstermez. */
function ServerStatus() {
  const health = useQuery({
    queryKey: ['health'],
    queryFn: () => apiFetch<{ status: string }>('/api/health'),
    retry: false,
  })
  if (health.isPending || health.data?.status === 'ok') return null
  return (
    <p className="state state-error server-status" data-testid="api-status" role="alert">
      <Icon name="info" />
      Sunucuya ulaşılamıyor. İnternet bağlantını kontrol edip sayfayı yenile.
    </p>
  )
}
