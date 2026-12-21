import { Link, useParams } from 'react-router'
import {
  ATTEMPT_ERROR_LABELS,
  ATTEMPT_RESULT_LABELS,
  POST_STATUS_LABELS,
  usePost,
  type PostDetail,
} from '../../api/posts'
import { PLATFORMS, label } from '../../api/projects'
import { EmptyState, ErrorState, LoadingState } from '../../components/StateViews'
import { formatDateTime } from '../../lib/datetime'

/** T10.4: yayın durumu ayrıntısı — deneme geçmişi ve yayınlandıysa platform bağlantısı. */
export function PostDetailPage() {
  const id = Number(useParams().id)
  const post = usePost(id)
  if (post.isPending) return <LoadingState />
  if (post.isError) return <ErrorState error={post.error} />
  return <Detail post={post.data} />
}

function Detail({ post }: { post: PostDetail }) {
  return (
    <section>
      <p>
        <Link to="/paylasimlar">← Yayınlar</Link>
      </p>
      <div className="page-head">
        <h1>
          Yayın: {label(PLATFORMS, post.platform)} {post.account_handle}
        </h1>
        <span className={`badge badge-post-${post.status.toLowerCase()}`} data-testid="status">
          {POST_STATUS_LABELS[post.status]}
        </span>
      </div>
      <dl className="facts">
        <dt>Planlanan zaman</dt>
        <dd>{formatDateTime(post.scheduled_at)}</dd>
        <dt>Yayın metni</dt>
        <dd>{post.caption_text || '—'}</dd>
        <dt>Proje</dt>
        <dd>
          <Link to={`/videolar/${post.project_id}`}>Projeye git</Link>
        </dd>
        <dt>Deneme sayısı</dt>
        <dd>{post.attempt_count} / 4</dd>
        {post.status === 'RETRY_WAIT' && post.next_attempt_at && (
          <>
            <dt>Sonraki deneme</dt>
            <dd data-testid="next-attempt">{formatDateTime(post.next_attempt_at)}</dd>
          </>
        )}
        {post.status === 'PUBLISHED' && post.platform_url && (
          <>
            <dt>Platformdaki gönderi</dt>
            <dd>
              <a href={post.platform_url} target="_blank" rel="noreferrer">
                {post.platform_url}
              </a>
            </dd>
          </>
        )}
      </dl>
      <h2>Deneme geçmişi</h2>
      {post.attempts.length === 0 ? (
        <EmptyState message="Henüz yükleme denemesi yapılmadı." />
      ) : (
        <table className="list" aria-label="Deneme geçmişi">
          <thead>
            <tr>
              <th>No</th>
              <th>Başlangıç</th>
              <th>Sonuç</th>
              <th>Hata</th>
            </tr>
          </thead>
          <tbody>
            {post.attempts.map((a) => (
              <tr key={a.attempt_no} data-testid={`attempt-${a.attempt_no}`}>
                <td>{a.attempt_no}</td>
                <td>{formatDateTime(a.started_at)}</td>
                <td>{a.result ? ATTEMPT_RESULT_LABELS[a.result] : 'Sürüyor'}</td>
                <td>{a.error_code ? (ATTEMPT_ERROR_LABELS[a.error_code] ?? a.error_code) : '—'}</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </section>
  )
}
