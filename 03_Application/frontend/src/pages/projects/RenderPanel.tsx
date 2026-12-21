import { useEffect, useState } from 'react'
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
import { Button, Card } from '../../ui'

const CAN_RENDER = ['SCRIPT_READY', 'RENDER_FAILED']

// UI_GLOSSARY §1/8: süreler "30 saniye"; tam olmayan süre tek ondalıkla ("23,6 saniye").
const seconds = (value: number) =>
  `${value.toLocaleString('tr-TR', { maximumFractionDigits: 1 })} saniye`

/** FR-08: videoyu oluşturma, kota (BR-03), durum takibi, oynatıcı ve hata nedeni. */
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
    <Card
      title="Video"
      className="render-panel"
      actions={
        quota.data && (
          <span className="field-hint" data-testid="quota">
            Bu ay {Math.max(0, quota.data.limit - quota.data.used)} video hakkın kaldı
          </span>
        )
      }
    >
      {project.status === 'RENDERING' && <RenderProgress since={project.updated_at} />}

      {project.status === 'RENDER_FAILED' && (
        <p className="state state-error" role="alert">
          Video oluşturulamadı:{' '}
          {RENDER_ERRORS[project.render_error ?? ''] ?? RENDER_ERRORS.INTERNAL_ERROR} Tekrar
          deneyebilirsin; bu deneme video hakkından düşmedi.
        </p>
      )}

      {canRender && (
        <>
          {project.status === 'SCRIPT_READY' && (
            <p className="card-description">
              Metin, seçtiğin ses ve görüntü tarzıyla dikey (9:16) bir videoya dönüştürülür. Bu
              işlem bir video hakkı kullanır.
            </p>
          )}
          <div className="actions">
            <Button
              icon="video"
              loading={start.isPending}
              disabled={full}
              onClick={() => start.mutate()}
            >
              {start.isPending
                ? 'Başlatılıyor…'
                : project.status === 'RENDER_FAILED'
                  ? 'Videoyu yeniden oluştur'
                  : 'Videoyu oluştur'}
            </Button>
          </div>
        </>
      )}
      {canRender && full && (
        <p className="state state-error">
          Bu ayki video hakkın doldu. Hakların her ayın başında yenilenir.
        </p>
      )}
      {start.isError && <ErrorState error={start.error} />}

      {rendered && (
        <>
          {video.isPending && <LoadingState label="Video yükleniyor…" />}
          {video.isError && <ErrorState error={video.error} />}
          {url && (
            <div className="player">
              <video
                className="preview"
                src={url}
                controls
                playsInline
                aria-label="Video önizleme"
              />
              <div className="player-meta">
                {project.video_duration !== null && (
                  <span>Uzunluk: {seconds(project.video_duration)}</span>
                )}
                <a
                  className="btn btn-secondary btn-sm"
                  href={url}
                  download={`aivo_video_${project.id}.mp4`}
                >
                  Videoyu indir
                </a>
              </div>
            </div>
          )}
        </>
      )}
    </Card>
  )
}

/** Video hazırlanırken: belirsiz ilerleme çubuğu, geçen süre ve tahmini süre (gerçek yüzde bilinmez). */
function RenderProgress({ since }: { since: string }) {
  const [now, setNow] = useState(() => Date.now())
  useEffect(() => {
    const timer = setInterval(() => setNow(Date.now()), 1000)
    return () => clearInterval(timer)
  }, [])
  const elapsed = Math.floor((now - Date.parse(since)) / 1000)
  const showElapsed = elapsed >= 0 && elapsed < 15 * 60
  const clock = `${Math.floor(elapsed / 60)}:${String(elapsed % 60).padStart(2, '0')}`
  return (
    <div className="render-progress" role="status">
      <div className="meter meter-indeterminate" aria-hidden="true">
        <span />
      </div>
      <p>
        <strong>Video hazırlanıyor…</strong> Genellikle 1–3 dakika sürer.
      </p>
      {showElapsed && <p className="field-hint">Geçen süre: {clock}</p>}
    </div>
  )
}
