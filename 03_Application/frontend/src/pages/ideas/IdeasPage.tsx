import { useState } from 'react'
import { Link, useSearchParams } from 'react-router'
import { useSeriesList, type Series } from '../../api/series'
import { useSystemInfo } from '../../api/system'
import {
  isRunning,
  TREND_FAIL_LABELS,
  TREND_STATUS_LABELS,
  TREND_STEPS,
  useIdeaToSeries,
  useStartTrendScan,
  useTrendReport,
  useTrendReports,
  viewsLabel,
  type TrendIdea,
  type TrendReport,
  type TrendReportDetail,
  type TrendVideo,
} from '../../api/trends'
import { EmptyState, ErrorState, LoadingState } from '../../components/StateViews'
import { Button, ButtonLink, Card, PageHeader, StatusPill, Stepper } from '../../ui'

const dateTime = new Intl.DateTimeFormat('tr-TR', {
  day: 'numeric',
  month: 'long',
  hour: '2-digit',
  minute: '2-digit',
  timeZone: 'Europe/Istanbul',
})
const dateOnly = new Intl.DateTimeFormat('tr-TR', {
  day: 'numeric',
  month: 'long',
  timeZone: 'Europe/Istanbul',
})
const TONE = {
  QUEUED: 'progress',
  RUNNING: 'progress',
  COMPLETED: 'success',
  FAILED: 'danger',
} as const

/** FR-23, FR-24: "Fikirler" — trend taraması, popüler videolar ve markaya uyarlanmış fikirler. */
export function IdeasPage() {
  const info = useSystemInfo()
  const reports = useTrendReports()
  const start = useStartTrendScan()
  const [params, setParams] = useSearchParams()
  const list = reports.data ?? []
  const selectedId = Number(params.get('rapor')) || list[0]?.id || null
  const running = list.some((r) => isRunning(r.status))

  if (info.data && !info.data.trends) {
    return (
      <section>
        <PageHeader title="Fikirler" />
        <EmptyState
          icon="sparkles"
          title="Trend taraması şu an kullanılamıyor"
          message="Bu kurulumda YouTube bağlantısı ayarlanmamış."
        />
      </section>
    )
  }

  const scan = (
    <Button
      icon="sparkles"
      loading={start.isPending}
      disabled={running}
      onClick={() =>
        start.mutate(undefined, { onSuccess: (r) => setParams({ rapor: String(r.id) }) })
      }
    >
      {running ? 'Taranıyor…' : 'Trendleri tara'}
    </Button>
  )
  return (
    <section className="ideas-page">
      <PageHeader
        title="Fikirler"
        description="Sektöründe son 30 günde ilgi gören kısa videoları inceler, markana uygun video fikirleri çıkarır. Günde en fazla 3 tarama yapabilirsin."
        actions={list.length > 0 && scan}
      />
      {start.isError && <ErrorState error={start.error} />}
      {reports.isPending && <LoadingState />}
      {reports.isError && <ErrorState error={reports.error} />}
      {reports.data?.length === 0 && (
        <EmptyState
          icon="sparkles"
          title="Sektöründe neler tutuyor, birlikte bakalım"
          message="YouTube’daki popüler kısa videoları inceleyip neden tuttuklarını çıkarırız; sonra bunları senin işletmene uyarlarız. Tarama 1–2 dakika sürer."
          action={scan}
        />
      )}
      {list.length > 1 && (
        <ReportPicker
          list={list}
          value={selectedId}
          onChange={(id) => setParams({ rapor: String(id) })}
        />
      )}
      {selectedId !== null && <ReportView id={selectedId} />}
    </section>
  )
}

function ReportPicker({
  list,
  value,
  onChange,
}: {
  list: TrendReport[]
  value: number | null
  onChange: (id: number) => void
}) {
  return (
    <label className="field report-picker">
      <span className="field-label">Tarama</span>
      <select value={value ?? ''} onChange={(e) => onChange(Number(e.target.value))}>
        {list.map((r) => (
          <option key={r.id} value={r.id}>
            {dateTime.format(new Date(r.started_at))} · {TREND_STATUS_LABELS[r.status]}
          </option>
        ))}
      </select>
    </label>
  )
}

function ReportView({ id }: { id: number }) {
  const report = useTrendReport(id)
  if (report.isPending) return <LoadingState />
  if (report.isError) return <ErrorState error={report.error} />
  const r = report.data
  if (isRunning(r.status)) return <Progress report={r} />
  if (r.status === 'FAILED') {
    return (
      <Card className="trend-failed" aria-label="Tarama sonucu">
        <StatusPill tone="danger">{TREND_STATUS_LABELS.FAILED}</StatusPill>
        <p className="trend-failed-reason">{r.reason && TREND_FAIL_LABELS[r.reason]}</p>
        <p className="muted">
          Biraz sonra yeniden tarayabilirsin; tamamlanamayan taramalar günlük hakkından düşmez.
        </p>
      </Card>
    )
  }
  return <Results report={r} />
}

function Progress({ report }: { report: TrendReport }) {
  const current = Math.max(
    0,
    TREND_STEPS.findIndex((s) => s.value === report.step),
  )
  return (
    <Card
      title="Trendler taranıyor"
      description="Bu sayfadan ayrılabilirsin; bitince bildirim göndeririz."
    >
      <Stepper
        steps={TREND_STEPS.map((s, i) => ({ label: s.label, done: i < current }))}
        current={current}
      />
      {report.queries.length > 0 && (
        <p className="muted trend-queries">Aranan konular: {report.queries.join(', ')}</p>
      )}
    </Card>
  )
}

function Results({ report }: { report: TrendReportDetail }) {
  const info = useSystemInfo()
  const series = useSeriesList()
  const demo = info.data?.mode === 'DENEME'
  const byId = new Map(report.videos.map((v) => [v.id, v]))
  return (
    <>
      <h2 className="section-title">
        Video fikirlerin <StatusPill tone={TONE.COMPLETED}>{report.ideas.length} fikir</StatusPill>
      </h2>
      <ul className="idea-list">
        {report.ideas.map((idea) => (
          <IdeaCard
            key={idea.id}
            idea={idea}
            reportId={report.id}
            sources={idea.source_video_ids.flatMap((v) => byId.get(v) ?? [])}
            series={series.data ?? []}
          />
        ))}
      </ul>
      <h2 className="section-title">Bu fikirlerin ilham aldığı popüler videolar</h2>
      <ul className="trend-video-grid">
        {report.videos.map((v) => (
          <VideoCard key={v.id} video={v} demo={demo} />
        ))}
      </ul>
    </>
  )
}

function IdeaCard({
  idea,
  reportId,
  sources,
  series,
}: {
  idea: TrendIdea
  reportId: number
  sources: TrendVideo[]
  series: Series[]
}) {
  const [picking, setPicking] = useState(false)
  const [added, setAdded] = useState<string | null>(null)
  const names = new Map(series.map((s) => [s.id, s.name]))
  return (
    <li className="idea-card" data-testid={`idea-${idea.id}`}>
      <h3 className="idea-title">{idea.title}</h3>
      <p className="idea-hook">
        <span className="idea-label">Açılış cümlesi</span> “{idea.hook}”
      </p>
      <ol className="idea-outline">
        {idea.outline.map((step) => (
          <li key={step}>{step}</li>
        ))}
      </ol>
      {sources.length > 0 && (
        <p className="idea-sources">
          <span className="idea-label">İlham aldığı videolar</span>{' '}
          {sources.map((v, i) => (
            <span key={v.id}>
              {i > 0 && ', '}
              <a href={v.url} target="_blank" rel="noopener noreferrer">
                {v.title}
              </a>
            </span>
          ))}
        </p>
      )}
      {idea.use_count > 0 && (
        <p className="idea-usage">
          {idea.use_count} kez kullanıldı
          {idea.project_ids.map((pid, i) => (
            <Link key={pid} to={`/videolar/${pid}`}>
              Video {i + 1}
            </Link>
          ))}
          {idea.topics.map((t) => (
            <Link key={t.topic_id} to={`/otomatik-planlar/${t.series_id}`}>
              {names.get(t.series_id) ?? 'Otomatik plan'}
            </Link>
          ))}
        </p>
      )}
      {added && (
        <p className="idea-added" role="status">
          {added}
        </p>
      )}
      {picking ? (
        <SeriesPicker
          ideaId={idea.id}
          series={series}
          onDone={(name) => {
            setPicking(false)
            setAdded(`“${name}” planının sırasına eklendi.`)
          }}
          onCancel={() => setPicking(false)}
        />
      ) : (
        <div className="idea-actions">
          <ButtonLink
            to={`/videolar/yeni?fikir=${idea.id}&rapor=${reportId}`}
            icon="video"
            size="sm"
          >
            Bu fikirle video oluştur
          </ButtonLink>
          <Button
            variant="secondary"
            icon="repeat"
            size="sm"
            onClick={() => {
              setAdded(null)
              setPicking(true)
            }}
          >
            Otomatik plana ekle
          </Button>
        </div>
      )}
    </li>
  )
}

function SeriesPicker({
  ideaId,
  series,
  onDone,
  onCancel,
}: {
  ideaId: number
  series: Series[]
  onDone: (name: string) => void
  onCancel: () => void
}) {
  const open = series.filter((s) => s.status !== 'STOPPED')
  const [value, setValue] = useState(open[0]?.id ?? 0)
  const add = useIdeaToSeries(ideaId)
  if (open.length === 0) {
    return (
      <div className="idea-picker">
        <p className="muted">Henüz otomatik planın yok.</p>
        <div className="idea-actions">
          <ButtonLink to="/otomatik-planlar/yeni" size="sm" icon="plus">
            Plan kur
          </ButtonLink>
          <Button variant="ghost" size="sm" onClick={onCancel}>
            Vazgeç
          </Button>
        </div>
      </div>
    )
  }
  return (
    <div className="idea-picker">
      <label className="field">
        <span className="field-label">Hangi plana?</span>
        <select value={value} onChange={(e) => setValue(Number(e.target.value))}>
          {open.map((s) => (
            <option key={s.id} value={s.id}>
              {s.name}
            </option>
          ))}
        </select>
      </label>
      {add.isError && <ErrorState error={add.error} />}
      <div className="idea-actions">
        <Button
          size="sm"
          loading={add.isPending}
          onClick={() =>
            add.mutate(value, {
              onSuccess: () => onDone(open.find((s) => s.id === value)?.name ?? ''),
            })
          }
        >
          Sıraya ekle
        </Button>
        <Button variant="ghost" size="sm" onClick={onCancel}>
          Vazgeç
        </Button>
      </div>
    </div>
  )
}

function VideoCard({ video, demo }: { video: TrendVideo; demo: boolean }) {
  return (
    <li className="trend-video">
      <a href={video.url} target="_blank" rel="noopener noreferrer" className="trend-video-link">
        {video.thumbnail_url ? (
          <img src={video.thumbnail_url} alt="" className="trend-video-thumb" loading="lazy" />
        ) : (
          <span className="trend-video-thumb trend-video-placeholder">
            {demo ? 'Deneme modu: örnek video' : 'Önizleme yok'}
          </span>
        )}
        <span className="trend-video-title">{video.title}</span>
      </a>
      <p className="trend-video-meta">
        {video.channel} · {viewsLabel(video.views)} ·{' '}
        {dateOnly.format(new Date(video.published_at))}
      </p>
      {video.analysis && (
        <p className="trend-video-why">
          <span className="idea-label">Neden tuttu</span> {video.analysis.why}
        </p>
      )}
    </li>
  )
}
