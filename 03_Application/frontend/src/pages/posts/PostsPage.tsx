import { useState } from 'react'
import { Link } from 'react-router'
import {
  POST_STATUS_LABELS,
  useCancelPost,
  usePosts,
  useReschedulePost,
  type Post,
  type PostFilters,
} from '../../api/posts'
import { PLATFORMS, label } from '../../api/projects'
import { ConfirmDialog } from '../../components/ConfirmDialog'
import { EmptyState, ErrorState, LoadingState } from '../../components/StateViews'
import { formatDateTime, istanbulInputToUtcIso, utcIsoToIstanbulInput } from '../../lib/datetime'
import { WINDOW_HINT } from '../projects/SchedulePostPanel'

/** FR-13a, FR-11: yayın listesi + filtreler; planlı yayını yeniden zamanla / iptal et. */
export function PostsPage() {
  const [filters, setFilters] = useState<PostFilters>({ page: 1 })
  const posts = usePosts(filters)
  const cancel = useCancelPost()
  const [confirming, setConfirming] = useState<Post>()
  const [editing, setEditing] = useState<number>()
  const [notice, setNotice] = useState<string>()
  const set = (patch: PostFilters) => setFilters((f) => ({ ...f, ...patch, page: 1 }))
  const page = posts.data
  const pages = page ? Math.max(1, Math.ceil(page.total / page.page_size)) : 1

  return (
    <section>
      <div className="page-head">
        <h1>Yayınlar</h1>
      </div>
      <form className="filters" aria-label="Filtreler" onSubmit={(e) => e.preventDefault()}>
        <label>
          Durum
          <select
            value={filters.status ?? ''}
            onChange={(e) => set({ status: e.target.value as PostFilters['status'] })}
          >
            <option value="">Tümü</option>
            {Object.entries(POST_STATUS_LABELS).map(([value, text]) => (
              <option key={value} value={value}>
                {text}
              </option>
            ))}
          </select>
        </label>
        <label>
          Platform
          <select
            value={filters.platform ?? ''}
            onChange={(e) => set({ platform: e.target.value as PostFilters['platform'] })}
          >
            <option value="">Tümü</option>
            {PLATFORMS.map((p) => (
              <option key={p.value} value={p.value}>
                {p.label}
              </option>
            ))}
          </select>
        </label>
        <label>
          Başlangıç tarihi
          <input
            type="date"
            value={filters.scheduled_from ?? ''}
            onChange={(e) => set({ scheduled_from: e.target.value })}
          />
        </label>
        <label>
          Bitiş tarihi
          <input
            type="date"
            value={filters.scheduled_to ?? ''}
            onChange={(e) => set({ scheduled_to: e.target.value })}
          />
        </label>
      </form>
      {notice && (
        <p className="state state-success" role="status">
          {notice}
        </p>
      )}
      {cancel.isError && <ErrorState error={cancel.error} />}
      {posts.isPending && <LoadingState />}
      {posts.isError && <ErrorState error={posts.error} />}
      {page && page.items.length === 0 && (
        <EmptyState message="Bu ölçütlere uyan yayın yok. Videosu hazır bir projeden yayın planlayabilirsiniz." />
      )}
      {page && page.items.length > 0 && (
        <>
          <table className="list">
            <thead>
              <tr>
                <th>Planlanan zaman</th>
                <th>Hesap</th>
                <th>Yayın metni</th>
                <th>Durum</th>
                <th>İşlemler</th>
              </tr>
            </thead>
            <tbody>
              {page.items.map((post) => (
                <tr key={post.id} data-testid={`post-${post.id}`}>
                  <td>
                    {editing === post.id ? (
                      <RescheduleForm
                        post={post}
                        onClose={() => setEditing(undefined)}
                        onDone={(moved) => {
                          setEditing(undefined)
                          setNotice(
                            `Yayın yeni zamana taşındı: ${formatDateTime(moved.scheduled_at)}`,
                          )
                        }}
                      />
                    ) : (
                      <Link to={`/paylasimlar/${post.id}`}>
                        {formatDateTime(post.scheduled_at)}
                      </Link>
                    )}
                  </td>
                  <td>
                    {label(PLATFORMS, post.platform)} {post.account_handle}
                  </td>
                  <td>
                    <Link to={`/videolar/${post.project_id}`}>{post.caption_text || '—'}</Link>
                  </td>
                  <td>
                    <span className={`badge badge-post-${post.status.toLowerCase()}`}>
                      {POST_STATUS_LABELS[post.status]}
                    </span>
                  </td>
                  <td>
                    {post.status === 'SCHEDULED' && editing !== post.id && (
                      <div className="actions">
                        <button
                          type="button"
                          className="secondary"
                          onClick={() => {
                            setNotice(undefined)
                            setEditing(post.id)
                          }}
                        >
                          Yeniden zamanla
                        </button>
                        <button
                          type="button"
                          className="danger"
                          onClick={() => {
                            setNotice(undefined)
                            cancel.reset()
                            setConfirming(post)
                          }}
                        >
                          İptal et
                        </button>
                      </div>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
          <nav className="pager" aria-label="Sayfalar">
            <button
              type="button"
              disabled={page.page <= 1}
              onClick={() => setFilters((f) => ({ ...f, page: page.page - 1 }))}
            >
              Önceki
            </button>
            <span>
              Sayfa {page.page} / {pages} ({page.total} yayın)
            </span>
            <button
              type="button"
              disabled={page.page >= pages}
              onClick={() => setFilters((f) => ({ ...f, page: page.page + 1 }))}
            >
              Sonraki
            </button>
          </nav>
        </>
      )}
      {confirming && (
        <ConfirmDialog
          title="Yayın iptal edilsin mi?"
          confirmLabel="Yayını iptal et"
          busy={cancel.isPending}
          onCancel={() => setConfirming(undefined)}
          onConfirm={() =>
            cancel.mutate(confirming.id, {
              onSuccess: () => setNotice('Yayın iptal edildi.'),
              onSettled: () => setConfirming(undefined),
            })
          }
        >
          {label(PLATFORMS, confirming.platform)} {confirming.account_handle},{' '}
          {formatDateTime(confirming.scheduled_at)} yayını yayınlanmayacak. Bu işlem geri alınamaz.
        </ConfirmDialog>
      )}
    </section>
  )
}

function RescheduleForm({
  post,
  onClose,
  onDone,
}: {
  post: Post
  onClose: () => void
  onDone: (post: Post) => void
}) {
  const move = useReschedulePost()
  const [when, setWhen] = useState(utcIsoToIstanbulInput(post.scheduled_at))
  return (
    <form
      aria-label="Yeniden zamanla"
      onSubmit={(e) => {
        e.preventDefault()
        move.mutate(
          { id: post.id, scheduled_at: istanbulInputToUtcIso(when) },
          { onSuccess: onDone },
        )
      }}
    >
      <label>
        Yeni zaman
        <input
          type="datetime-local"
          step={60}
          value={when}
          onChange={(e) => {
            setWhen(e.target.value)
            move.reset()
          }}
        />
      </label>
      <span className="field-hint">{WINDOW_HINT}</span>
      {move.isError && <ErrorState error={move.error} />}
      <div className="actions">
        <button type="submit" disabled={move.isPending}>
          Kaydet
        </button>
        <button type="button" className="secondary" onClick={onClose}>
          Vazgeç
        </button>
      </div>
    </form>
  )
}
