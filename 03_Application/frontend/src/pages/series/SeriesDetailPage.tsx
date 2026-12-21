import { useState } from 'react'
import { Link, useParams } from 'react-router'
import { ApiError } from '../../api/client'
import { label, LANGUAGES, PLATFORMS, VISUAL_STYLES, VOICES } from '../../api/projects'
import {
  APPROVAL_MODES,
  daysLabel,
  PAUSE_REASON_LABELS,
  SERIES_STATUS_LABELS,
  useSeries,
  useSeriesAction,
  type Series,
} from '../../api/series'
import { ConfirmDialog } from '../../components/ConfirmDialog'
import { ErrorState, LoadingState } from '../../components/StateViews'
import { RunHistory } from './RunHistory'
import { RunNextPanel } from './RunNextPanel'
import { TopicQueue } from './TopicQueue'

/** FR-16b/d/e + FR-17: seri özeti, durum işlemleri ve konu kuyruğu. */
export function SeriesDetailPage() {
  const id = Number(useParams().id)
  const series = useSeries(id)
  const action = useSeriesAction(id)
  if (series.isPending) return <LoadingState />
  if (series.isError) return <ErrorState error={series.error} />
  return (
    <section>
      <p>
        <Link to="/otomatik-planlar">← Seriler</Link>
      </p>
      <SeriesSummary series={series.data} action={action} />
      {series.data.status === 'ACTIVE' && <RunNextPanel seriesId={id} />}
      {/* Kuyruk değişince eski aktifleştirme hatası (ör. QUEUE_EMPTY) kaldırılır. */}
      <TopicQueue
        seriesId={id}
        stopped={series.data.status === 'STOPPED'}
        onChange={() => action.reset()}
      />
      <RunHistory seriesId={id} />
    </section>
  )
}

function SeriesSummary({
  series,
  action,
}: {
  series: Series
  action: ReturnType<typeof useSeriesAction>
}) {
  const [confirmStop, setConfirmStop] = useState(false)
  const error = action.error instanceof ApiError ? action.error : null
  const run = (a: 'activate' | 'pause' | 'stop') =>
    action.mutate(a, { onSettled: () => setConfirmStop(false) })

  return (
    <>
      <div className="page-head">
        <h1>{series.name}</h1>
        <span className={`badge badge-series-${series.status.toLowerCase()}`}>
          {SERIES_STATUS_LABELS[series.status]}
        </span>
      </div>
      {series.pause_reason && (
        <p className="state state-error" role="status">
          Sistem tarafından duraklatıldı: {PAUSE_REASON_LABELS[series.pause_reason]}. Sorunu giderip
          seriyi yeniden aktifleştirebilirsiniz.
        </p>
      )}
      <dl className="summary">
        <dt>İçerik başlığı</dt>
        <dd>{series.pillar}</dd>
        <dt>Hesap</dt>
        <dd>
          {series.platform
            ? `${label(PLATFORMS, series.platform)} — ${series.account_handle}`
            : 'Hesap kaldırıldı'}
        </dd>
        <dt>Takvim</dt>
        <dd>
          {daysLabel(series.days)} · {series.time}
        </dd>
        <dt>Video</dt>
        <dd>
          {label(LANGUAGES, series.language)}, {label(VOICES, series.voice)},{' '}
          {label(VISUAL_STYLES, series.visual_style)}, {series.target_duration} sn
        </dd>
        <dt>Onay modu</dt>
        <dd>{label(APPROVAL_MODES, series.approval_mode)}</dd>
      </dl>
      {series.status !== 'STOPPED' && (
        <div className="actions">
          {series.status === 'PAUSED' && (
            <>
              <button type="button" disabled={action.isPending} onClick={() => run('activate')}>
                Aktifleştir
              </button>
              <Link className="button-link secondary" to={`/otomatik-planlar/${series.id}/duzenle`}>
                Ayarları düzenle
              </Link>
            </>
          )}
          {series.status === 'ACTIVE' && (
            <button
              type="button"
              className="secondary"
              disabled={action.isPending}
              onClick={() => run('pause')}
            >
              Duraklat
            </button>
          )}
          <button
            type="button"
            className="danger"
            disabled={action.isPending}
            onClick={() => setConfirmStop(true)}
          >
            Durdur
          </button>
        </div>
      )}
      {series.status === 'ACTIVE' && (
        <p className="field-hint">Ayarları değiştirmek için önce seriyi duraklatın.</p>
      )}
      {error && <ErrorState error={error} />}
      {confirmStop && (
        <ConfirmDialog
          title="Seri durdurulsun mu?"
          confirmLabel="Seriyi durdur"
          busy={action.isPending}
          onConfirm={() => run('stop')}
          onCancel={() => setConfirmStop(false)}
        >
          Durdurulan seri yeniden başlatılamaz; yeni video üretilmez ve onay bekleyen ya da
          planlanmış yayınları iptal edilir.
        </ConfirmDialog>
      )}
    </>
  )
}
