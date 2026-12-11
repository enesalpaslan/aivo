import { useState, type FormEvent } from 'react'
import { Link } from 'react-router'
import { ApiError } from '../../api/client'
import { useSchedulePost, type Post } from '../../api/posts'
import { PLATFORMS, label, type Project } from '../../api/projects'
import { ACCOUNT_STATUS_LABELS, useSocialAccounts } from '../../api/socialAccounts'
import { Field } from '../../components/Field'
import { ErrorState, LoadingState } from '../../components/StateViews'
import { formatDateTime, istanbulInputToUtcIso } from '../../lib/datetime'
import { errorMessage } from '../../lib/errorMessages'
import { parseHashtags } from '../../lib/validation'

/** Karar tablosu kodunun gösterileceği alan (SRS 6.1: hata ilgili alanın yanında). */
const FIELD_OF_CODE: Record<string, 'account' | 'when'> = {
  ACCOUNT_NOT_AVAILABLE: 'account',
  PLATFORM_NOT_TARGETED: 'account',
  DURATION_OUT_OF_RANGE: 'account',
  SCHEDULE_OUT_OF_WINDOW: 'when',
  SCHEDULE_CONFLICT: 'when',
}

export const WINDOW_HINT = 'En erken 15 dakika, en geç 30 gün sonrası seçilebilir (İstanbul saati).'

/** UC-04 / FR-10: RENDERED projeden yayın planlama. */
export function SchedulePostPanel({ project }: { project: Project }) {
  const [open, setOpen] = useState(false)
  const [done, setDone] = useState<Post>()
  return (
    <section className="panel" aria-label="Yayın planlama">
      <h2>Yayın planlama</h2>
      {done && (
        <p className="state state-success" role="status">
          Yayın planlandı: {label(PLATFORMS, done.platform)} {done.account_handle},{' '}
          {formatDateTime(done.scheduled_at)}. <Link to="/yayinlar">Yayınları gör</Link>
        </p>
      )}
      {!open && (
        <div className="actions">
          <button
            type="button"
            onClick={() => {
              setOpen(true)
              setDone(undefined)
            }}
          >
            Yayın planla
          </button>
        </div>
      )}
      {open && (
        <ScheduleForm
          project={project}
          onCancel={() => setOpen(false)}
          onDone={(post) => {
            setDone(post)
            setOpen(false)
          }}
        />
      )}
    </section>
  )
}

function ScheduleForm({
  project,
  onCancel,
  onDone,
}: {
  project: Project
  onCancel: () => void
  onDone: (post: Post) => void
}) {
  const accounts = useSocialAccounts()
  const schedule = useSchedulePost()
  // UC-04 adım 2: yalnızca projenin hedef platformlarındaki hesaplar (MT-08 adım 4).
  const usable = (accounts.data ?? []).filter((a) => project.target_platforms.includes(a.platform))
  const [accountId, setAccountId] = useState<number>()
  const [when, setWhen] = useState('')
  const [text, setText] = useState('')
  const [tagInput, setTagInput] = useState('')
  const [missing, setMissing] = useState<{ account?: string; when?: string }>({})

  const err = schedule.error instanceof ApiError ? schedule.error : null
  const errField = err ? FIELD_OF_CODE[err.code] : undefined
  const captionField = (name: string) =>
    Object.entries(err?.fields ?? {})
      .filter(([k]) => k === `caption.${name}` || k.startsWith(`caption.${name}.`))
      .map(([, code]) => errorMessage(code))[0]

  const shownInField = errField || captionField('text') || captionField('hashtags')

  function chooseAccount(id: number) {
    setAccountId(id)
    schedule.reset()
    // UC-04 adım 4: o platformun kayıtlı açıklaması forma dolar (yoksa boş, A2).
    const platform = usable.find((a) => a.id === id)?.platform
    const saved = project.captions.find((c) => c.platform === platform)
    setText(saved?.text ?? '')
    setTagInput(saved?.hashtags.join(' ') ?? '')
  }

  function onSubmit(event: FormEvent) {
    event.preventDefault()
    const problems = {
      account: accountId === undefined ? 'Bir hesap seçin.' : undefined,
      when: when === '' ? 'Yayın zamanını seçin.' : undefined,
    }
    setMissing(problems)
    if (accountId === undefined || when === '') return
    schedule.mutate(
      {
        project_id: project.id,
        social_account_id: accountId,
        scheduled_at: istanbulInputToUtcIso(when),
        caption: { text: text.trim(), hashtags: parseHashtags(tagInput) },
      },
      { onSuccess: onDone },
    )
  }

  if (accounts.isPending) return <LoadingState />
  if (accounts.isError) return <ErrorState error={accounts.error} />
  if (usable.length === 0) {
    return (
      <p className="state state-empty">
        Projenin hedef platformlarında bağlı hesabınız yok.{' '}
        <Link to="/sosyal-hesaplar">Sosyal hesap bağlayın</Link>.
      </p>
    )
  }

  return (
    <form onSubmit={onSubmit} noValidate aria-label="Yayın planla">
      <Field
        label="Hesap"
        name="account"
        message={missing.account ?? (errField === 'account' ? err?.message : undefined)}
      >
        {(p) => (
          <select
            {...p}
            value={accountId ?? ''}
            onChange={(e) => chooseAccount(Number(e.target.value))}
          >
            <option value="" disabled>
              Hesap seçin
            </option>
            {usable.map((a) => (
              <option key={a.id} value={a.id}>
                {label(PLATFORMS, a.platform)} — {a.handle}
                {a.status === 'EXPIRED' ? ` (${ACCOUNT_STATUS_LABELS.EXPIRED})` : ''}
              </option>
            ))}
          </select>
        )}
      </Field>
      <Field
        label="Yayın zamanı"
        name="when"
        hint={WINDOW_HINT}
        message={missing.when ?? (errField === 'when' ? err?.message : undefined)}
      >
        {(p) => (
          <input
            {...p}
            type="datetime-local"
            step={60}
            value={when}
            onChange={(e) => {
              setWhen(e.target.value)
              schedule.reset()
            }}
          />
        )}
      </Field>
      <Field label="Açıklama" name="caption-text" message={captionField('text')}>
        {(p) => (
          <textarea
            {...p}
            rows={3}
            value={text}
            onChange={(e) => {
              setText(e.target.value)
              schedule.reset()
            }}
          />
        )}
      </Field>
      <Field
        label="Hashtag'ler"
        name="caption-hashtags"
        hint="Boşlukla ayırın, ör. #kahve #kadıköy"
        message={captionField('hashtags')}
      >
        {(p) => (
          <input
            {...p}
            value={tagInput}
            onChange={(e) => {
              setTagInput(e.target.value)
              schedule.reset()
            }}
          />
        )}
      </Field>
      {schedule.isError && !shownInField && <ErrorState error={schedule.error} />}
      <div className="actions">
        <button type="submit" disabled={schedule.isPending}>
          {schedule.isPending ? 'Planlanıyor…' : 'Planla'}
        </button>
        <button type="button" className="secondary" onClick={onCancel}>
          Vazgeç
        </button>
      </div>
    </form>
  )
}
