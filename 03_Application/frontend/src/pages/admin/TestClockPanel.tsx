import { useState, type FormEvent } from 'react'
import { useAdvanceClock, useTestClock } from '../../api/testMode'
import { ErrorState } from '../../components/StateViews'
import { formatDateTime } from '../../lib/datetime'
import { Button, Card } from '../../ui'

const MAX_MINUTES = 60 * 24 * 60 // 60 gün (K-42)
const QUICK = [
  { minutes: 15, label: '+15 dk' },
  { minutes: 60, label: '+1 saat' },
  { minutes: 60 * 24, label: '+1 gün' },
]

/** C-07b: yalnızca test modunda görünen "Saati ileri al" kutusu (UAT için). */
export function TestClockPanel() {
  const clock = useTestClock()
  const advance = useAdvanceClock()
  const [minutes, setMinutes] = useState('60')
  const [invalid, setInvalid] = useState(false)
  if (!clock.data) return null

  function submit(value: number) {
    advance.mutate(value)
  }

  function onSubmit(event: FormEvent) {
    event.preventDefault()
    const value = Number(minutes)
    const ok = Number.isInteger(value) && value >= 1 && value <= MAX_MINUTES
    setInvalid(!ok)
    if (ok) submit(value)
  }

  return (
    <Card title="Test modu: uygulama saati" aria-label="Test modu saati" className="admin-card">
      <p>
        Uygulama saati: <strong data-testid="test-clock">{formatDateTime(clock.data.now)}</strong>{' '}
        (İstanbul). Saat yalnızca ileri alınabilir; zamanı gelen işler hemen çalışır.
      </p>
      <form onSubmit={onSubmit} noValidate aria-label="Saati ileri al">
        <div className="actions">
          {QUICK.map((q) => (
            <Button
              key={q.minutes}
              variant="secondary"
              size="sm"
              disabled={advance.isPending}
              onClick={() => submit(q.minutes)}
            >
              {q.label}
            </Button>
          ))}
        </div>
        <div className="field">
          <label htmlFor="test-clock-minutes">Dakika</label>
          <input
            id="test-clock-minutes"
            type="number"
            min={1}
            max={MAX_MINUTES}
            value={minutes}
            aria-invalid={invalid || undefined}
            onChange={(e) => {
              setMinutes(e.target.value)
              setInvalid(false)
            }}
          />
        </div>
        {invalid && (
          <p className="field-error">1 ile {MAX_MINUTES} dakika arasında bir tam sayı yaz.</p>
        )}
        <div className="actions">
          <Button type="submit" disabled={advance.isPending}>
            Saati ileri al
          </Button>
        </div>
      </form>
      {advance.isError && <ErrorState error={advance.error} />}
    </Card>
  )
}
