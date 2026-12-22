import { useState } from 'react'
import { Link, useParams } from 'react-router'
import {
  ATTEMPT_ERROR_LABELS,
  ATTEMPT_RESULT_LABELS,
  POST_STATUS_LABELS,
  platformVisibilityLabel,
  useCancelPost,
  usePost,
  type PostDetail,
} from '../../api/posts'
import { PLATFORMS, label } from '../../api/projects'
import { ConfirmDialog } from '../../components/ConfirmDialog'
import { ErrorState, LoadingState, PageLoadError } from '../../components/StateViews'
import { formatDateTime } from '../../lib/datetime'
import { POST_TONE } from '../../lib/statusTone'
import { Button, ButtonLink, Card, PageHeader, StatusPill } from '../../ui'
import { RescheduleForm } from './PostList'

/** BR-09: bir paylaşım için en fazla 4 deneme. */
const MAX_ATTEMPTS = 4

/** FR-12b: paylaşımın durumu sade dille, deneme geçmişi ve paylaşıldıysa gönderi bağlantısı. */
export function PostDetailPage() {
  const id = Number(useParams().id)
  const post = usePost(id)
  if (post.isPending) return <LoadingState />
  if (post.isError)
    return <PageLoadError error={post.error} backTo="/paylasimlar" backLabel="Paylaşımlara dön" />
  return <Detail post={post.data} />
}

function statusText(post: PostDetail): string {
  const when = formatDateTime(post.scheduled_at)
  switch (post.status) {
    case 'PENDING_APPROVAL':
      return 'Bu video paylaşılmadan önce senin kontrolünü bekliyor.'
    case 'SCHEDULED':
      return `${when} zamanında otomatik paylaşılacak. Bu sayfayı açık tutman gerekmez.`
    case 'RETRY_WAIT':
      return `Platform geçici bir sorun bildirdi. ${post.next_attempt_at ? formatDateTime(post.next_attempt_at) : 'Birazdan'} zamanında yeniden deneyeceğiz (en fazla ${MAX_ATTEMPTS} deneme).`
    case 'PUBLISHING':
      return 'Video şu an platforma yükleniyor.'
    case 'PUBLISHED':
      return 'Video paylaşıldı.'
    case 'FAILED':
      return 'Video paylaşılamadı. Nedeni aşağıdaki denemelerde yazıyor; sorunu giderip videoyu yeniden zamanlayabilirsin.'
    case 'CANCELLED':
      return 'Bu paylaşım iptal edildi; video paylaşılmayacak.'
    case 'REJECTED':
      return 'Kontrol sırasında “Paylaşma” dedin; video paylaşılmayacak.'
    case 'EXPIRED':
      return 'Video zamanında kontrol edilmediği için paylaşılmadı.'
  }
}

/** Kalıcı hatası hesapla ilgili olabilecek kodlar: çözüm yolu olarak hesaplar sayfası (T23.7). */
const ACCOUNT_RELATED = new Set(['ACCOUNT_NOT_AVAILABLE', 'PLATFORM_4XX'])

function failedActions(post: PostDetail) {
  const last = post.attempts.at(-1)?.error_code ?? ''
  return (
    <>
      {ACCOUNT_RELATED.has(last) && (
        <ButtonLink to="/hesaplar" variant="secondary" icon="link">
          Bağlı hesaplara git
        </ButtonLink>
      )}
      <ButtonLink to={`/videolar/${post.project_id}`}>Videoyu aç ve yeniden zamanla</ButtonLink>
    </>
  )
}

function Detail({ post }: { post: PostDetail }) {
  return (
    <section className="post-detail">
      <PageHeader
        title={`${label(PLATFORMS, post.platform)} ${post.account_handle}`}
        back={{ to: '/paylasimlar', label: 'Paylaşımlar' }}
        status={
          <span data-testid="status">
            <StatusPill tone={POST_TONE[post.status]}>{POST_STATUS_LABELS[post.status]}</StatusPill>
          </span>
        }
        description={statusText(post)}
        actions={
          post.status === 'PENDING_APPROVAL' ? (
            <ButtonLink to={`/paylasimlar/kontrol/${post.id}`}>Videoyu kontrol et</ButtonLink>
          ) : post.status === 'FAILED' ? (
            failedActions(post)
          ) : undefined
        }
      />
      <Card>
        <dl className="facts">
          <dt>Paylaşım zamanı</dt>
          <dd>{formatDateTime(post.scheduled_at)}</dd>
          <dt>Paylaşım yazısı</dt>
          <dd className="caption-text">{post.caption_text || '—'}</dd>
          <dt>Video</dt>
          <dd>
            <Link to={`/videolar/${post.project_id}`}>Videoyu aç</Link>
          </dd>
          <dt>Denemeler</dt>
          <dd>
            {post.attempt_count === 0
              ? `Henüz denenmedi (gerekirse en fazla ${MAX_ATTEMPTS} kez denenir)`
              : `${post.attempt_count} kez denendi (en fazla ${MAX_ATTEMPTS})`}
          </dd>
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
                  Gönderiyi platformda aç
                </a>
              </dd>
            </>
          )}
          {post.status === 'PUBLISHED' && platformVisibilityLabel(post.platform_visibility) && (
            <>
              <dt>Platformdaki görünürlük</dt>
              <dd data-testid="platform-visibility">
                {platformVisibilityLabel(post.platform_visibility)}
              </dd>
            </>
          )}
        </dl>
        {post.status === 'SCHEDULED' && <ManageScheduled post={post} />}
      </Card>
      <Card title="Denemeler">
        {post.attempts.length === 0 ? (
          <p className="card-description">
            Henüz paylaşma denemesi yapılmadı. Zamanı gelince otomatik denenir.
          </p>
        ) : (
          <ol className="attempts" aria-label="Denemeler">
            {post.attempts.map((a) => (
              <li key={a.attempt_no} className="attempt" data-testid={`attempt-${a.attempt_no}`}>
                <span className="attempt-no">{a.attempt_no}. deneme</span>
                <span className="attempt-time">{formatDateTime(a.started_at)}</span>
                <StatusPill
                  tone={
                    a.result === null
                      ? 'progress'
                      : a.result === 'SUCCEEDED'
                        ? 'success'
                        : a.result === 'TRANSIENT_ERROR'
                          ? 'warning'
                          : 'danger'
                  }
                >
                  {a.result ? ATTEMPT_RESULT_LABELS[a.result] : 'Sürüyor'}
                </StatusPill>
                {a.error_code && (
                  <span className="attempt-reason">
                    {ATTEMPT_ERROR_LABELS[a.error_code] ?? `Hata kodu: ${a.error_code}`}
                  </span>
                )}
              </li>
            ))}
          </ol>
        )}
      </Card>
    </section>
  )
}

/** FR-11: zamanlanmış paylaşımın zamanını değiştir veya iptal et (BR-08 sunucuda). */
function ManageScheduled({ post }: { post: PostDetail }) {
  const cancel = useCancelPost()
  const [editing, setEditing] = useState(false)
  const [confirming, setConfirming] = useState(false)
  const [notice, setNotice] = useState<string>()
  return (
    <div className="post-manage">
      {notice && (
        <p className="state state-success" role="status">
          {notice}
        </p>
      )}
      {cancel.isError && <ErrorState error={cancel.error} />}
      {editing ? (
        <RescheduleForm
          post={post}
          onClose={() => setEditing(false)}
          onDone={(moved) => {
            setEditing(false)
            setNotice(`Paylaşım yeni zamana taşındı: ${formatDateTime(moved.scheduled_at)}`)
          }}
        />
      ) : (
        <div className="actions">
          <Button
            variant="secondary"
            size="sm"
            icon="calendar"
            onClick={() => {
              setNotice(undefined)
              setEditing(true)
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
              setConfirming(true)
            }}
          >
            İptal et
          </Button>
        </div>
      )}
      {confirming && (
        <ConfirmDialog
          title="Paylaşım iptal edilsin mi?"
          confirmLabel="Paylaşımı iptal et"
          busy={cancel.isPending}
          onCancel={() => setConfirming(false)}
          onConfirm={() =>
            cancel.mutate(post.id, {
              onSuccess: () => setNotice('Paylaşım iptal edildi.'),
              onSettled: () => setConfirming(false),
            })
          }
        >
          {label(PLATFORMS, post.platform)} {post.account_handle},{' '}
          {formatDateTime(post.scheduled_at)} paylaşımı yapılmayacak. Bu işlem geri alınamaz.
        </ConfirmDialog>
      )}
    </div>
  )
}
