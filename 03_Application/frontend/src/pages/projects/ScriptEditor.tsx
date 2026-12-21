import { useState, type FormEvent } from 'react'
import { useBrandProfile } from '../../api/brandProfile'
import { ApiError } from '../../api/client'
import { useEditScript, type Project } from '../../api/projects'
import { Field } from '../../components/Field'
import { Link } from 'react-router'
import { ErrorState } from '../../components/StateViews'
import { Button } from '../../ui'
import { PROJECT_LIMITS, bannedWordsIn, scriptErrors } from '../../lib/validation'

interface DraftScene {
  key: number
  narration: string
  visual_description: string
}

const length = (s: string) => [...s.trim()].length

/** FR-07: başlık ve sahneleri düzenleme; sahne ekle, sil, yukarı/aşağı taşı. */
interface ScriptEditorProps {
  project: Project
  editable: boolean
  /** Kayıttan sonra çağrılır; düzenleyici yeni projeyle yeniden kurulduğu için
   * başarı mesajını üst bileşen gösterir. */
  onSaved: () => void
}

export function ScriptEditor({ project, editable, onSaved }: ScriptEditorProps) {
  const save = useEditScript(project.id)
  const banned = useBrandProfile().data?.banned_words ?? []
  const [title, setTitle] = useState(project.script_title ?? '')
  const [scenes, setScenes] = useState<DraftScene[]>(() =>
    project.scenes.map((s) => ({ key: s.position, ...s })),
  )
  const [nextKey, setNextKey] = useState(project.scenes.length + 1)
  const [checked, setChecked] = useState(false)
  const draft = { title, scenes }
  const errors = checked ? scriptErrors(draft) : {}
  const serverError = save.error instanceof ApiError ? save.error : null

  const touch = () => save.reset()
  const updateScene = (index: number, patch: Partial<DraftScene>) => {
    setScenes((list) => list.map((s, i) => (i === index ? { ...s, ...patch } : s)))
    touch()
  }
  const move = (index: number, delta: number) => {
    setScenes((list) => {
      const copy = [...list]
      const [item] = copy.splice(index, 1)
      copy.splice(index + delta, 0, item)
      return copy
    })
    touch()
  }
  const remove = (index: number) => {
    setScenes((list) => list.filter((_, i) => i !== index))
    touch()
  }
  const add = () => {
    setScenes((list) => [...list, { key: nextKey, narration: '', visual_description: '' }])
    setNextKey(nextKey + 1)
    touch()
  }

  function onSubmit(event: FormEvent) {
    event.preventDefault()
    setChecked(true)
    if (Object.keys(scriptErrors(draft)).length) return
    save.mutate(
      {
        title: title.trim(),
        scenes: scenes.map((s) => ({
          narration: s.narration.trim(),
          visual_description: s.visual_description.trim(),
        })),
      },
      { onSuccess: onSaved },
    )
  }

  const fieldError = (name: string) => errors[name]
  const marked = (text: string) =>
    serverError?.code === 'BRAND_WORD_VIOLATION' ? bannedWordsIn(text, banned) : []
  const [sMin, sMax] = PROJECT_LIMITS.scenes
  const sceneCountError = errors.scenes ?? serverError?.fieldMessage('scenes')

  return (
    <form className="script-form" onSubmit={onSubmit} noValidate aria-label="Sahneler">
      {project.status !== 'SCRIPT_READY' && editable && (
        <p className="state state-empty" role="note">
          Metni değiştirip kaydedersen mevcut video silinir; videoyu yeniden oluşturman gerekir.
        </p>
      )}
      <Field
        label="Video başlığı"
        name="title"
        message={fieldError('title')}
        error={serverError}
        hint={`${length(title)}/${PROJECT_LIMITS.title[1]}`}
      >
        {(p) => (
          <input
            {...p}
            readOnly={!editable}
            value={title}
            onChange={(e) => {
              setTitle(e.target.value)
              touch()
            }}
          />
        )}
      </Field>
      <ol className="scenes">
        {scenes.map((scene, i) => {
          const n = i + 1
          const words = marked(scene.narration)
          return (
            <li key={scene.key} className="scene" aria-label={`Sahne ${n}`}>
              <div className="scene-head">
                <strong>Sahne {n}</strong>
                {editable && (
                  <span className="scene-tools">
                    <Button
                      variant="ghost"
                      size="sm"
                      aria-label={`Sahne ${n} yukarı taşı`}
                      disabled={i === 0}
                      onClick={() => move(i, -1)}
                    >
                      ↑
                    </Button>
                    <Button
                      variant="ghost"
                      size="sm"
                      aria-label={`Sahne ${n} aşağı taşı`}
                      disabled={i === scenes.length - 1}
                      onClick={() => move(i, 1)}
                    >
                      ↓
                    </Button>
                    <Button
                      variant="ghost"
                      size="sm"
                      aria-label={`Sahne ${n} sil`}
                      disabled={scenes.length <= sMin}
                      onClick={() => remove(i)}
                    >
                      Sil
                    </Button>
                  </span>
                )}
              </div>
              <Field
                label={`Sahne ${n}: seslendirilecek cümle`}
                name={`scenes.${n}.narration`}
                message={fieldError(`scenes.${n}.narration`)}
                error={serverError}
                hint={`${length(scene.narration)}/${PROJECT_LIMITS.narration[1]}`}
              >
                {(p) => (
                  <textarea
                    {...p}
                    rows={3}
                    readOnly={!editable}
                    value={scene.narration}
                    onChange={(e) => updateScene(i, { narration: e.target.value })}
                  />
                )}
              </Field>
              {words.length > 0 && (
                <p className="field-error">
                  Markanda kullanılmayan kelime: {words.map((w) => `“${w}”`).join(', ')}
                </p>
              )}
              <Field
                label={`Sahne ${n}: ekranda görünecek`}
                name={`scenes.${n}.visual_description`}
                message={fieldError(`scenes.${n}.visual_description`)}
                error={serverError}
                hint={`${length(scene.visual_description)}/${PROJECT_LIMITS.visual[1]}`}
              >
                {(p) => (
                  <textarea
                    {...p}
                    rows={2}
                    readOnly={!editable}
                    value={scene.visual_description}
                    onChange={(e) => updateScene(i, { visual_description: e.target.value })}
                  />
                )}
              </Field>
            </li>
          )
        })}
      </ol>
      {sceneCountError && (
        <p className="field-error" role="alert">
          {sceneCountError}
        </p>
      )}
      {serverError?.code === 'PROJECT_HAS_ACTIVE_POSTS' ? (
        // AC-05.4 (D-004): kullanıcıya önce yayını iptal etmesi gerektiği söylenir.
        <div className="state state-error" role="alert">
          {serverError.message} Düzenlemek için önce bu videonun paylaşımlarını iptal et:{' '}
          <Link to="/paylasimlar">Paylaşımlar</Link>
        </div>
      ) : (
        serverError && !Object.keys(serverError.fields).length && <ErrorState error={serverError} />
      )}
      {editable && (
        <div className="actions">
          <Button variant="secondary" icon="plus" disabled={scenes.length >= sMax} onClick={add}>
            Sahne ekle
          </Button>
          <Button type="submit" loading={save.isPending}>
            {save.isPending ? 'Kaydediliyor…' : 'Metni kaydet'}
          </Button>
        </div>
      )}
    </form>
  )
}
