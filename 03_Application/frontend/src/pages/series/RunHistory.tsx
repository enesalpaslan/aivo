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

function reasonText(code: string): string {
  return RUN_REASON_LABELS[code] ?? RENDER_ERRORS[code] ?? ERROR_MESSAGES[code] ?? code
}

function RunRow({ run }: { run: SeriesRun }) {
  return (
    <tr data-testid={`run-${run.id}`}>
      <td>{formatDateTime(run.slot_at)}</td>
      <td>{run.topic_text ?? '—'}</td>
      <td>
        <span className={`badge badge-run-${run.status.toLowerCase()}`}>
          {RUN_STATUS_LABELS[run.status]}
        </span>
      </td>
      <td>{run.reason ? reasonText(run.reason) : '—'}</td>
      <td>{run.project_id ? <Link to={`/videolar/${run.project_id}`}>Proje</Link> : '—'}</td>
      <td>
        {run.post_id ? (
          <Link to={`/paylasimlar/${run.post_id}`}>
            {run.post_status ? POST_STATUS_LABELS[run.post_status] : 'Yayın'}
          </Link>
        ) : (
          '—'
        )}
      </td>
    </tr>
  )
}

/** FR-18e: serinin çalıştırma geçmişi, en yeni slot önce. */
export function RunHistory({ seriesId }: { seriesId: number }) {
  const runs = useSeriesRuns(seriesId)
  return (
    <section aria-label="Çalıştırma geçmişi">
      <h2>Çalıştırma geçmişi</h2>
      {runs.isPending && <LoadingState />}
      {runs.isError && <ErrorState error={runs.error} />}
      {runs.data?.length === 0 && (
        <EmptyState message="Henüz çalıştırma yok. Her slotun videosu paylaşımdan 24 saat önce üretilir." />
      )}
      {runs.data && runs.data.length > 0 && (
        <table className="list" aria-label="Çalıştırmalar">
          <thead>
            <tr>
              <th>Slot</th>
              <th>Konu</th>
              <th>Durum</th>
              <th>Neden</th>
              <th>Proje</th>
              <th>Yayın</th>
            </tr>
          </thead>
          <tbody>
            {runs.data.map((run) => (
              <RunRow key={run.id} run={run} />
            ))}
          </tbody>
        </table>
      )}
    </section>
  )
}
