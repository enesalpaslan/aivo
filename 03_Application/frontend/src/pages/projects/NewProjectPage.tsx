import { useState, type FormEvent } from 'react'
import { Navigate, useNavigate } from 'react-router'
import { useBrandProfile } from '../../api/brandProfile'
import { ApiError } from '../../api/client'
import {
  LANGUAGES,
  MIN_DURATION,
  PLATFORMS,
  VISUAL_STYLES,
  VOICES,
  useCreateProject,
  type NewProject,
} from '../../api/projects'
import { Field } from '../../components/Field'
import { ErrorState, LoadingState } from '../../components/StateViews'
import {
  PROJECT_LIMITS,
  durationBounds,
  projectErrors,
  type ProjectDraft,
} from '../../lib/validation'

const MAX_BY_PLATFORM = Object.fromEntries(PLATFORMS.map((p) => [p.value, p.maxDuration]))

/** FR-05: proje oluşturma (BR-01, BR-02, BR-18). Ton marka profilinden gelir. */
export function NewProjectPage() {
  const profile = useBrandProfile()
  if (profile.isPending) return <LoadingState />
  if (profile.isError) return <ErrorState error={profile.error} />
  if (profile.data === null) return <Navigate to="/marka-profili" replace />
  return <NewProjectForm />
}

function NewProjectForm() {
  const navigate = useNavigate()
  const create = useCreateProject()
  const [draft, setDraft] = useState<ProjectDraft>({
    topic: '',
    target_platforms: [],
    language: 'TR',
    voice: '',
    visual_style: '',
    target_duration: '30',
  })
  const [checked, setChecked] = useState(false)
  const errors = checked ? projectErrors(draft, MAX_BY_PLATFORM, MIN_DURATION) : {}
  const serverError = create.error instanceof ApiError ? create.error : null
  const update = (patch: Partial<ProjectDraft>) => {
    setDraft((d) => ({ ...d, ...patch }))
    create.reset()
  }
  const bounds = durationBounds(draft.target_platforms, MAX_BY_PLATFORM, MIN_DURATION)
  const voices = VOICES.filter((v) => v.language === draft.language)

  function togglePlatform(value: string) {
    const list = draft.target_platforms
    update({
      target_platforms: list.includes(value) ? list.filter((p) => p !== value) : [...list, value],
    })
  }

  function onSubmit(event: FormEvent) {
    event.preventDefault()
    setChecked(true)
    if (Object.keys(projectErrors(draft, MAX_BY_PLATFORM, MIN_DURATION)).length) return
    create.mutate(
      {
        topic: draft.topic.trim(),
        target_platforms: draft.target_platforms as NewProject['target_platforms'],
        language: draft.language as NewProject['language'],
        voice: draft.voice as NewProject['voice'],
        visual_style: draft.visual_style as NewProject['visual_style'],
        target_duration: Number(draft.target_duration),
      },
      { onSuccess: (project) => void navigate(`/projeler/${project.id}`) },
    )
  }

  const generalError = serverError && !Object.keys(serverError.fields).length ? serverError : null
  const platformMessage = errors.target_platforms ?? serverError?.fieldMessage('target_platforms')
  return (
    <section className="form-page">
      <h1>Yeni proje</h1>
      <form onSubmit={onSubmit} noValidate>
        <Field
          label="Konu"
          name="topic"
          message={errors.topic}
          error={serverError}
          hint={`${[...draft.topic.trim()].length}/${PROJECT_LIMITS.topic[1]} — en az ${PROJECT_LIMITS.topic[0]} karakter`}
        >
          {(p) => (
            <textarea
              {...p}
              rows={3}
              value={draft.topic}
              onChange={(e) => update({ topic: e.target.value })}
            />
          )}
        </Field>
        <fieldset className="field" aria-invalid={platformMessage ? true : undefined}>
          <legend>Hedef platformlar (1–3)</legend>
          {PLATFORMS.map((p) => (
            <label key={p.value} className="check">
              <input
                type="checkbox"
                name="target_platforms"
                value={p.value}
                checked={draft.target_platforms.includes(p.value)}
                onChange={() => togglePlatform(p.value)}
              />
              {p.label} <span className="field-hint">(en fazla {p.maxDuration} sn)</span>
            </label>
          ))}
          {platformMessage && (
            <span className="field-error" role="alert">
              {platformMessage}
            </span>
          )}
        </fieldset>
        <Field label="Dil" name="language" message={errors.language} error={serverError}>
          {(p) => (
            <select
              {...p}
              value={draft.language}
              onChange={(e) => {
                const language = e.target.value
                // BR-18: dil değişince başka dildeki ses seçimi temizlenir
                const keep = draft.voice.startsWith(`${language}_`)
                update({ language, voice: keep ? draft.voice : '' })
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
            <select {...p} value={draft.voice} onChange={(e) => update({ voice: e.target.value })}>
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
              onChange={(e) => update({ visual_style: e.target.value })}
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
          hint={
            bounds
              ? `Seçilen platformlar için ${bounds[0]}–${bounds[1]} saniye`
              : 'Önce platform seçin'
          }
        >
          {(p) => (
            <input
              {...p}
              inputMode="numeric"
              value={draft.target_duration}
              onChange={(e) => update({ target_duration: e.target.value })}
            />
          )}
        </Field>
        {generalError && <ErrorState error={generalError} />}
        <button type="submit" disabled={create.isPending}>
          {create.isPending ? 'Oluşturuluyor…' : 'Projeyi oluştur'}
        </button>
      </form>
    </section>
  )
}
