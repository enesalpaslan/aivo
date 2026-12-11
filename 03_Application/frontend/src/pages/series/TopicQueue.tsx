import { useState, type FormEvent } from 'react'
import { ApiError } from '../../api/client'
import {
  useAddTopic,
  useMoveTopic,
  useRemoveTopic,
  useSuggestTopics,
  useTopics,
  type Topic,
} from '../../api/series'
import { EmptyState, ErrorState, LoadingState } from '../../components/StateViews'
import { PROJECT_LIMITS } from '../../lib/validation'

const [MIN, MAX] = PROJECT_LIMITS.topic // BR-01 konu sınırları
const QUEUE_MAX = 100 // BR-15

/** FR-17: konu kuyruğu (ekle, sil, yukarı/aşağı) ve AI konu önerisi. */
interface QueueProps {
  seriesId: number
  stopped: boolean
  /** Kuyruk başarıyla değişince çağrılır. */
  onChange?: () => void
}

export function TopicQueue({ seriesId, stopped, onChange }: QueueProps) {
  const topics = useTopics(seriesId)
  const add = useAddTopic(seriesId)
  const move = useMoveTopic(seriesId)
  const remove = useRemoveTopic(seriesId)
  const suggest = useSuggestTopics(seriesId)
  const [text, setText] = useState('')
  const [checked, setChecked] = useState(false)
  const [added, setAdded] = useState<string[]>([])

  const length = [...text.trim()].length
  const localError =
    checked && (length < MIN || length > MAX) ? `Konu ${MIN}–${MAX} karakter olmalı.` : undefined
  const addError = add.error instanceof ApiError ? add.error : null
  const shownError = localError ?? addError?.fieldMessage('text') ?? addError?.message
  const listError = [move.error, remove.error].find((e) => e instanceof ApiError)

  function onAdd(event: FormEvent) {
    event.preventDefault()
    setChecked(true)
    if (length < MIN || length > MAX) return
    add.mutate(text.trim(), {
      onSuccess: () => {
        setText('')
        setChecked(false)
        onChange?.()
      },
    })
  }

  function addSuggestion(s: string) {
    add.mutate(s, {
      onSuccess: () => {
        setAdded((a) => [...a, s])
        onChange?.()
      },
    })
  }

  const items = topics.data ?? []
  const queued = items.filter((t) => t.status === 'QUEUED')
  return (
    <section aria-labelledby="queue-title">
      <h2 id="queue-title">
        Konu kuyruğu{' '}
        <span className="field-hint">
          ({queued.length}/{QUEUE_MAX})
        </span>
      </h2>
      {topics.isPending && <LoadingState />}
      {topics.isError && <ErrorState error={topics.error} />}
      {topics.data && items.length === 0 && (
        <EmptyState message="Kuyruk boş. Seriyi aktifleştirmek için en az bir konu ekleyin." />
      )}
      {items.length > 0 && (
        <ol className="topic-queue">
          {items.map((t) => (
            <TopicRow
              key={t.id}
              topic={t}
              last={t.position === queued.length}
              disabled={stopped || move.isPending || remove.isPending}
              onMove={(position) =>
                move.mutate({ topicId: t.id, position }, { onSuccess: onChange })
              }
              onRemove={() => remove.mutate(t.id, { onSuccess: onChange })}
            />
          ))}
        </ol>
      )}
      {listError && <ErrorState error={listError} />}
      {!stopped && (
        <>
          <form className="topic-add" onSubmit={onAdd} noValidate>
            <label htmlFor="topic-text">Yeni konu</label>
            <textarea
              id="topic-text"
              rows={2}
              value={text}
              aria-invalid={shownError ? true : undefined}
              onChange={(e) => {
                setText(e.target.value)
                add.reset()
              }}
            />
            <span className="field-hint">
              {length}/{MAX} — en az {MIN} karakter
            </span>
            {shownError && (
              <span className="field-error" role="alert">
                {shownError}
              </span>
            )}
            <div className="actions">
              <button type="submit" disabled={add.isPending}>
                Konu ekle
              </button>
              <button
                type="button"
                className="secondary"
                disabled={suggest.isPending}
                onClick={() => {
                  setAdded([])
                  suggest.mutate()
                }}
              >
                {suggest.isPending ? 'Öneriler hazırlanıyor…' : 'Konu öner'}
              </button>
            </div>
          </form>
          {suggest.isError && <ErrorState error={suggest.error} />}
          {suggest.data && (
            <div className="suggestions" aria-label="Konu önerileri">
              <h3>Öneriler</h3>
              {suggest.data.suggestions.length === 0 && (
                <EmptyState message="Şu an yeni bir öneri bulunamadı." />
              )}
              <ul>
                {suggest.data.suggestions.map((s) => (
                  <li key={s}>
                    <span>{s}</span>
                    {added.includes(s) ? (
                      <span className="field-hint">Eklendi</span>
                    ) : (
                      <button
                        type="button"
                        className="secondary"
                        disabled={add.isPending}
                        onClick={() => addSuggestion(s)}
                      >
                        Kuyruğa ekle
                      </button>
                    )}
                  </li>
                ))}
              </ul>
            </div>
          )}
        </>
      )}
    </section>
  )
}

interface RowProps {
  topic: Topic
  last: boolean
  disabled: boolean
  onMove: (position: number) => void
  onRemove: () => void
}

function TopicRow({ topic, last, disabled, onMove, onRemove }: RowProps) {
  if (topic.position === null) {
    return (
      <li className="topic in-progress">
        <span>{topic.text}</span> <span className="badge">Üretimde</span>
      </li>
    )
  }
  const pos = topic.position
  return (
    <li className="topic">
      <span>{topic.text}</span>
      <span className="topic-actions">
        <button
          type="button"
          className="secondary"
          aria-label={`Yukarı taşı: ${topic.text}`}
          disabled={disabled || pos === 1}
          onClick={() => onMove(pos - 1)}
        >
          ↑
        </button>
        <button
          type="button"
          className="secondary"
          aria-label={`Aşağı taşı: ${topic.text}`}
          disabled={disabled || last}
          onClick={() => onMove(pos + 1)}
        >
          ↓
        </button>
        <button
          type="button"
          className="danger"
          aria-label={`Sil: ${topic.text}`}
          disabled={disabled}
          onClick={onRemove}
        >
          Sil
        </button>
      </span>
    </li>
  )
}
