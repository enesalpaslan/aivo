import { useEffect, useState } from 'react'
import { useQueryClient } from '@tanstack/react-query'
import {
  formatUsd,
  QUOTA_KEY,
  RENDER_ERRORS,
  RENDER_STEPS,
  useCostEstimate,
  useQuota,
  useStartRender,
  useVideoUrl,
  type CostEstimate,
  type Project,
} from '../../api/projects'
import { useSystemInfo } from '../../api/system'
import { ErrorState, LoadingState } from '../../components/StateViews'
import { Button, Card, StatusPill } from '../../ui'

const CAN_RENDER = ['SCRIPT_READY', 'RENDER_FAILED']

// UI_GLOSSARY §1/8: süreler "30 saniye"; tam olmayan süre tek ondalıkla ("23,6 saniye").
const seconds = (value: number) =>
  `${value.toLocaleString('tr-TR', { maximumFractionDigits: 1 })} saniye`

/** FR-08: videoyu oluşturma, kota (BR-03), durum takibi, oynatıcı ve hata nedeni. */
export function RenderPanel({ project }: { project: Project }) {
  const quota = useQuota()
  const system = useSystemInfo()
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
  // Maliyet tahmini metin her değiştiğinde yeniden alınır; alınamazsa kart gösterilmez.
  const cost = useCostEstimate(project.id, canRender, project.updated_at)
  const overLimit = cost.data !== undefined && !cost.data.within_limit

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
      {project.status === 'RENDERING' && (
        <RenderProgress
          since={project.updated_at}
          percent={project.render_progress ?? null}
          step={project.render_step ? RENDER_STEPS[project.render_step] : null}
        />
      )}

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
          {cost.data && <CostCard cost={cost.data} />}
          <div className="actions">
            <Button
              icon="video"
              loading={start.isPending}
              disabled={full || overLimit}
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
                {project.render_cost_usd != null && (
                  <span>
                    Maliyet: {formatUsd(project.render_cost_usd)}
                    {system.data?.mode === 'DENEME' && ' · Deneme modu'}
                  </span>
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

/** Video hazırlanırken: ilerleme yüzdesi ve adım (FR-20(e)); yüzde yoksa belirsiz çubuk. */
function RenderProgress({
  since,
  percent,
  step,
}: {
  since: string
  percent: number | null
  step: string | null
}) {
  const [now, setNow] = useState(() => Date.now())
  useEffect(() => {
    const timer = setInterval(() => setNow(Date.now()), 1000)
    return () => clearInterval(timer)
  }, [])
  const elapsed = Math.floor((now - Date.parse(since)) / 1000)
  const showElapsed = elapsed >= 0 && elapsed < 15 * 60
  const clock = `${Math.floor(elapsed / 60)}:${String(elapsed % 60).padStart(2, '0')}`
  const known = percent !== null
  return (
    <div className="render-progress" role="status">
      <div
        className={known ? 'meter' : 'meter meter-indeterminate'}
        role={known ? 'progressbar' : undefined}
        aria-label={known ? 'Video hazırlığı' : undefined}
        aria-valuenow={known ? percent : undefined}
        aria-valuemin={known ? 0 : undefined}
        aria-valuemax={known ? 100 : undefined}
        aria-hidden={known ? undefined : true}
      >
        <span style={known ? { width: `${percent}%` } : undefined} />
      </div>
      <p>
        <strong>{step ? `${step}…` : 'Video hazırlanıyor…'}</strong>
        {known ? ` %${percent}` : ''} · Genellikle 1–3 dakika sürer.
      </p>
      {showElapsed && <p className="field-hint">Geçen süre: {clock}</p>}
    </div>
  )
}

/** FR-21(a)(e): tahmini maliyet ve kalemleri; DENEME modunda 0 ve "Deneme modu" etiketi. */
function CostCard({ cost }: { cost: CostEstimate }) {
  const parts = [
    `${cost.images} sahne görseli`,
    cost.clip_seconds > 0 ? `${cost.clip_seconds} saniyelik açılış klibi` : null,
    `${cost.speech_chars.toLocaleString('tr-TR')} karakter seslendirme`,
  ].filter(Boolean)
  return (
    <div className={`cost-card${cost.within_limit ? '' : ' cost-card-over'}`} data-testid="cost">
      <div className="cost-card-head">
        <span>Tahmini maliyet</span>
        <strong>{formatUsd(cost.estimate_usd)}</strong>
        {cost.trial && <StatusPill tone="neutral">Deneme modu</StatusPill>}
      </div>
      <p className="field-hint">{parts.join(' · ')}</p>
      {!cost.within_limit && (
        <p className="state state-error" role="alert">
          Bu video, video başına {formatUsd(cost.limit_usd)} sınırını aşıyor. Sahne sayısını azaltıp
          metni kısaltırsan oluşturabilirsin.
        </p>
      )}
    </div>
  )
}
