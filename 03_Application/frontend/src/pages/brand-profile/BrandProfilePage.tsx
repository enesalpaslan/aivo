import { useState, type FormEvent, type KeyboardEvent } from 'react'
import {
  SECTORS,
  TONES,
  useBrandProfile,
  useSaveBrandProfile,
  type BrandProfile,
} from '../../api/brandProfile'
import { ApiError } from '../../api/client'
import { label } from '../../api/projects'
import { Field } from '../../components/Field'
import { ErrorState, LoadingState } from '../../components/StateViews'
import {
  BRAND_LIMITS,
  bannedWordError,
  brandProfileErrors,
  type BrandProfileDraft,
} from '../../lib/validation'
import { Button, ButtonLink, Card, Icon, PageHeader } from '../../ui'

const count = (s: string, max: number) => `${[...s.trim()].length}/${max}`

/** FR-15a: marka profili oluşturma/güncelleme (BR-12); "Markam" ekranı (T21.4). */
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
  // İlk kayıttan sonra rehberin sıradaki adımı önerilir.
  const [firstSave] = useState(initial === null)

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
  const toneError = errors.tone ?? serverError?.fieldMessage('tone')
  return (
    <section>
      <PageHeader
        title="Markam"
        description="Bu bilgiler her videonun metninde, seslendirmesinde ve paylaşım yazısında kullanılır. İstediğin zaman değiştirebilirsin."
      />
      {initial === null && (
        <p className="state state-info brand-intro" role="note">
          <Icon name="info" />
          Videoları senin işletmene göre hazırlayabilmemiz için önce işletmeni tanıt. Yalnızca
          birkaç dakika sürer.
        </p>
      )}
      <form className="brand-layout" onSubmit={onSubmit} noValidate>
        <div className="brand-form">
          <Card title="İşletmen">
            <Field
              label="İşletmenin adı"
              name="business_name"
              message={errors.business_name}
              error={serverError}
              hint={`Videolarda bu adla anılırsın. Örnek: Moda Kahve · ${count(draft.business_name, BRAND_LIMITS.businessName[1])}`}
            >
              {(p) => (
                <input
                  {...p}
                  value={draft.business_name}
                  onChange={(e) => set('business_name')(e.target.value)}
                />
              )}
            </Field>
            <Field
              label="Ne iş yapıyorsun?"
              name="sector"
              message={errors.sector}
              error={serverError}
            >
              {(p) => (
                <select {...p} value={draft.sector} onChange={(e) => set('sector')(e.target.value)}>
                  <option value="">Seç…</option>
                  {SECTORS.map((s) => (
                    <option key={s.value} value={s.value}>
                      {s.label}
                    </option>
                  ))}
                </select>
              )}
            </Field>
          </Card>

          <Card title="Müşterilerin">
            <Field
              label="Müşterilerin kim?"
              name="audience"
              message={errors.audience}
              error={serverError}
              hint={`Kimlere ulaşmak istiyorsun? Örnek: Kahve seven üniversite öğrencileri ve genç çalışanlar · ${count(draft.audience, BRAND_LIMITS.audience[1])}`}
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
          </Card>

          <Card title="Nasıl konuşalım?" description="Videolardaki konuşma dilini seç.">
            <fieldset
              className="tone-options"
              aria-describedby={toneError ? 'tone-error' : undefined}
            >
              <legend className="visually-hidden">Nasıl konuşalım?</legend>
              {TONES.map((t) => (
                <label key={t.value} className="tone-option">
                  <input
                    type="radio"
                    name="tone"
                    value={t.value}
                    checked={draft.tone === t.value}
                    onChange={() => set('tone')(t.value)}
                    aria-invalid={toneError ? true : undefined}
                  />
                  <span className="tone-text">
                    <span className="tone-label">{t.label}</span>
                    <span className="tone-example">“{t.example}”</span>
                  </span>
                </label>
              ))}
            </fieldset>
            {toneError && (
              <p id="tone-error" className="field-error">
                {toneError}
              </p>
            )}
          </Card>

          <Card title="İnce ayarlar" description="İsteğe bağlı. Boş bırakabilirsin.">
            <Field
              label="Videonun sonundaki çağrı"
              name="cta"
              message={errors.cta}
              error={serverError}
              hint={`Videolar bu cümleyle biter. Örnek: Siparişler için profildeki linke tıkla · ${count(draft.cta, BRAND_LIMITS.ctaMax)}`}
            >
              {(p) => (
                <input {...p} value={draft.cta} onChange={(e) => set('cta')(e.target.value)} />
              )}
            </Field>
            <Field
              label="Asla kullanılmasın"
              name="banned_words"
              message={wordError}
              error={serverError}
              hint={`Videolarında ve paylaşım yazılarında geçmesini istemediğin kelimeler. Yazıp Enter'a bas (${words.length}/${BRAND_LIMITS.bannedWordsMax}).`}
            >
              {(p) => (
                <div className="tag-input">
                  <input
                    {...p}
                    value={newWord}
                    placeholder="Örnek: ucuz"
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
              <ul className="tags" aria-label="Kullanılmayacak kelimeler">
                {words.map((w) => (
                  <li key={w}>
                    {w}
                    <button
                      type="button"
                      aria-label={`${w} kelimesini kaldır`}
                      onClick={() => {
                        setWords(words.filter((x) => x !== w))
                        save.reset()
                      }}
                    >
                      <Icon name="close" size={14} />
                    </button>
                  </li>
                ))}
              </ul>
            )}
          </Card>
        </div>

        <aside className="brand-side">
          <BrandPreview draft={draft} words={words} />
          {generalError && <ErrorState error={generalError} />}
          {save.isSuccess && (
            <div className="state state-success" role="status">
              <p>Markan kaydedildi. Bundan sonraki videolar bu bilgilerle hazırlanacak.</p>
              {firstSave && (
                <ButtonLink to="/hesaplar" size="sm">
                  Sıradaki adım: Hesabını bağla
                </ButtonLink>
              )}
            </div>
          )}
          <Button type="submit" loading={save.isPending} className="brand-save">
            {save.isPending ? 'Kaydediliyor…' : 'Kaydet'}
          </Button>
        </aside>
      </form>
    </section>
  )
}

/** Kaydetmeden önce yapay zekâya ne anlatılacağının sade özeti. */
function BrandPreview({ draft, words }: { draft: BrandProfileDraft; words: string[] }) {
  const name = draft.business_name.trim()
  const audience = draft.audience.trim()
  const tone = TONES.find((t) => t.value === draft.tone)
  const cta = draft.cta.trim()
  const empty = !name && !draft.sector && !audience && !tone
  return (
    <Card title="Özet" description="Videoların bu bilgilere göre hazırlanır." as="div">
      {empty ? (
        <p className="card-empty">Soldaki alanları doldurdukça özet burada görünecek.</p>
      ) : (
        <dl className="brand-summary" data-testid="brand-preview">
          <dt>İşletme</dt>
          <dd>
            {name || '—'}
            {draft.sector && ` · ${label(SECTORS, draft.sector as BrandProfile['sector'])}`}
          </dd>
          <dt>Müşteriler</dt>
          <dd>{audience || '—'}</dd>
          <dt>Konuşma dili</dt>
          <dd>{tone ? `${tone.label} — “${tone.example}”` : '—'}</dd>
          {cta && (
            <>
              <dt>Videonun sonu</dt>
              <dd>“{cta}”</dd>
            </>
          )}
          {words.length > 0 && (
            <>
              <dt>Kullanılmayacak</dt>
              <dd>{words.join(', ')}</dd>
            </>
          )}
        </dl>
      )}
    </Card>
  )
}
