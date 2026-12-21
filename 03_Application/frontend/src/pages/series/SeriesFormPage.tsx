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
  scheduleSentence,
  useCreateSeries,
  useSeries,
  useUpdateSeries,
  WEEKDAYS,
  type Series,
  type SeriesInput,
} from '../../api/series'
import { useSocialAccounts, type SocialAccount } from '../../api/socialAccounts'
import { Field } from '../../components/Field'
import { EmptyState, ErrorState, LoadingState } from '../../components/StateViews'
import { SERIES_LIMITS, seriesErrors, type SeriesDraft } from '../../lib/validation'
import { Button, ButtonLink, Card, PageHeader } from '../../ui'

const emptyDraft = (accounts: SocialAccount[]): SeriesDraft => ({
  name: '',
  pillar: '',
  // Tek hesap varsa seçili gelir; birden fazlaysa kullanıcı seçer.
  social_account_id: accounts.length === 1 ? String(accounts[0]?.id) : '',
  days: [],
  time: '18:00',
  language: 'TR',
  // Varsayılanlar "Yeni video" ile aynı (K-91).
  voice: 'TR_FEMALE',
  visual_style: 'REALISTIC',
  target_duration: '30',
  approval_mode: 'MANUAL_APPROVAL',
})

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

/** FR-16a/c: yeni plan (`/otomatik-planlar/yeni`) veya ayarları düzenleme (`…/:id/duzenle`). */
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
      <section>
        <PageHeader
          title="Yeni otomatik plan"
          back={{ to: '/otomatik-planlar', label: 'Otomatik planlar' }}
        />
        <EmptyState
          icon="link"
          title="Önce bir hesap bağla"
          message="Otomatik plan, videoları bağlı bir YouTube, TikTok veya Instagram hesabında paylaşır."
          action={
            <ButtonLink to="/hesaplar" icon="link">
              Hesap bağla
            </ButtonLink>
          }
        />
      </section>
    )
  }
  return id ? <EditSeries id={Number(id)} /> : <SeriesForm initial={emptyDraft(accounts.data)} />
}

function EditSeries({ id }: { id: number }) {
  const series = useSeries(id)
  if (series.isPending) return <LoadingState />
  if (series.isError) return <ErrorState error={series.error} />
  if (series.data.status !== 'PAUSED') {
    // FR-16c: ayarlar yalnızca bekleyen planda değişir
    return (
      <section>
        <PageHeader
          title="Planı düzenle"
          back={{ to: `/otomatik-planlar/${id}`, label: series.data.name }}
        />
        <EmptyState
          message={
            series.data.status === 'ACTIVE'
              ? 'Ayarları değiştirmek için önce planı beklet.'
              : 'Sonlandırılmış planın ayarları değiştirilemez.'
          }
        />
      </section>
    )
  }
  return <SeriesForm initial={toDraft(series.data)} seriesId={id} title={series.data.name} />
}

function SeriesForm({
  initial,
  seriesId,
  title,
}: {
  initial: SeriesDraft
  seriesId?: number
  title?: string
}) {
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
  const sentence = scheduleSentence(draft.days, draft.time)
  const back = seriesId
    ? { to: `/otomatik-planlar/${seriesId}`, label: title ?? 'Plan' }
    : { to: '/otomatik-planlar', label: 'Otomatik planlar' }
  return (
    <section className="wizard">
      <PageHeader
        title={seriesId ? 'Planı düzenle' : 'Yeni otomatik plan'}
        back={back}
        description={
          seriesId
            ? undefined
            : 'Plan beklemede olarak kaydedilir. Sonra sıradaki konuları ekleyip “Başlat”a basarsın.'
        }
      />
      <form onSubmit={onSubmit} noValidate className="wizard-form">
        <Card title="Plan ne hakkında?">
          <Field
            label="Planın adı"
            name="name"
            message={errors.name}
            error={serverError}
            hint={`Sadece sen görürsün. Örnek: Demleme Salıları · ${SERIES_LIMITS.name[0]}–${SERIES_LIMITS.name[1]} karakter`}
          >
            {(p) => (
              <input {...p} value={draft.name} onChange={(e) => set({ name: e.target.value })} />
            )}
          </Field>
          <Field
            label="Planın konusu"
            name="pillar"
            message={errors.pillar}
            error={serverError}
            hint="Bütün videoların ortak konusu. Örnek: Evde kahve demleme ipuçları"
          >
            {(p) => (
              <input
                {...p}
                value={draft.pillar}
                onChange={(e) => set({ pillar: e.target.value })}
              />
            )}
          </Field>
        </Card>

        <Card title="Ne zaman ve nerede paylaşılsın?">
          <Field
            label="Hangi hesapta?"
            name="social_account_id"
            message={errors.social_account_id}
            error={serverError}
          >
            {(p) => (
              <select
                {...p}
                value={draft.social_account_id}
                onChange={(e) => set({ social_account_id: e.target.value })}
              >
                <option value="">Hesap seç</option>
                {accounts.map((a) => (
                  <option key={a.id} value={a.id}>
                    {label(PLATFORMS, a.platform)} {a.handle}
                    {a.status === 'EXPIRED' ? ' (yeniden bağlanmalı)' : ''}
                  </option>
                ))}
              </select>
            )}
          </Field>
          <fieldset
            className="field choice-field"
            aria-invalid={fieldError('days') ? true : undefined}
          >
            <legend>Paylaşım günleri</legend>
            <div className="day-chips">
              {WEEKDAYS.map((d) => (
                <label key={d.value} className="day-chip">
                  <input
                    type="checkbox"
                    name="days"
                    value={d.value}
                    aria-label={d.label}
                    checked={draft.days.includes(d.value)}
                    onChange={() => toggleDay(d.value)}
                  />
                  <span aria-hidden="true">{d.short}</span>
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
            hint="Türkiye saati"
          >
            {(p) => (
              <input
                {...p}
                className="input-short"
                type="time"
                value={draft.time}
                onChange={(e) => set({ time: e.target.value })}
              />
            )}
          </Field>
          <p className="schedule-preview" aria-live="polite">
            {sentence ? (
              <>
                <strong>{sentence}</strong>
                {account && ` · ${label(PLATFORMS, account.platform)} ${account.handle}`}. Her
                video, paylaşımdan bir gün önce hazırlanır.
              </>
            ) : (
              'Gün seçince planın burada özetlenir.'
            )}
          </p>
        </Card>

        <Card title="Ses ve görüntü">
          <div className="field-row">
            <Field label="Video dili" name="language" error={serverError}>
              {(p) => (
                <select
                  {...p}
                  value={draft.language}
                  onChange={(e) => {
                    const language = e.target.value
                    // BR-18: dil değişince başka dildeki ses seçimi temizlenir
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
            <Field label="Seslendiren" name="voice" message={errors.voice} error={serverError}>
              {(p) => (
                <select {...p} value={draft.voice} onChange={(e) => set({ voice: e.target.value })}>
                  <option value="">Seç…</option>
                  {voices.map((v) => (
                    <option key={v.value} value={v.value}>
                      {v.label}
                    </option>
                  ))}
                </select>
              )}
            </Field>
          </div>
          <fieldset
            className="field choice-field"
            aria-invalid={fieldError('visual_style') ? true : undefined}
          >
            <legend>Görüntü tarzı</legend>
            <div className="choice-grid">
              {VISUAL_STYLES.map((s) => (
                <label key={s.value} className="choice-card">
                  <input
                    type="radio"
                    name="visual_style"
                    value={s.value}
                    checked={draft.visual_style === s.value}
                    onChange={() => set({ visual_style: s.value })}
                  />
                  <span className="choice-text">
                    <span className="choice-label">{s.label}</span>
                    <span className="choice-hint">{s.hint}</span>
                  </span>
                </label>
              ))}
            </div>
            {fieldError('visual_style') && (
              <span className="field-error" role="alert">
                {fieldError('visual_style')}
              </span>
            )}
          </fieldset>
          <Field
            label="Video uzunluğu (saniye)"
            name="target_duration"
            message={errors.target_duration}
            error={serverError}
            hint={
              maxDuration
                ? `Bu hesap için ${MIN_DURATION}–${maxDuration} saniye olabilir.`
                : 'Önce hesabı seç; uzunluk sınırı platforma göre değişir.'
            }
          >
            {(p) => (
              <input
                {...p}
                className="input-short"
                inputMode="numeric"
                value={draft.target_duration}
                onChange={(e) => set({ target_duration: e.target.value })}
              />
            )}
          </Field>
        </Card>

        <Card title="Paylaşmadan önce">
          <fieldset className="field choice-field">
            <legend className="visually-hidden">Paylaşmadan önce</legend>
            <div className="choice-grid choice-grid-2">
              {APPROVAL_MODES.map((m) => (
                <label key={m.value} className="choice-card">
                  <input
                    type="radio"
                    name="approval_mode"
                    value={m.value}
                    checked={draft.approval_mode === m.value}
                    onChange={() => set({ approval_mode: m.value })}
                  />
                  <span className="choice-text">
                    <span className="choice-label">{m.label}</span>
                    <span className="choice-hint">{m.hint}</span>
                  </span>
                </label>
              ))}
            </div>
          </fieldset>
        </Card>

        {generalError && <ErrorState error={generalError} />}
        <div className="wizard-actions">
          <Link to={back.to} className="btn btn-ghost">
            Vazgeç
          </Link>
          <Button type="submit" loading={save.isPending}>
            {save.isPending ? 'Kaydediliyor…' : seriesId ? 'Kaydet' : 'Planı kaydet'}
          </Button>
        </div>
      </form>
    </section>
  )
}
