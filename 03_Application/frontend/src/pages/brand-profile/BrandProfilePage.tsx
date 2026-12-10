import { useState, type FormEvent, type KeyboardEvent } from 'react'
import {
  SECTORS,
  TONES,
  useBrandProfile,
  useSaveBrandProfile,
  type BrandProfile,
} from '../../api/brandProfile'
import { ApiError } from '../../api/client'
import { Field } from '../../components/Field'
import { ErrorState, LoadingState } from '../../components/StateViews'
import {
  BRAND_LIMITS,
  bannedWordError,
  brandProfileErrors,
  type BrandProfileDraft,
} from '../../lib/validation'

const count = (s: string, max: number) => `${[...s.trim()].length}/${max}`

/** FR-15a: marka profili oluşturma/güncelleme (BR-12). */
export function BrandProfilePage() {
  const profile = useBrandProfile()
  if (profile.isPending) return <LoadingState />
  if (profile.isError) return <ErrorState error={profile.error} />
  return <BrandProfileForm initial={profile.data} />
}

function BrandProfileForm({ initial }: { initial: BrandProfile | null }) {
  const save = useSaveBrandProfile()
  const [draft, setDraft] = useState<BrandProfileDraft>({
    business_name: initial?.business_name ?? '',
    sector: initial?.sector ?? '',
    audience: initial?.audience ?? '',
    tone: initial?.tone ?? '',
    cta: initial?.cta ?? '',
  })
  const [words, setWords] = useState<string[]>(initial?.banned_words ?? [])
  const [newWord, setNewWord] = useState('')
  const [wordError, setWordError] = useState<string>()
  const [checked, setChecked] = useState(false)

  const errors = checked ? brandProfileErrors(draft) : {}
  const serverError = save.error instanceof ApiError ? save.error : null
  const set = (field: keyof BrandProfileDraft) => (value: string) => {
    setDraft((d) => ({ ...d, [field]: value }))
    save.reset()
  }

  function addWord() {
    const error = bannedWordError(newWord, words)
    setWordError(error)
    if (error) return
    const word = newWord.trim()
    if (!words.includes(word)) setWords([...words, word])
    setNewWord('')
    save.reset()
  }

  function onWordKey(event: KeyboardEvent<HTMLInputElement>) {
    if (event.key === 'Enter') {
      event.preventDefault()
      addWord()
    }
  }

  function onSubmit(event: FormEvent) {
    event.preventDefault()
    setChecked(true)
    if (Object.keys(brandProfileErrors(draft)).length) return
    save.mutate({
      business_name: draft.business_name.trim(),
      sector: draft.sector as BrandProfile['sector'],
      audience: draft.audience.trim(),
      tone: draft.tone as BrandProfile['tone'],
      cta: draft.cta.trim() || null,
      banned_words: words,
    })
  }

  const generalError = serverError && !Object.keys(serverError.fields).length ? serverError : null
  return (
    <section className="form-page">
      <h1>Marka profili</h1>
      {initial === null && (
        <p className="state state-empty" role="note">
          Video ve seri oluşturmadan önce işletmenizi tanıtın. Bu bilgiler her senaryoda kullanılır.
        </p>
      )}
      <form onSubmit={onSubmit} noValidate>
        <Field
          label="İşletme adı"
          name="business_name"
          message={errors.business_name}
          error={serverError}
          hint={count(draft.business_name, BRAND_LIMITS.businessName[1])}
        >
          {(p) => (
            <input
              {...p}
              value={draft.business_name}
              onChange={(e) => set('business_name')(e.target.value)}
            />
          )}
        </Field>
        <Field label="Sektör" name="sector" message={errors.sector} error={serverError}>
          {(p) => (
            <select {...p} value={draft.sector} onChange={(e) => set('sector')(e.target.value)}>
              <option value="">Seçin…</option>
              {SECTORS.map((s) => (
                <option key={s.value} value={s.value}>
                  {s.label}
                </option>
              ))}
            </select>
          )}
        </Field>
        <Field
          label="Hedef kitle"
          name="audience"
          message={errors.audience}
          error={serverError}
          hint={count(draft.audience, BRAND_LIMITS.audience[1])}
        >
          {(p) => (
            <textarea
              {...p}
              rows={3}
              value={draft.audience}
              onChange={(e) => set('audience')(e.target.value)}
            />
          )}
        </Field>
        <Field label="Ton" name="tone" message={errors.tone} error={serverError}>
          {(p) => (
            <select {...p} value={draft.tone} onChange={(e) => set('tone')(e.target.value)}>
              <option value="">Seçin…</option>
              {TONES.map((t) => (
                <option key={t.value} value={t.value}>
                  {t.label}
                </option>
              ))}
            </select>
          )}
        </Field>
        <Field
          label="Kapanış çağrısı (isteğe bağlı)"
          name="cta"
          message={errors.cta}
          error={serverError}
          hint={count(draft.cta, BRAND_LIMITS.ctaMax)}
        >
          {(p) => <input {...p} value={draft.cta} onChange={(e) => set('cta')(e.target.value)} />}
        </Field>
        <Field
          label="Yasaklı kelime ekle (isteğe bağlı)"
          name="banned_words"
          message={wordError}
          error={serverError}
          hint={`Videolarda ve açıklamalarda geçmemesi gereken kelimeler (${words.length}/${BRAND_LIMITS.bannedWordsMax}). Enter ile ekleyin.`}
        >
          {(p) => (
            <div className="tag-input">
              <input
                {...p}
                value={newWord}
                onChange={(e) => {
                  setNewWord(e.target.value)
                  setWordError(undefined)
                }}
                onKeyDown={onWordKey}
              />
              <button type="button" onClick={addWord}>
                Ekle
              </button>
            </div>
          )}
        </Field>
        {words.length > 0 && (
          <ul className="tags" aria-label="Yasaklı kelimeler">
            {words.map((w) => (
              <li key={w}>
                {w}
                <button
                  type="button"
                  aria-label={`${w} kelimesini kaldır`}
                  onClick={() => setWords(words.filter((x) => x !== w))}
                >
                  ×
                </button>
              </li>
            ))}
          </ul>
        )}
        {generalError && <ErrorState error={generalError} />}
        {save.isSuccess && (
          <p className="state state-success" role="status">
            Marka profili kaydedildi.
          </p>
        )}
        <button type="submit" disabled={save.isPending}>
          {save.isPending ? 'Kaydediliyor…' : 'Kaydet'}
        </button>
      </form>
    </section>
  )
}
