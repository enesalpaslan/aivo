import { useState } from 'react'
import { Link, useParams } from 'react-router'
import {
  POST_STATUS_LABELS,
  remainingLabel,
  useDecidePost,
  usePost,
  type PostDetail,
} from '../../api/posts'
import { PLATFORMS, label, useProject, useVideoUrl } from '../../api/projects'
import { ConfirmDialog } from '../../components/ConfirmDialog'
import { ErrorState, LoadingState, PageLoadError } from '../../components/StateViews'
import { formatDateTime } from '../../lib/datetime'
import { POST_TONE } from '../../lib/statusTone'
import { Button, Card, PageHeader, StatusPill } from '../../ui'

/** FR-19a: videoyu izle, metni ve paylaşım yazısını gör; Onayla / Paylaşma. */
export function ApprovalDetailPage() {
  const id = Number(useParams().id)
  const post = usePost(id)
  if (post.isPending) return <LoadingState />
  if (post.isError)
    return (
      <PageLoadError
        error={post.error}
        backTo="/paylasimlar/kontrol"
        backLabel="Kontrol bekleyenlere dön"
      />
    )
  return <Review post={post.data} />
}

function outcome(post: PostDetail): string {
  switch (post.status) {
    case 'SCHEDULED':
      return `Onayladın. Video ${formatDateTime(post.scheduled_at)} zamanında paylaşılacak.`
    case 'REJECTED':
      return '“Paylaşma” dedin; bu video paylaşılmayacak.'
    case 'EXPIRED':
      return 'Kontrol süresi geçti; video paylaşılmadı.'
    default:
      return 'Bu video artık kontrolünü beklemiyor.'
  }
}

function Review({ post }: { post: PostDetail }) {
  const decide = useDecidePost()
  const [confirmReject, setConfirmReject] = useState(false)
  const pending = post.status === 'PENDING_APPROVAL'
  const run = (decision: 'approve' | 'reject') =>
    decide.mutate({ id: post.id, decision }, { onSettled: () => setConfirmReject(false) })

  return (
    <section className="approval-review">
      <PageHeader
        title="Videoyu kontrol et"
        back={{ to: '/paylasimlar/kontrol', label: 'Kontrol bekleyenler' }}
        status={
          <span data-testid="status">
            <StatusPill tone={POST_TONE[post.status]}>{POST_STATUS_LABELS[post.status]}</StatusPill>
          </span>
        }
      />
      <div className="review-layout">
        <ProjectVideo projectId={post.project_id} />
        <div className="review-side">
          <Card>
            <dl className="facts">
              <dt>Hesap</dt>
              <dd>
                {label(PLATFORMS, post.platform)} {post.account_handle}
              </dd>
              <dt>Paylaşım zamanı</dt>
              <dd>{formatDateTime(post.scheduled_at)}</dd>
              {pending && post.approval_deadline && (
                <>
                  <dt>Karar için kalan</dt>
                  <dd data-testid="remaining">
                    {remainingLabel(post.approval_seconds_left ?? 0)} (en geç{' '}
                    {formatDateTime(post.approval_deadline)})
                  </dd>
                </>
              )}
              <dt>Paylaşım yazısı</dt>
              <dd className="caption-text">{post.caption_text || '—'}</dd>
            </dl>
            {pending ? (
              <div className="review-actions">
                <Button icon="check" loading={decide.isPending} onClick={() => run('approve')}>
                  Onayla
                </Button>
                <Button
                  variant="secondary"
                  disabled={decide.isPending}
                  onClick={() => setConfirmReject(true)}
                >
                  Paylaşma
                </Button>
              </div>
            ) : (
              <p className="state state-success" role="status">
                {outcome(post)} <Link to={`/paylasimlar/${post.id}`}>Paylaşım ayrıntısı</Link>
              </p>
            )}
            {decide.error && <ErrorState error={decide.error} />}
          </Card>
          <ProjectScript projectId={post.project_id} />
        </div>
      </div>
      {confirmReject && (
        <ConfirmDialog
          title="Bu video paylaşılmasın mı?"
          confirmLabel="Paylaşma"
          busy={decide.isPending}
          onConfirm={() => run('reject')}
          onCancel={() => setConfirmReject(false)}
        >
          Video paylaşılmaz ve konusu otomatik planın sırasından kaldırılır. Bu işlem geri alınamaz.
        </ConfirmDialog>
      )}
    </section>
  )
}

function ProjectVideo({ projectId }: { projectId: number }) {
  const project = useProject(projectId)
  const rendered = project.data?.status === 'RENDERED'
  const video = useVideoUrl(projectId, rendered ? (project.data?.updated_at ?? null) : null)
  return (
    <div className="review-video">
      {(project.isPending || (rendered && video.isPending)) && (
        <LoadingState label="Video yükleniyor…" />
      )}
      {project.isError && <ErrorState error={project.error} />}
      {video.isError && <ErrorState error={video.error} />}
      {video.data && (
        <video
          className="preview"
          src={video.data}
          controls
          playsInline
          aria-label="Video önizleme"
        />
      )}
    </div>
  )
}

function ProjectScript({ projectId }: { projectId: number }) {
  const project = useProject(projectId)
  if (!project.data) return null
  const p = project.data
  return (
    <Card
      title="Video metni"
      actions={
        <Link to={`/videolar/${p.id}`} className="btn btn-ghost btn-sm">
          Videoyu aç
        </Link>
      }
    >
      <p className="review-title">{p.script_title ?? p.topic}</p>
      <ol className="scene-list">
        {p.scenes.map((scene, i) => (
          <li key={i}>{scene.narration}</li>
        ))}
      </ol>
    </Card>
  )
}
