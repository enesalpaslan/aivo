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
import { POST_TONE } from '../../lib/statusTone'
import { Button, ButtonLink, StatusPill } from '../../ui'
import { WINDOW_HINT } from '../projects/SchedulePostPanel'

/** FR-13a, FR-11: filtreli paylaşım listesi; zamanlanmış paylaşımın zamanını değiştir / iptal et. */
export function PostList() {
  const [filters, setFilters] = useState<PostFilters>({ page: 1 })
  const posts = usePosts(filters)
  const cancel = useCancelPost()
  const [confirming, setConfirming] = useState<Post>()
  const [editing, setEditing] = useState<number>()
  const [notice, setNotice] = useState<string>()
  const set = (patch: PostFilters) => setFilters((f) => ({ ...f, ...patch, page: 1 }))
  const page = posts.data
  const pages = page ? Math.max(1, Math.ceil(page.total / page.page_size)) : 1
  const filtered = Boolean(
    filters.status || filters.platform || filters.scheduled_from || filters.scheduled_to,
  )

  return (
    <>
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
      {page &&
        page.items.length === 0 &&
        (filtered ? (
          <EmptyState
            title="Bu seçimlere uyan paylaşım yok"
            message="Filtreleri değiştirerek tekrar dene."
            icon="calendar"
            action={
              <Button variant="secondary" onClick={() => setFilters({ page: 1 })}>
                Filtreleri temizle
              </Button>
            }
          />
        ) : (
          <EmptyState
            title="Henüz paylaşımın yok"
            message="Hazır bir videonu aç ve “Paylaşımı zamanla”ya bas; paylaşımların burada görünür."
            icon="calendar"
            action={<ButtonLink to="/videolar">Videolarıma git</ButtonLink>}
          />
        ))}
      {page && page.items.length > 0 && (
        <>
          <ul className="post-list" aria-label="Paylaşımlar">
            {page.items.map((post) => (
              <li key={post.id} className="post-item" data-testid={`post-${post.id}`}>
                <div className="post-item-main">
                  <Link to={`/paylasimlar/${post.id}`} className="post-item-when">
                    {formatDateTime(post.scheduled_at)}
                  </Link>
                  <span className="post-item-account">
                    {label(PLATFORMS, post.platform)} {post.account_handle}
                  </span>
                  <Link to={`/videolar/${post.project_id}`} className="post-item-video">
                    Videoyu aç
                  </Link>
                  <StatusPill tone={POST_TONE[post.status]}>
                    {POST_STATUS_LABELS[post.status]}
                  </StatusPill>
                </div>
                <p className="post-item-caption">{post.caption_text || 'Paylaşım yazısı yok'}</p>
                {editing === post.id && (
                  <RescheduleForm
                    post={post}
                    onClose={() => setEditing(undefined)}
                    onDone={(moved) => {
                      setEditing(undefined)
                      setNotice(
                        `Paylaşım yeni zamana taşındı: ${formatDateTime(moved.scheduled_at)}`,
                      )
                    }}
                  />
                )}
                {post.status === 'SCHEDULED' && editing !== post.id && (
                  <div className="actions">
                    <Button
                      variant="secondary"
                      size="sm"
                      icon="calendar"
                      onClick={() => {
                        setNotice(undefined)
                        setEditing(post.id)
                      }}
                    >
                      Zamanı değiştir
                    </Button>
                    <Button
                      variant="ghost"
                      size="sm"
                      className="btn-danger-text"
                      onClick={() => {
                        setNotice(undefined)
                        cancel.reset()
                        setConfirming(post)
                      }}
                    >
                      İptal et
                    </Button>
                  </div>
                )}
              </li>
            ))}
          </ul>
          {pages > 1 && (
            <nav className="pager" aria-label="Sayfalar">
              <Button
                variant="secondary"
                size="sm"
                disabled={page.page <= 1}
                onClick={() => setFilters((f) => ({ ...f, page: page.page - 1 }))}
              >
                Önceki
              </Button>
              <span>
                Sayfa {page.page} / {pages} ({page.total} paylaşım)
              </span>
              <Button
                variant="secondary"
                size="sm"
                disabled={page.page >= pages}
                onClick={() => setFilters((f) => ({ ...f, page: page.page + 1 }))}
              >
                Sonraki
              </Button>
            </nav>
          )}
        </>
      )}
      {confirming && (
        <ConfirmDialog
          title="Paylaşım iptal edilsin mi?"
          confirmLabel="Paylaşımı iptal et"
          busy={cancel.isPending}
          onCancel={() => setConfirming(undefined)}
          onConfirm={() =>
            cancel.mutate(confirming.id, {
              onSuccess: () => setNotice('Paylaşım iptal edildi.'),
              onSettled: () => setConfirming(undefined),
            })
          }
        >
          {label(PLATFORMS, confirming.platform)} {confirming.account_handle},{' '}
          {formatDateTime(confirming.scheduled_at)} paylaşımı yapılmayacak. Bu işlem geri alınamaz.
        </ConfirmDialog>
      )}
    </>
  )
}

export function RescheduleForm({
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
      className="reschedule-form"
      aria-label="Zamanı değiştir"
      onSubmit={(e) => {
        e.preventDefault()
        move.mutate(
          { id: post.id, scheduled_at: istanbulInputToUtcIso(when) },
          { onSuccess: onDone },
        )
      }}
    >
      <label className="field">
        Yeni paylaşım zamanı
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
        <Button type="submit" size="sm" loading={move.isPending}>
          Kaydet
        </Button>
        <Button variant="ghost" size="sm" onClick={onClose}>
          Vazgeç
        </Button>
      </div>
    </form>
  )
}
