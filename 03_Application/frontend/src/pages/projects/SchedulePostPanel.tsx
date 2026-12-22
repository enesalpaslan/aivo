import { useState, type FormEvent } from 'react'
import { Link } from 'react-router'
import { ApiError } from '../../api/client'
import { useSchedulePost, type Post } from '../../api/posts'
import { PLATFORMS, label, type Project } from '../../api/projects'
import {
  ACCOUNT_STATUS_LABELS,
  useSocialAccounts,
  visibilityLimitLabel,
} from '../../api/socialAccounts'
import { Field } from '../../components/Field'
import { ErrorState, LoadingState } from '../../components/StateViews'
import { formatDateTime, istanbulInputToUtcIso } from '../../lib/datetime'
import { errorMessage } from '../../lib/errorMessages'
import { parseHashtags } from '../../lib/validation'
import { Button, ButtonLink, Card } from '../../ui'

/** Karar tablosu kodunun gösterileceği alan (SRS 6.1: hata ilgili alanın yanında). */
const FIELD_OF_CODE: Record<string, 'account' | 'when'> = {
  ACCOUNT_NOT_AVAILABLE: 'account',
  PLATFORM_NOT_TARGETED: 'account',
  DURATION_OUT_OF_RANGE: 'account',
  SCHEDULE_OUT_OF_WINDOW: 'when',
  SCHEDULE_CONFLICT: 'when',
}

export const WINDOW_HINT = 'En erken 15 dakika, en geç 30 gün sonrası seçilebilir (Türkiye saati).'

/** UC-04 / FR-10: RENDERED projeden yayın planlama. */
export function SchedulePostPanel({ project }: { project: Project }) {
  const [open, setOpen] = useState(false)
  const [done, setDone] = useState<Post>()
  const accounts = useSocialAccounts()
  // Hesap yoksa düğme yerine doğrudan bağlama yönlendirmesi (UI_GLOSSARY §1, CLAUDE.md §4.1/4).
  const noAccount =
    accounts.data !== undefined &&
    !accounts.data.some((a) => project.target_platforms.includes(a.platform))
  return (
    <Card
      title="Paylaş"
      description="Videonu bağlı hesabından, seçtiğin gün ve saatte otomatik paylaşırız."
    >
      {done && (
        <p className="state state-success" role="status">
          Paylaşım zamanlandı: {label(PLATFORMS, done.platform)} {done.account_handle},{' '}
          {formatDateTime(done.scheduled_at)}. <Link to="/paylasimlar">Paylaşımlara git</Link>
        </p>
      )}
      {noAccount && <ConnectFirst />}
      {!open && !noAccount && (
        <div className="actions">
          <Button
            icon="calendar"
            variant={done ? 'secondary' : 'primary'}
            onClick={() => {
              setOpen(true)
              setDone(undefined)
            }}
          >
            {done ? 'Başka bir paylaşım zamanla' : 'Paylaşımı zamanla'}
          </Button>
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
    </Card>
  )
}

function ConnectFirst() {
  return (
    <div className="connect-first">
      <p>
        Bu videonun paylaşılacağı platformlarda bağlı hesabın yok. Paylaşmak için önce hesabını
        bağla.
      </p>
      <ButtonLink to="/hesaplar" icon="link">
        Hesap bağla
      </ButtonLink>
    </div>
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
  // Tek uygun hesap varsa seçili ve yazısı dolu gelir (K-95; Buffer/Canva'daki alışılmış davranış).
  const single = usable.length === 1 ? usable[0] : undefined
  const singleCaption = project.captions.find((c) => c.platform === single?.platform)
  const [accountId, setAccountId] = useState<number | undefined>(single?.id)
  const [when, setWhen] = useState('')
  const [text, setText] = useState(singleCaption?.text ?? '')
  const [tagInput, setTagInput] = useState(singleCaption?.hashtags.join(' ') ?? '')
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
      account: accountId === undefined ? 'Paylaşılacak hesabı seç.' : undefined,
      when: when === '' ? 'Paylaşım zamanını seç.' : undefined,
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
  if (usable.length === 0) return <ConnectFirst />

  return (
    <form onSubmit={onSubmit} noValidate aria-label="Paylaşımı zamanla">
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
              Hesap seç
            </option>
            {usable.map((a) => (
              <option key={a.id} value={a.id}>
                {label(PLATFORMS, a.platform)} — {a.handle}
                {a.status === 'EXPIRED' ? ` (${ACCOUNT_STATUS_LABELS.EXPIRED})` : ''}
                {visibilityLimitLabel(a.visibility_limit)
                  ? ` · ${visibilityLimitLabel(a.visibility_limit)}`
                  : ''}
              </option>
            ))}
          </select>
        )}
      </Field>
      {visibilityLimitLabel(usable.find((a) => a.id === accountId)?.visibility_limit) && (
        <p className="inline-note" data-testid="visibility-limit">
          Bu hesap şimdilik yalnızca gizli paylaşabilir: video platformda yalnızca sana görünür.
        </p>
      )}
      <Field
        label="Paylaşım zamanı"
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
      <Field label="Paylaşım yazısı" name="caption-text" message={captionField('text')}>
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
        label="Etiketler"
        name="caption-hashtags"
        hint="Boşlukla ayır, ör. #kahve #kadıköy"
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
        <Button type="submit" loading={schedule.isPending}>
          {schedule.isPending ? 'Zamanlanıyor…' : 'Zamanla'}
        </Button>
        <Button variant="ghost" onClick={onCancel}>
          Vazgeç
        </Button>
      </div>
    </form>
  )
}
