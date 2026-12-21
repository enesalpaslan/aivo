import { useState, type FormEvent } from 'react'
import { Link, Navigate, useNavigate } from 'react-router'
import { TONES, useBrandProfile } from '../../api/brandProfile'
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
import { Button, Card, PageHeader, Stepper } from '../../ui'
import { VIDEO_STEPS } from './videoSteps'

const MAX_BY_PLATFORM = Object.fromEntries(PLATFORMS.map((p) => [p.value, p.maxDuration]))

/** FR-05: "Yeni video" sihirbazının 1. adımı (BR-01, BR-02, BR-18). Ton marka profilinden gelir. */
export function NewProjectPage() {
  const profile = useBrandProfile()
  if (profile.isPending) return <LoadingState />
  if (profile.isError) return <ErrorState error={profile.error} />
  if (profile.data === null) return <Navigate to="/markam" replace />
  const tone = TONES.find((t) => t.value === profile.data?.tone)
  return <NewProjectForm toneLabel={tone?.label} />
}

function NewProjectForm({ toneLabel }: { toneLabel?: string }) {
  const navigate = useNavigate()
  const create = useCreateProject()
  const [draft, setDraft] = useState<ProjectDraft>({
    topic: '',
    target_platforms: [],
    language: 'TR',
    // Varsayılanlar: yeni başlayan kullanıcı karar vermeden ilerleyebilsin (K-91).
    voice: 'TR_FEMALE',
    visual_style: 'REALISTIC',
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
      { onSuccess: (project) => void navigate(`/videolar/${project.id}`) },
    )
  }

  const generalError = serverError && !Object.keys(serverError.fields).length ? serverError : null
  const platformMessage = errors.target_platforms ?? serverError?.fieldMessage('target_platforms')
  const styleMessage = errors.visual_style ?? serverError?.fieldMessage('visual_style')
  return (
    <section className="wizard">
      <PageHeader
        title="Yeni video"
        back={{ to: '/videolar', label: 'Videolarım' }}
        description="Videonun konusunu ve nerede paylaşılacağını seç. Sonraki adımda metnini yapay zekâ yazacak."
      />
      <Stepper steps={VIDEO_STEPS.map((label) => ({ label }))} current={0} />
      <form onSubmit={onSubmit} noValidate className="wizard-form">
        <Card>
          <Field
            label="Video ne hakkında?"
            name="topic"
            message={errors.topic}
            error={serverError}
            hint={`Örnek: Kışın sıcak çikolata kampanyamız, iki fincan alana kurabiye hediye · ${[...draft.topic.trim()].length}/${PROJECT_LIMITS.topic[1]} (en az ${PROJECT_LIMITS.topic[0]} karakter)`}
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
          <fieldset
            className="field choice-field"
            aria-invalid={platformMessage ? true : undefined}
          >
            <legend>Nerede paylaşılacak?</legend>
            <span className="field-hint">Bir veya birden fazla platform seçebilirsin.</span>
            <div className="choice-grid">
              {PLATFORMS.map((p) => (
                <label key={p.value} className="choice-card">
                  <input
                    type="checkbox"
                    name="target_platforms"
                    value={p.value}
                    checked={draft.target_platforms.includes(p.value)}
                    onChange={() => togglePlatform(p.value)}
                  />
                  <span className="choice-text">
                    <span className="choice-label">{p.label}</span>
                    <span className="choice-hint">en fazla {p.maxDuration} saniye</span>
                  </span>
                </label>
              ))}
            </div>
            {platformMessage && (
              <span className="field-error" role="alert">
                {platformMessage}
              </span>
            )}
          </fieldset>
        </Card>

        <Card
          title="Ses ve görüntü"
          description={
            toneLabel ? `Konuşma dili Markam'daki seçiminden gelir: ${toneLabel}.` : undefined
          }
        >
          <div className="field-row">
            <Field label="Video dili" name="language" message={errors.language} error={serverError}>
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
            <Field label="Seslendiren" name="voice" message={errors.voice} error={serverError}>
              {(p) => (
                <select
                  {...p}
                  value={draft.voice}
                  onChange={(e) => update({ voice: e.target.value })}
                >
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
          <fieldset className="field choice-field" aria-invalid={styleMessage ? true : undefined}>
            <legend>Görüntü tarzı</legend>
            <div className="choice-grid">
              {VISUAL_STYLES.map((s) => (
                <label key={s.value} className="choice-card">
                  <input
                    type="radio"
                    name="visual_style"
                    value={s.value}
                    checked={draft.visual_style === s.value}
                    onChange={() => update({ visual_style: s.value })}
                  />
                  <span className="choice-text">
                    <span className="choice-label">{s.label}</span>
                    <span className="choice-hint">{s.hint}</span>
                  </span>
                </label>
              ))}
            </div>
            {styleMessage && (
              <span className="field-error" role="alert">
                {styleMessage}
              </span>
            )}
          </fieldset>
          <Field
            label="Video uzunluğu (saniye)"
            name="target_duration"
            message={errors.target_duration}
            error={serverError}
            hint={
              bounds
                ? `Seçtiğin platformlar için ${bounds[0]}–${bounds[1]} saniye olabilir. 30 saniye çoğu video için idealdir.`
                : 'Önce nerede paylaşılacağını seç; uzunluk sınırı platforma göre değişir.'
            }
          >
            {(p) => (
              <input
                {...p}
                className="input-short"
                inputMode="numeric"
                value={draft.target_duration}
                onChange={(e) => update({ target_duration: e.target.value })}
              />
            )}
          </Field>
        </Card>

        {generalError && <ErrorState error={generalError} />}
        <div className="wizard-actions">
          <Link to="/videolar" className="btn btn-ghost">
            Vazgeç
          </Link>
          <Button type="submit" loading={create.isPending}>
            {create.isPending ? 'Hazırlanıyor…' : 'Devam et: video metni'}
          </Button>
        </div>
      </form>
    </section>
  )
}
