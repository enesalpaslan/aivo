import { useState, type FormEvent } from 'react'
import { useBrandProfile } from '../../api/brandProfile'
import { ApiError } from '../../api/client'
import { useManualScript } from '../../api/projects'
import { Field } from '../../components/Field'
import { ErrorState } from '../../components/StateViews'
import { Button } from '../../ui'
import {
  PROJECT_LIMITS,
  bannedWordsIn,
  manualScriptErrors,
  splitParagraphs,
} from '../../lib/validation'

/** FR-06e: başlık + boş satırlarla paragraflara ayrılmış metin; her paragraf bir sahne. */
export function ManualScriptForm({ projectId, onDone }: { projectId: number; onDone: () => void }) {
  const save = useManualScript(projectId)
  const banned = useBrandProfile().data?.banned_words ?? []
  const [title, setTitle] = useState('')
  const [text, setText] = useState('')
  const [checked, setChecked] = useState(false)
  const errors = checked ? manualScriptErrors(title, text) : {}
  const serverError = save.error instanceof ApiError ? save.error : null
  const paragraphs = splitParagraphs(text).length
  const violating = serverError?.code === 'BRAND_WORD_VIOLATION'
  const marked = violating ? bannedWordsIn(`${title} ${text}`, banned) : []

  function onSubmit(event: FormEvent) {
    event.preventDefault()
    setChecked(true)
    if (Object.keys(manualScriptErrors(title, text)).length) return
    save.mutate({ title: title.trim(), text }, { onSuccess: onDone })
  }

  return (
    <form className="subpanel" onSubmit={onSubmit} noValidate aria-label="Kendi metnim">
      <h3>Metni kendin yaz</h3>
      <Field
        label="Video başlığı"
        name="title"
        message={errors.title}
        error={serverError}
        hint={`${[...title.trim()].length}/${PROJECT_LIMITS.title[1]}`}
      >
        {(p) => (
          <input
            {...p}
            value={title}
            onChange={(e) => {
              setTitle(e.target.value)
              save.reset()
            }}
          />
        )}
      </Field>
      <Field
        label="Video metni"
        name="text"
        message={errors.text}
        error={serverError}
        hint={`${[...text.trim()].length}/${PROJECT_LIMITS.manualText[1]} karakter · ${paragraphs} paragraf. Paragrafları boş bir satırla ayır; her paragraf bir sahne olur (3–8 sahne).`}
      >
        {(p) => (
          <textarea
            {...p}
            rows={12}
            value={text}
            onChange={(e) => {
              setText(e.target.value)
              save.reset()
            }}
          />
        )}
      </Field>
      {marked.length > 0 && (
        <p className="field-error" role="alert">
          Markanda kullanılmayan kelime: {marked.map((w) => `“${w}”`).join(', ')}
        </p>
      )}
      {serverError && !Object.keys(serverError.fields).length && <ErrorState error={serverError} />}
      <div className="actions">
        <Button type="submit" loading={save.isPending}>
          {save.isPending ? 'Kaydediliyor…' : 'Metni kaydet'}
        </Button>
        <Button variant="ghost" onClick={onDone}>
          Vazgeç
        </Button>
      </div>
    </form>
  )
}
