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
import { ErrorState, LoadingState } from '../../components/StateViews'
import { formatDateTime } from '../../lib/datetime'

/** FR-19a: video, senaryo, yayın metni, planlanan zaman, kalan süre; Onayla / Reddet. */
export function ApprovalDetailPage() {
  const id = Number(useParams().id)
  const post = usePost(id)
  if (post.isPending) return <LoadingState />
  if (post.isError) return <ErrorState error={post.error} />
  return <Review post={post.data} />
}

function Review({ post }: { post: PostDetail }) {
  const decide = useDecidePost()
  const [confirmReject, setConfirmReject] = useState(false)
  const pending = post.status === 'PENDING_APPROVAL'
  const run = (decision: 'approve' | 'reject') =>
    decide.mutate({ id: post.id, decision }, { onSettled: () => setConfirmReject(false) })

  return (
    <section>
      <p>
        <Link to="/paylasimlar/kontrol">← Onay bekleyenler</Link>
      </p>
      <div className="page-head">
        <h1>Video onayı</h1>
        <span className={`badge badge-post-${post.status.toLowerCase()}`} data-testid="status">
          {POST_STATUS_LABELS[post.status]}
        </span>
      </div>
      <dl className="facts">
        <dt>Hesap</dt>
        <dd>
          {label(PLATFORMS, post.platform)} {post.account_handle}
        </dd>
        <dt>Planlanan zaman</dt>
        <dd>{formatDateTime(post.scheduled_at)}</dd>
        {pending && post.approval_deadline && (
          <>
            <dt>Onay için kalan süre</dt>
            <dd data-testid="remaining">
              {remainingLabel(post.approval_seconds_left ?? 0)} (son:{' '}
              {formatDateTime(post.approval_deadline)})
            </dd>
          </>
        )}
        <dt>Yayın metni</dt>
        <dd className="caption-text">{post.caption_text || '—'}</dd>
      </dl>
      {pending ? (
        <div className="actions">
          <button type="button" disabled={decide.isPending} onClick={() => run('approve')}>
            Onayla
          </button>
          <button
            type="button"
            className="danger"
            disabled={decide.isPending}
            onClick={() => setConfirmReject(true)}
          >
            Reddet
          </button>
        </div>
      ) : (
        <p className="state" role="status">
          Bu video artık onay beklemiyor.{' '}
          <Link to={`/paylasimlar/${post.id}`}>Yayın ayrıntısı</Link>
        </p>
      )}
      {decide.error && <ErrorState error={decide.error} />}
      <ProjectPreview projectId={post.project_id} />
      {confirmReject && (
        <ConfirmDialog
          title="Video reddedilsin mi?"
          confirmLabel="Reddet"
          busy={decide.isPending}
          onConfirm={() => run('reject')}
          onCancel={() => setConfirmReject(false)}
        >
          Reddedilen video paylaşılmaz ve konusu serinin kuyruğundan kaldırılır. Bu işlem geri
          alınamaz.
        </ConfirmDialog>
      )}
    </section>
  )
}

function ProjectPreview({ projectId }: { projectId: number }) {
  const project = useProject(projectId)
  const rendered = project.data?.status === 'RENDERED'
  const video = useVideoUrl(projectId, rendered ? (project.data?.updated_at ?? null) : null)
  if (project.isPending) return <LoadingState />
  if (project.isError) return <ErrorState error={project.error} />
  const p = project.data
  return (
    <>
      <h2>Video</h2>
      {video.isPending && rendered && <LoadingState />}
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
      <h2>Senaryo</h2>
      <p>
        <strong>{p.script_title ?? p.topic}</strong>{' '}
        <Link to={`/videolar/${p.id}`}>(projeye git)</Link>
      </p>
      <ol className="scene-list">
        {p.scenes.map((scene, i) => (
          <li key={i}>{scene.narration}</li>
        ))}
      </ol>
    </>
  )
}
