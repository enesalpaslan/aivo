import { useRunNextSlot, useTestModeEnabled } from '../../api/testMode'
import { ErrorState } from '../../components/StateViews'
import { formatDateTime } from '../../lib/datetime'
import { errorMessage } from '../../lib/errorMessages'
import { Button, Card } from '../../ui'

const RUN_RESULT = {
  RUNNING: 'üretim başladı',
  COMPLETED: 'tamamlandı',
  SKIPPED: 'atlandı',
} as const

/** C-07a: yalnızca test modunda ve çalışan planda görünen "Sıradakini şimdi üret" kutusu. */
export function RunNextPanel({ seriesId }: { seriesId: number }) {
  const enabled = useTestModeEnabled()
  const runNext = useRunNextSlot(seriesId)
  if (!enabled.data) return null
  const run = runNext.data
  return (
    <Card
      title="Test modu"
      description="Bir gün beklemeden sıradaki paylaşımın videosunu şimdi üretir."
      className="test-mode-card"
    >
      <Button
        variant="secondary"
        size="sm"
        loading={runNext.isPending}
        onClick={() => runNext.mutate()}
      >
        Sıradaki videoyu şimdi üret
      </Button>
      {run && (
        <p className="state" role="status">
          {formatDateTime(run.slot_at)} paylaşımı için üretim: {RUN_RESULT[run.status]}
          {run.reason ? ` — ${errorMessage(run.reason)}` : '.'}
        </p>
      )}
      {runNext.error && <ErrorState error={runNext.error} />}
    </Card>
  )
}
