import { useRunNextSlot, useTestModeEnabled } from '../../api/testMode'
import { ErrorState } from '../../components/StateViews'
import { formatDateTime } from '../../lib/datetime'
import { errorMessage } from '../../lib/errorMessages'

const RUN_STATUS_LABELS = {
  RUNNING: 'üretim başladı',
  COMPLETED: 'tamamlandı',
  SKIPPED: 'atlandı',
} as const

/** C-07a: yalnızca test modunda ve ACTIVE seride görünen "Sonraki slotu şimdi üret" kutusu. */
export function RunNextPanel({ seriesId }: { seriesId: number }) {
  const enabled = useTestModeEnabled()
  const runNext = useRunNextSlot(seriesId)
  if (!enabled.data) return null
  const run = runNext.data
  return (
    <section className="panel" aria-label="Test modu seri çalıştırması">
      <h2>Test modu</h2>
      <p>Üretim zamanını beklemeden serinin sonraki slotu için videoyu şimdi üretir.</p>
      <div className="actions">
        <button
          type="button"
          className="secondary"
          disabled={runNext.isPending}
          onClick={() => runNext.mutate()}
        >
          Sonraki slotu şimdi üret
        </button>
      </div>
      {run && (
        <p className="state" role="status">
          {formatDateTime(run.slot_at)} slotu için çalıştırma: {RUN_STATUS_LABELS[run.status]}
          {run.reason ? ` — ${errorMessage(run.reason)}` : '.'}
        </p>
      )}
      {runNext.error && <ErrorState error={runNext.error} />}
    </section>
  )
}
