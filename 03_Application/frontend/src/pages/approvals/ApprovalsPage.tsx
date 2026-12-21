import { Link } from 'react-router'
import { remainingLabel, usePendingApprovals } from '../../api/posts'
import { PLATFORMS, label } from '../../api/projects'
import { EmptyState, ErrorState, LoadingState } from '../../components/StateViews'
import { formatDateTime } from '../../lib/datetime'

/** FR-19a: onay bekleyen seri videoları ve onay için kalan süre (BR-17). */
export function ApprovalsPage() {
  const posts = usePendingApprovals()
  return (
    <section>
      <h1>Onay bekleyenler</h1>
      <p>
        Serilerin ürettiği videoları paylaşım saatinden en geç 60 dakika önce onaylayın; süresi
        dolan video paylaşılmaz ve konusu kuyruğun başına döner.
      </p>
      {posts.isPending && <LoadingState />}
      {posts.isError && <ErrorState error={posts.error} />}
      {posts.data?.items.length === 0 && <EmptyState message="Onay bekleyen video yok." />}
      {posts.data && posts.data.items.length > 0 && (
        <table className="list" aria-label="Onay bekleyen videolar">
          <thead>
            <tr>
              <th>Planlanan zaman</th>
              <th>Hesap</th>
              <th>Yayın metni</th>
              <th>Onay için kalan</th>
              <th />
            </tr>
          </thead>
          <tbody>
            {posts.data.items.map((post) => (
              <tr key={post.id} data-testid={`approval-${post.id}`}>
                <td>{formatDateTime(post.scheduled_at)}</td>
                <td>
                  {label(PLATFORMS, post.platform)} {post.account_handle}
                </td>
                <td className="truncate">{post.caption_text || '—'}</td>
                <td>{remainingLabel(post.approval_seconds_left ?? 0)}</td>
                <td>
                  <Link to={`/paylasimlar/kontrol/${post.id}`}>İncele</Link>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </section>
  )
}
