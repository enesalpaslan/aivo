import { useState, type FormEvent } from 'react'
import { useBrandProfile } from '../../api/brandProfile'
import { ApiError } from '../../api/client'
import {
  PLATFORMS,
  useGenerateCaptions,
  useSaveCaption,
  type Caption,
  type Platform,
  type Project,
} from '../../api/projects'
import { Field } from '../../components/Field'
import { ErrorState } from '../../components/StateViews'
import { errorMessage } from '../../lib/errorMessages'
import { Button, Card } from '../../ui'
import { bannedWordsIn, captionErrors, parseHashtags, publishLength } from '../../lib/validation'

const EDITABLE = ['SCRIPT_READY', 'RENDERED']

/** FR-09: platform sekmeleri, canlı sayaçlar, öneri üretme ve platform bazında kaydetme. */
export function CaptionEditor({ project }: { project: Project }) {
  const platforms = PLATFORMS.filter((p) => project.target_platforms.includes(p.value))
  const [active, setActive] = useState<Platform>(platforms[0].value)
  const generate = useGenerateCaptions(project.id)
  const editable = EDITABLE.includes(project.status)
  const caption = project.captions.find((c) => c.platform === active)
  // Kayıt yanıtı formu yeni içerikle yeniden kurar; onay mesajı burada tutulur (D-002).
  const [savedPlatform, setSavedPlatform] = useState<Platform>()

  return (
    <Card
      title="Paylaşım yazısı"
      description="Videonun altında görünecek yazı ve etiketler. Her platform için ayrı hazırlanır."
      actions={
        editable && (
          <Button
            variant="secondary"
            size="sm"
            icon="sparkles"
            loading={generate.isPending}
            onClick={() => generate.mutate()}
          >
            {generate.isPending ? 'Yazılıyor…' : 'Yapay zekâ önersin'}
          </Button>
        )
      }
    >
      {generate.isError && <ErrorState error={generate.error} />}
      <div role="tablist" className="tabs" aria-label="Platformlar">
        {platforms.map((p) => (
          <button
            key={p.value}
            type="button"
            role="tab"
            aria-selected={p.value === active}
            className={p.value === active ? 'tab active' : 'tab'}
            onClick={() => {
              setActive(p.value)
              setSavedPlatform(undefined)
            }}
          >
            {p.label}
          </button>
        ))}
      </div>
      <CaptionForm
        key={`${active}:${caption?.text ?? ''}:${caption?.hashtags.join(' ') ?? ''}`}
        projectId={project.id}
        platform={active}
        caption={caption}
        editable={editable}
        saved={savedPlatform === active}
        onSaved={() => setSavedPlatform(active)}
        onEdit={() => setSavedPlatform(undefined)}
      />
    </Card>
  )
}

function CaptionForm({
  projectId,
  platform,
  caption,
  editable,
  saved,
  onSaved,
  onEdit,
}: {
  projectId: number
  platform: Platform
  caption: Caption | undefined
  editable: boolean
  saved: boolean
  onSaved: () => void
  onEdit: () => void
}) {
  const limits = PLATFORMS.find((p) => p.value === platform)!
  const save = useSaveCaption(projectId, platform)
  const banned = useBrandProfile().data?.banned_words ?? []
  const [text, setText] = useState(caption?.text ?? '')
  const [tagInput, setTagInput] = useState(caption?.hashtags.join(' ') ?? '')
  const [checked, setChecked] = useState(false)

  const hashtags = parseHashtags(tagInput)
  const length = publishLength(text, hashtags)
  const live = captionErrors(text, hashtags, limits)
  const errors = checked ? live : {}
  const serverError = save.error instanceof ApiError ? save.error : null
  const serverFields = serverError?.fields ?? {}
  const tagMessages = [
    errors.hashtags,
    ...Object.entries(errors)
      .filter(([k]) => k.startsWith('hashtags.'))
      .map(([, v]) => v),
    ...Object.entries(serverFields)
      .filter(([k]) => k.startsWith('hashtags'))
      .map(([k, code]) => {
        const i = Number(k.split('.')[1])
        return Number.isNaN(i)
          ? errorMessage(code)
          : `“${hashtags[i] ?? ''}”: ${errorMessage(code)}`
      }),
  ].filter(Boolean)
  const marked =
    serverError?.code === 'BRAND_WORD_VIOLATION' ? bannedWordsIn(`${text} ${tagInput}`, banned) : []

  function change(setter: (v: string) => void, value: string) {
    setter(value)
    onEdit()
    save.reset()
  }

  function onSubmit(event: FormEvent) {
    event.preventDefault()
    setChecked(true)
    if (Object.keys(live).length) return
    save.mutate({ text: text.trim(), hashtags }, { onSuccess: onSaved })
  }

  return (
    <form role="tabpanel" onSubmit={onSubmit} noValidate aria-label={limits.label}>
      <Field
        label="Paylaşım yazısı"
        name="text"
        message={errors.text}
        error={serverError}
        hint={
          <span
            className={length > limits.captionMax ? 'counter over' : 'counter'}
            data-testid="caption-length"
          >
            Uzunluk: {length}/{limits.captionMax} karakter (etiketler dâhil)
          </span>
        }
      >
        {(p) => (
          <textarea
            {...p}
            rows={4}
            value={text}
            readOnly={!editable}
            onChange={(e) => change(setText, e.target.value)}
          />
        )}
      </Field>
      <Field
        label="Etiketler"
        name="hashtag-input"
        message={tagMessages.length ? tagMessages.join(' ') : undefined}
        hint={
          <span
            className={hashtags.length > limits.maxHashtags ? 'counter over' : 'counter'}
            data-testid="hashtag-count"
          >
            Boşlukla ayır · {hashtags.length}/{limits.maxHashtags} etiket
          </span>
        }
      >
        {(p) => (
          <input
            {...p}
            value={tagInput}
            readOnly={!editable}
            placeholder="#kahve #kadıköy"
            onChange={(e) => change(setTagInput, e.target.value)}
          />
        )}
      </Field>
      {marked.length > 0 && (
        <p className="field-error" role="alert">
          Markanda kullanılmayan kelime: {marked.map((w) => `“${w}”`).join(', ')}
        </p>
      )}
      {serverError && !Object.keys(serverFields).length && <ErrorState error={serverError} />}
      {saved && (
        <p className="state state-success" role="status">
          Paylaşım yazısı kaydedildi.
        </p>
      )}
      {editable && (
        <div className="actions">
          <Button type="submit" loading={save.isPending}>
            {save.isPending ? 'Kaydediliyor…' : 'Yazıyı kaydet'}
          </Button>
        </div>
      )}
    </form>
  )
}
