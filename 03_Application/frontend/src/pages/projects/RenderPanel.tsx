import { useEffect } from 'react'
import { useQueryClient } from '@tanstack/react-query'
import {
  QUOTA_KEY,
  RENDER_ERRORS,
  useQuota,
  useStartRender,
  useVideoUrl,
  type Project,
} from '../../api/projects'
import { ErrorState, LoadingState } from '../../components/StateViews'

const CAN_RENDER = ['SCRIPT_READY', 'RENDER_FAILED']

const seconds = (value: number) =>
  `${value.toLocaleString('tr-TR', { minimumFractionDigits: 1 })} sn`

/** FR-08: video oluşturma, kota (BR-03), durum takibi, oynatıcı ve hata nedeni. */
export function RenderPanel({ project }: { project: Project }) {
  const quota = useQuota()
  const start = useStartRender(project.id)
  const queryClient = useQueryClient()
  const rendered = project.status === 'RENDERED'
  const video = useVideoUrl(project.id, rendered ? project.updated_at : null)

  // Render bitince (başarılı/başarısız) kota sayacı değişebilir.
  useEffect(() => {
    void queryClient.invalidateQueries({ queryKey: QUOTA_KEY })
  }, [project.status, queryClient])

  // Nesne URL'si artık kullanılmayınca belleği bırak.
  const url = video.data
  useEffect(() => () => (url ? URL.revokeObjectURL(url) : undefined), [url])

  const full = quota.data !== undefined && quota.data.used >= quota.data.limit
  const canRender = CAN_RENDER.includes(project.status)

  return (
    <div className="panel render-panel">
      <h2>Video</h2>
      {quota.data && (
        <p className="field-hint" data-testid="quota">
          Bu ayki video kotası: {quota.data.used}/{quota.data.limit}
        </p>
      )}

      {project.status === 'RENDERING' && (
        <p className="state state-loading" role="status">
          Video hazırlanıyor… Bu işlem birkaç dakika sürebilir; sayfa kendiliğinden güncellenir.
        </p>
      )}

      {project.status === 'RENDER_FAILED' && (
        <p className="state state-error" role="alert">
          Video üretilemedi:{' '}
          {RENDER_ERRORS[project.render_error ?? ''] ?? RENDER_ERRORS.INTERNAL_ERROR}
        </p>
      )}

      {canRender && (
        <div className="actions">
          <button type="button" disabled={start.isPending || full} onClick={() => start.mutate()}>
            {start.isPending
              ? 'Başlatılıyor…'
              : project.status === 'RENDER_FAILED'
                ? 'Videoyu yeniden oluştur'
                : 'Videoyu oluştur'}
          </button>
        </div>
      )}
      {canRender && full && (
        <p className="state state-error">Bu ayki video üretim kotanız doldu.</p>
      )}
      {start.isError && <ErrorState error={start.error} />}

      {rendered && (
        <>
          {project.video_duration !== null && <p>Süre: {seconds(project.video_duration)}</p>}
          {video.isPending && <LoadingState />}
          {video.isError && <ErrorState error={video.error} />}
          {url && (
            <>
              <video
                className="preview"
                src={url}
                controls
                playsInline
                aria-label="Video önizleme"
              />
              <p>
                <a href={url} download={`aivo_proje_${project.id}.mp4`}>
                  Videoyu indir
                </a>
              </p>
            </>
          )}
        </>
      )}
    </div>
  )
}
