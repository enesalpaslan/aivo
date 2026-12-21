import { Link } from 'react-router'
import { remainingLabel, usePendingApprovals } from '../../api/posts'
import { PLATFORMS, label } from '../../api/projects'
import { EmptyState, ErrorState, LoadingState } from '../../components/StateViews'
import { formatDateTime } from '../../lib/datetime'
import { ButtonLink, Icon, PageHeader, StatusPill } from '../../ui'

/** Kalan süre bundan azsa kart kırmızı tonla vurgulanır. */
const URGENT_SECONDS = 2 * 60 * 60

/** FR-19a: otomatik planların ürettiği, kontrolünü bekleyen videolar ve kalan süre (BR-17). */
export function ApprovalsPage() {
  const posts = usePendingApprovals()
  return (
    <section>
      <PageHeader
        title="Kontrol bekleyenler"
        back={{ to: '/paylasimlar', label: 'Paylaşımlar' }}
        description="Otomatik planların hazırladığı videolar. Paylaşım saatinden en geç 60 dakika önce izleyip onayla; karar vermezsen video paylaşılmaz ve konusu sıranın başına döner."
      />
      {posts.isPending && <LoadingState />}
      {posts.isError && <ErrorState error={posts.error} />}
      {posts.data?.items.length === 0 && (
        <EmptyState
          title="Kontrolünü bekleyen video yok"
          message="Otomatik planın “Bana göster, ben onaylayayım” ayarındaysa yeni videolar burada görünür."
          icon="check"
          action={
            <ButtonLink to="/otomatik-planlar" variant="secondary">
              Otomatik planlarım
            </ButtonLink>
          }
        />
      )}
      {posts.data && posts.data.items.length > 0 && (
        <ul className="approval-list" aria-label="Kontrol bekleyen videolar">
          {posts.data.items.map((post) => {
            const left = post.approval_seconds_left ?? 0
            return (
              <li key={post.id} className="approval-card" data-testid={`approval-${post.id}`}>
                <div className="approval-card-head">
                  <span className="approval-account">
                    {label(PLATFORMS, post.platform)} {post.account_handle}
                  </span>
                  <StatusPill tone={left < URGENT_SECONDS ? 'danger' : 'warning'}>
                    Karar için kalan: <span>{remainingLabel(left)}</span>
                  </StatusPill>
                </div>
                <p className="approval-when">
                  <Icon name="calendar" size={16} /> {formatDateTime(post.scheduled_at)} zamanında
                  paylaşılacak
                </p>
                <p className="approval-caption">{post.caption_text || 'Paylaşım yazısı yok'}</p>
                <Link to={`/paylasimlar/kontrol/${post.id}`} className="btn btn-primary btn-sm">
                  İzle ve karar ver
                </Link>
              </li>
            )
          })}
        </ul>
      )}
    </section>
  )
}
