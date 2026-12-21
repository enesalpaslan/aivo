import { useState } from 'react'
import { useParams } from 'react-router'
import { ApiError } from '../../api/client'
import { label, LANGUAGES, PLATFORMS, VISUAL_STYLES, VOICES } from '../../api/projects'
import {
  APPROVAL_MODES,
  PAUSE_REASON_FIX,
  PAUSE_REASON_LABELS,
  scheduleSentence,
  SERIES_STATUS_LABELS,
  useSeries,
  useSeriesAction,
  useTopics,
  type Series,
  type SeriesAction,
} from '../../api/series'
import { ConfirmDialog } from '../../components/ConfirmDialog'
import { ErrorState, LoadingState, PageLoadError } from '../../components/StateViews'
import {
  dayMonth,
  formatTime,
  istanbulDay,
  nextProducedSlot,
  weekdayName,
} from '../../lib/calendar'
import { SERIES_TONE } from '../../lib/statusTone'
import { Button, ButtonLink, Card, Icon, PageHeader, StatusPill } from '../../ui'
import { RunHistory } from './RunHistory'
import { RunNextPanel } from './RunNextPanel'
import { TopicQueue } from './TopicQueue'

/** FR-16b/d/e + FR-17 + FR-18e: plan özeti, durum işlemleri, sıradaki konular ve geçmiş. */
export function SeriesDetailPage() {
  const id = Number(useParams().id)
  const series = useSeries(id)
  const action = useSeriesAction(id)
  if (series.isPending) return <LoadingState />
  if (series.isError)
    return (
      <PageLoadError
        error={series.error}
        backTo="/otomatik-planlar"
        backLabel="Otomatik planlara dön"
      />
    )
  const s = series.data
  return (
    <section>
      <PlanHeader series={s} action={action} />
      <PlanStatus series={s} />
      {action.error instanceof ApiError && <ErrorState error={action.error} />}
      <div className="plan-layout">
        <div className="plan-main">
          {/* Kuyruk değişince eski başlatma hatası (ör. QUEUE_EMPTY) kaldırılır. */}
          <TopicQueue
            seriesId={id}
            stopped={s.status === 'STOPPED'}
            onChange={() => action.reset()}
          />
          <RunHistory seriesId={id} />
        </div>
        <aside className="plan-side">
          <PlanSettings series={s} />
          {s.status === 'ACTIVE' && <RunNextPanel seriesId={id} />}
        </aside>
      </div>
    </section>
  )
}

function PlanHeader({
  series,
  action,
}: {
  series: Series
  action: ReturnType<typeof useSeriesAction>
}) {
  const [confirmStop, setConfirmStop] = useState(false)
  const run = (a: SeriesAction) => action.mutate(a, { onSettled: () => setConfirmStop(false) })
  const busy = action.isPending
  return (
    <>
      <PageHeader
        title={series.name}
        back={{ to: '/otomatik-planlar', label: 'Otomatik planlar' }}
        status={
          <span data-testid="status">
            <StatusPill tone={SERIES_TONE[series.status]}>
              {SERIES_STATUS_LABELS[series.status]}
            </StatusPill>
          </span>
        }
        description={series.pillar}
        actions={
          series.status !== 'STOPPED' && (
            <>
              {series.status === 'PAUSED' && (
                <>
                  <Button icon="check" disabled={busy} onClick={() => run('activate')}>
                    Başlat
                  </Button>
                  <ButtonLink variant="secondary" to={`/otomatik-planlar/${series.id}/duzenle`}>
                    Ayarları düzenle
                  </ButtonLink>
                </>
              )}
              {series.status === 'ACTIVE' && (
                <Button variant="secondary" disabled={busy} onClick={() => run('pause')}>
                  Beklet
                </Button>
              )}
              <Button
                variant="ghost"
                className="btn-danger-text"
                disabled={busy}
                onClick={() => setConfirmStop(true)}
              >
                Sonlandır
              </Button>
            </>
          )
        }
      />
      {confirmStop && (
        <ConfirmDialog
          title="Plan sonlandırılsın mı?"
          confirmLabel="Planı sonlandır"
          busy={busy}
          onConfirm={() => run('stop')}
          onCancel={() => setConfirmStop(false)}
        >
          Sonlandırılan plan yeniden başlatılamaz. Yeni video üretilmez; kontrolünü bekleyen ve
          zamanlanmış paylaşımları iptal edilir.
        </ConfirmDialog>
      )}
    </>
  )
}

/** "Perşembe 14 Ocak 18:00" (İstanbul). */
function whenText(at: Date): string {
  const day = istanbulDay(at)
  return `${weekdayName(day)} ${dayMonth(day)} ${formatTime(at.toISOString())}`
}

/** Planın şu an ne yaptığını ve kullanıcının sıradaki işini tek kutuda söyler. */
function PlanStatus({ series }: { series: Series }) {
  const topics = useTopics(series.id)
  // Şimdiki an sayfa açılışında bir kez okunur (render saf kalsın).
  const [now] = useState(() => new Date())
  const queued = topics.data?.filter((t) => t.status === 'QUEUED').length
  let title: string
  let text: string
  let link: { to: string; label: string } | undefined
  if (series.status === 'STOPPED') {
    title = 'Bu plan sonlandırıldı'
    text = 'Yeni video üretilmez. Önceki üretimleri aşağıdaki geçmişte görebilirsin.'
  } else if (series.pause_reason) {
    title = `Plan durdu: ${PAUSE_REASON_LABELS[series.pause_reason]}`
    text = PAUSE_REASON_FIX[series.pause_reason]
    if (series.pause_reason === 'ACCOUNT_NOT_AVAILABLE') {
      link = { to: '/hesaplar', label: 'Bağlı hesaplar' }
    }
  } else if (series.status === 'PAUSED') {
    title = 'Plan beklemede'
    text =
      queued === 0
        ? 'Başlatmak için önce sıradaki konulara en az bir konu ekle (kendin yaz veya “Konu öner”).'
        : 'Video üretilmiyor. Hazır olduğunda “Başlat”a bas.'
  } else {
    const next = nextProducedSlot(series.days, series.time, now)
    title = 'Plan çalışıyor'
    text = next
      ? `Sıradaki video ${whenText(next.production)} hazırlanır, ${whenText(next.slot)} paylaşılır.`
      : 'Sıradaki video, paylaşım zamanından bir gün önce hazırlanır.'
    if (series.approval_mode === 'MANUAL_APPROVAL') {
      text +=
        ' Hazır olunca Kontrol bekleyenler’de görürsün; paylaşımdan en geç 60 dakika önce onayla.'
      link = { to: '/paylasimlar/kontrol', label: 'Kontrol bekleyenler' }
    }
    if (queued === 0) text += ' Sırada konu kalmadı; konu eklemezsen plan duracak.'
  }
  const warn = !!series.pause_reason || (series.status === 'ACTIVE' && queued === 0)
  return (
    <section
      className={`next-action${warn ? ' next-action-warning' : ''}`}
      aria-label="Planın durumu"
    >
      <span className="next-action-icon" aria-hidden="true">
        <Icon name={warn ? 'info' : 'repeat'} />
      </span>
      <div>
        <h2 className="next-action-title">{title}</h2>
        <p className="next-action-text">{text}</p>
        {link && (
          <ButtonLink to={link.to} variant="secondary" size="sm" className="next-action-jump">
            {link.label}
          </ButtonLink>
        )}
      </div>
    </section>
  )
}

function PlanSettings({ series }: { series: Series }) {
  return (
    <Card title="Plan ayarları">
      <dl className="facts facts-stacked">
        <dt>Paylaşım</dt>
        <dd>{scheduleSentence(series.days, series.time)}</dd>
        <dt>Hesap</dt>
        <dd>
          {series.platform
            ? `${label(PLATFORMS, series.platform)} ${series.account_handle ?? ''}`
            : 'Hesap kaldırıldı'}
        </dd>
        <dt>Video</dt>
        <dd>
          {label(LANGUAGES, series.language)} · {label(VOICES, series.voice)} ·{' '}
          {label(VISUAL_STYLES, series.visual_style)} · {series.target_duration} sn
        </dd>
        <dt>Paylaşmadan önce</dt>
        <dd>{label(APPROVAL_MODES, series.approval_mode)}</dd>
      </dl>
      {series.status === 'ACTIVE' && (
        <p className="field-hint">Ayarları değiştirmek için önce planı beklet.</p>
      )}
    </Card>
  )
}
