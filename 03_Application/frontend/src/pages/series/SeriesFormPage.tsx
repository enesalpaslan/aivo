import { useState, type FormEvent } from 'react'
import { Link, Navigate, useNavigate, useParams } from 'react-router'
import { useBrandProfile } from '../../api/brandProfile'
import { ApiError } from '../../api/client'
import {
  label,
  LANGUAGES,
  MIN_DURATION,
  PLATFORMS,
  VISUAL_STYLES,
  VOICES,
} from '../../api/projects'
import {
  APPROVAL_MODES,
  useCreateSeries,
  useSeries,
  useUpdateSeries,
  WEEKDAYS,
  type Series,
  type SeriesInput,
} from '../../api/series'
import { useSocialAccounts } from '../../api/socialAccounts'
import { Field } from '../../components/Field'
import { EmptyState, ErrorState, LoadingState } from '../../components/StateViews'
import { SERIES_LIMITS, seriesErrors, type SeriesDraft } from '../../lib/validation'

const EMPTY: SeriesDraft = {
  name: '',
  pillar: '',
  social_account_id: '',
  days: [],
  time: '18:00',
  language: 'TR',
  voice: '',
  visual_style: '',
  target_duration: '30',
  approval_mode: 'MANUAL_APPROVAL',
}

const toDraft = (s: Series): SeriesDraft => ({
  name: s.name,
  pillar: s.pillar,
  social_account_id: s.social_account_id ? String(s.social_account_id) : '',
  days: s.days,
  time: s.time,
  language: s.language,
  voice: s.voice,
  visual_style: s.visual_style,
  target_duration: String(s.target_duration),
  approval_mode: s.approval_mode,
})

/** FR-16a/c: yeni seri (`/otomatik-planlar/yeni`) veya ayarları düzenleme (`/otomatik-planlar/:id/duzenle`). */
export function SeriesFormPage() {
  const { id } = useParams()
  const profile = useBrandProfile()
  const accounts = useSocialAccounts()
  if (profile.isPending || accounts.isPending) return <LoadingState />
  if (profile.isError) return <ErrorState error={profile.error} />
  if (accounts.isError) return <ErrorState error={accounts.error} />
  if (profile.data === null) return <Navigate to="/markam" replace />
  if (!accounts.data.length) {
    return (
      <section className="form-page">
        <h1>Yeni seri</h1>
        <EmptyState message="Seri için önce bir sosyal hesap bağlayın." />
        <Link to="/hesaplar">Sosyal hesaplar</Link>
      </section>
    )
  }
  return id ? <EditSeries id={Number(id)} /> : <SeriesForm initial={EMPTY} />
}

function EditSeries({ id }: { id: number }) {
  const series = useSeries(id)
  if (series.isPending) return <LoadingState />
  if (series.isError) return <ErrorState error={series.error} />
  if (series.data.status !== 'PAUSED') {
    // FR-16c: ayarlar yalnızca duraklatılmış seride değişir
    return (
      <section className="form-page">
        <h1>Seri ayarları</h1>
        <EmptyState
          message={
            series.data.status === 'ACTIVE'
              ? 'Ayarları değiştirmek için önce seriyi duraklatın.'
              : 'Durdurulmuş serinin ayarları değiştirilemez.'
          }
        />
        <Link to={`/otomatik-planlar/${id}`}>Seriye dön</Link>
      </section>
    )
  }
  return <SeriesForm initial={toDraft(series.data)} seriesId={id} />
}

function SeriesForm({ initial, seriesId }: { initial: SeriesDraft; seriesId?: number }) {
  const navigate = useNavigate()
  const accounts = useSocialAccounts().data ?? []
  const create = useCreateSeries()
  const update = useUpdateSeries(seriesId ?? 0)
  const save = seriesId ? update : create
  const [draft, setDraft] = useState(initial)
  const [checked, setChecked] = useState(false)
  const account = accounts.find((a) => String(a.id) === draft.social_account_id)
  const maxDuration = PLATFORMS.find((p) => p.value === account?.platform)?.maxDuration ?? null
  const errors = checked ? seriesErrors(draft, maxDuration, MIN_DURATION) : {}
  const serverError = save.error instanceof ApiError ? save.error : null
  const set = (patch: Partial<SeriesDraft>) => {
    setDraft((d) => ({ ...d, ...patch }))
    save.reset()
  }

  function toggleDay(day: string) {
    set({
      days: draft.days.includes(day) ? draft.days.filter((d) => d !== day) : [...draft.days, day],
    })
  }

  function onSubmit(event: FormEvent) {
    event.preventDefault()
    setChecked(true)
    if (Object.keys(seriesErrors(draft, maxDuration, MIN_DURATION)).length) return
    const input: SeriesInput = {
      name: draft.name.trim(),
      pillar: draft.pillar.trim(),
      social_account_id: Number(draft.social_account_id),
      days: WEEKDAYS.map((d) => d.value).filter((d) => draft.days.includes(d)),
      time: draft.time,
      language: draft.language as SeriesInput['language'],
      voice: draft.voice as SeriesInput['voice'],
      visual_style: draft.visual_style as SeriesInput['visual_style'],
      target_duration: Number(draft.target_duration),
      approval_mode: draft.approval_mode as SeriesInput['approval_mode'],
    }
    save.mutate(input, { onSuccess: (s) => void navigate(`/otomatik-planlar/${s.id}`) })
  }

  const fieldError = (name: string) => errors[name] ?? serverError?.fieldMessage(name)
  const generalError = serverError && !Object.keys(serverError.fields).length ? serverError : null
  const voices = VOICES.filter((v) => v.language === draft.language)
  return (
    <section className="form-page">
      <h1>{seriesId ? 'Seri ayarları' : 'Yeni seri'}</h1>
      {!seriesId && (
        <p className="field-hint">
          Yeni seri duraklatılmış olarak oluşturulur; konu ekleyip aktifleştirin.
        </p>
      )}
      <form onSubmit={onSubmit} noValidate>
        <Field
          label="Seri adı"
          name="name"
          message={errors.name}
          error={serverError}
          hint={`${SERIES_LIMITS.name[0]}–${SERIES_LIMITS.name[1]} karakter`}
        >
          {(p) => (
            <input {...p} value={draft.name} onChange={(e) => set({ name: e.target.value })} />
          )}
        </Field>
        <Field
          label="İçerik başlığı"
          name="pillar"
          message={errors.pillar}
          error={serverError}
          hint="Serinin konusunu çerçeveleyen ifade, ör. “Kahve demleme ipuçları”"
        >
          {(p) => (
            <input {...p} value={draft.pillar} onChange={(e) => set({ pillar: e.target.value })} />
          )}
        </Field>
        <Field
          label="Sosyal hesap"
          name="social_account_id"
          message={errors.social_account_id}
          error={serverError}
          hint="Videolar bu hesabın platformu için hazırlanır."
        >
          {(p) => (
            <select
              {...p}
              value={draft.social_account_id}
              onChange={(e) => set({ social_account_id: e.target.value })}
            >
              <option value="">Seçin…</option>
              {accounts.map((a) => (
                <option key={a.id} value={a.id}>
                  {label(PLATFORMS, a.platform)} — {a.handle}
                  {a.status === 'EXPIRED' ? ' (süresi doldu)' : ''}
                </option>
              ))}
            </select>
          )}
        </Field>
        <fieldset className="field" aria-invalid={fieldError('days') ? true : undefined}>
          <legend>Paylaşım günleri</legend>
          <div className="day-picker">
            {WEEKDAYS.map((d) => (
              <label key={d.value} className="check">
                <input
                  type="checkbox"
                  name="days"
                  value={d.value}
                  checked={draft.days.includes(d.value)}
                  onChange={() => toggleDay(d.value)}
                />
                {d.label}
              </label>
            ))}
          </div>
          {fieldError('days') && (
            <span className="field-error" role="alert">
              {fieldError('days')}
            </span>
          )}
        </fieldset>
        <Field
          label="Paylaşım saati"
          name="time"
          message={errors.time}
          error={serverError}
          hint="İstanbul saati (SS:DD)"
        >
          {(p) => (
            <input
              {...p}
              type="time"
              value={draft.time}
              onChange={(e) => set({ time: e.target.value })}
            />
          )}
        </Field>
        <Field label="Dil" name="language" error={serverError}>
          {(p) => (
            <select
              {...p}
              value={draft.language}
              onChange={(e) => {
                const language = e.target.value
                const keep = draft.voice.startsWith(`${language}_`)
                set({ language, voice: keep ? draft.voice : '' })
              }}
            >
              {LANGUAGES.map((l) => (
                <option key={l.value} value={l.value}>
                  {l.label}
                </option>
              ))}
            </select>
          )}
        </Field>
        <Field label="Ses" name="voice" message={errors.voice} error={serverError}>
          {(p) => (
            <select {...p} value={draft.voice} onChange={(e) => set({ voice: e.target.value })}>
              <option value="">Seçin…</option>
              {voices.map((v) => (
                <option key={v.value} value={v.value}>
                  {v.label}
                </option>
              ))}
            </select>
          )}
        </Field>
        <Field
          label="Görsel stil"
          name="visual_style"
          message={errors.visual_style}
          error={serverError}
        >
          {(p) => (
            <select
              {...p}
              value={draft.visual_style}
              onChange={(e) => set({ visual_style: e.target.value })}
            >
              <option value="">Seçin…</option>
              {VISUAL_STYLES.map((s) => (
                <option key={s.value} value={s.value}>
                  {s.label}
                </option>
              ))}
            </select>
          )}
        </Field>
        <Field
          label="Hedef süre (saniye)"
          name="target_duration"
          message={errors.target_duration}
          error={serverError}
          hint={maxDuration ? `${MIN_DURATION}–${maxDuration} saniye` : 'Önce sosyal hesap seçin'}
        >
          {(p) => (
            <input
              {...p}
              inputMode="numeric"
              value={draft.target_duration}
              onChange={(e) => set({ target_duration: e.target.value })}
            />
          )}
        </Field>
        <fieldset className="field">
          <legend>Onay modu</legend>
          {APPROVAL_MODES.map((m) => (
            <label key={m.value} className="check">
              <input
                type="radio"
                name="approval_mode"
                value={m.value}
                checked={draft.approval_mode === m.value}
                onChange={() => set({ approval_mode: m.value })}
              />
              {m.label} <span className="field-hint">— {m.hint}</span>
            </label>
          ))}
        </fieldset>
        {generalError && <ErrorState error={generalError} />}
        <div className="actions">
          <button type="submit" disabled={save.isPending}>
            {save.isPending ? 'Kaydediliyor…' : seriesId ? 'Kaydet' : 'Seriyi oluştur'}
          </button>
          <Link
            className="secondary"
            to={seriesId ? `/otomatik-planlar/${seriesId}` : '/otomatik-planlar'}
          >
            Vazgeç
          </Link>
        </div>
      </form>
    </section>
  )
}
