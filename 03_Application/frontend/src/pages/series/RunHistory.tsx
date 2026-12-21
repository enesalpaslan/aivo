import { Link } from 'react-router'
import { POST_STATUS_LABELS } from '../../api/posts'
import { RENDER_ERRORS } from '../../api/projects'
import {
  RUN_REASON_LABELS,
  RUN_STATUS_LABELS,
  useSeriesRuns,
  type SeriesRun,
} from '../../api/series'
import { EmptyState, ErrorState, LoadingState } from '../../components/StateViews'
import { formatDateTime } from '../../lib/datetime'
import { ERROR_MESSAGES } from '../../lib/errorMessages'
import { RUN_TONE } from '../../lib/statusTone'
import { Card, StatusPill } from '../../ui'

function reasonText(code: string): string {
  return RUN_REASON_LABELS[code] ?? RENDER_ERRORS[code] ?? ERROR_MESSAGES[code] ?? code
}

function RunItem({ run }: { run: SeriesRun }) {
  return (
    <li className={`run-item run-${run.status.toLowerCase()}`} data-testid={`run-${run.id}`}>
      <span className="run-dot" aria-hidden="true" />
      <div className="run-body">
        <div className="run-head">
          <span className="run-when">{formatDateTime(run.slot_at)} paylaşımı</span>
          <StatusPill tone={RUN_TONE[run.status]}>{RUN_STATUS_LABELS[run.status]}</StatusPill>
        </div>
        <p className="run-topic">{run.topic_text ?? 'Konu alınmadı'}</p>
        {run.reason && <p className="run-reason">{reasonText(run.reason)}</p>}
        {(run.project_id || run.post_id) && (
          <p className="run-links">
            {run.project_id && <Link to={`/videolar/${run.project_id}`}>Videoyu aç</Link>}
            {run.post_id && (
              <Link to={`/paylasimlar/${run.post_id}`}>
                Paylaşım: {run.post_status ? POST_STATUS_LABELS[run.post_status] : 'ayrıntı'}
              </Link>
            )}
          </p>
        )}
      </div>
    </li>
  )
}

/** FR-18e: planın otomatik üretim geçmişi, en yeni paylaşım zamanı önce. */
export function RunHistory({ seriesId }: { seriesId: number }) {
  const runs = useSeriesRuns(seriesId)
  return (
    <Card title="Geçmiş" description="Planın hazırladığı videolar ve sonuçları.">
      {runs.isPending && <LoadingState />}
      {runs.isError && <ErrorState error={runs.error} />}
      {runs.data?.length === 0 && (
        <EmptyState message="Henüz otomatik üretim olmadı. Her paylaşımın videosu, paylaşım zamanından bir gün önce hazırlanır." />
      )}
      {runs.data && runs.data.length > 0 && (
        <ol className="run-timeline" aria-label="Otomatik üretimler">
          {runs.data.map((run) => (
            <RunItem key={run.id} run={run} />
          ))}
        </ol>
      )}
    </Card>
  )
}
