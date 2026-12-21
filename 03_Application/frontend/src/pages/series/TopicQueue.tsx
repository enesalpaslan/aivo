import { useState, type FormEvent } from 'react'
import { ApiError } from '../../api/client'
import {
  TOPIC_STATUS_LABELS,
  useAddTopic,
  useMoveTopic,
  useRemoveTopic,
  useSuggestTopics,
  useTopics,
  type Topic,
} from '../../api/series'
import { EmptyState, ErrorState, LoadingState } from '../../components/StateViews'
import { PROJECT_LIMITS } from '../../lib/validation'
import { Button, Card, StatusPill } from '../../ui'

const [MIN, MAX] = PROJECT_LIMITS.topic // BR-01 konu sınırları
const QUEUE_MAX = 100 // BR-15

interface QueueProps {
  seriesId: number
  stopped: boolean
  /** Sıra başarıyla değişince çağrılır. */
  onChange?: () => void
}

/** FR-17: sıradaki konular (ekle, sil, yukarı/aşağı) ve yapay zekâ konu önerisi. */
export function TopicQueue({ seriesId, stopped, onChange }: QueueProps) {
  const topics = useTopics(seriesId)
  const move = useMoveTopic(seriesId)
  const remove = useRemoveTopic(seriesId)
  const items = topics.data ?? []
  const queued = items.filter((t) => t.status === 'QUEUED')
  const listError = [move.error, remove.error].find((e) => e instanceof ApiError)
  return (
    <Card
      title={<span id="queue-title">Sıradaki konular</span>}
      description="Her paylaşım için listenin en üstündeki konudan video hazırlanır."
      actions={
        <span className="queue-count" data-testid="queue-count">
          {queued.length}/{QUEUE_MAX} konu
        </span>
      }
      className="topic-card"
    >
      {topics.isPending && <LoadingState />}
      {topics.isError && <ErrorState error={topics.error} />}
      {topics.data && items.length === 0 && (
        <EmptyState
          message={
            stopped
              ? 'Sırada konu yok.'
              : 'Henüz konu yok. Aşağıya kendin yaz veya “Konu öner” ile yapay zekâdan fikir al.'
          }
        />
      )}
      {items.length > 0 && (
        <ol className="topic-list" aria-labelledby="queue-title">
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
      {!stopped && <AddTopic seriesId={seriesId} onChange={onChange} />}
    </Card>
  )
}

function AddTopic({ seriesId, onChange }: { seriesId: number; onChange?: () => void }) {
  const add = useAddTopic(seriesId)
  const suggest = useSuggestTopics(seriesId)
  const [text, setText] = useState('')
  const [checked, setChecked] = useState(false)
  const [added, setAdded] = useState<string[]>([])

  const length = [...text.trim()].length
  const localError =
    checked && (length < MIN || length > MAX) ? `Konu ${MIN}–${MAX} karakter olmalı.` : undefined
  const addError = add.error instanceof ApiError ? add.error : null
  const shownError = localError ?? addError?.fieldMessage('text') ?? addError?.message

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

  return (
    <>
      <form className="topic-add" onSubmit={onAdd} noValidate>
        <label htmlFor="topic-text" className="field-label">
          Yeni konu
        </label>
        <textarea
          id="topic-text"
          rows={2}
          value={text}
          placeholder="Örnek: Hafta sonu için 3 pratik öneri"
          aria-invalid={shownError ? true : undefined}
          aria-describedby="topic-hint"
          onChange={(e) => {
            setText(e.target.value)
            add.reset()
          }}
        />
        <span id="topic-hint" className="field-hint">
          {length}/{MAX} karakter (en az {MIN})
        </span>
        {shownError && (
          <span className="field-error" role="alert">
            {shownError}
          </span>
        )}
        <div className="topic-add-actions">
          <Button type="submit" icon="plus" size="sm" loading={add.isPending}>
            Konu ekle
          </Button>
          <Button
            variant="secondary"
            size="sm"
            icon="sparkles"
            loading={suggest.isPending}
            onClick={() => {
              setAdded([])
              suggest.mutate()
            }}
          >
            {suggest.isPending ? 'Öneriler hazırlanıyor…' : 'Konu öner'}
          </Button>
        </div>
      </form>
      {suggest.isError && <ErrorState error={suggest.error} />}
      {suggest.data && (
        <div className="suggestions" aria-label="Konu önerileri">
          <h3 className="suggestions-title">Yapay zekânın önerileri</h3>
          {suggest.data.suggestions.length === 0 && (
            <EmptyState message="Şu an yeni bir öneri bulunamadı." />
          )}
          <ul>
            {suggest.data.suggestions.map((s) => (
              <li key={s}>
                <span>{s}</span>
                {added.includes(s) ? (
                  <StatusPill tone="success">Eklendi</StatusPill>
                ) : (
                  <Button
                    variant="secondary"
                    size="sm"
                    icon="plus"
                    disabled={add.isPending}
                    onClick={() => addSuggestion(s)}
                  >
                    Sıraya ekle
                  </Button>
                )}
              </li>
            ))}
          </ul>
        </div>
      )}
    </>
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
      <li className="topic-row is-busy">
        <span className="topic-no" aria-hidden="true">
          •
        </span>
        <span className="topic-text">{topic.text}</span>
        <StatusPill tone="progress">{TOPIC_STATUS_LABELS[topic.status]}</StatusPill>
      </li>
    )
  }
  const pos = topic.position
  return (
    <li className="topic-row">
      <span className="topic-no" aria-hidden="true">
        {pos}
      </span>
      <span className="topic-text">{topic.text}</span>
      <span className="topic-actions">
        <button
          type="button"
          className="icon-btn"
          aria-label={`Yukarı taşı: ${topic.text}`}
          disabled={disabled || pos === 1}
          onClick={() => onMove(pos - 1)}
        >
          ↑
        </button>
        <button
          type="button"
          className="icon-btn"
          aria-label={`Aşağı taşı: ${topic.text}`}
          disabled={disabled || last}
          onClick={() => onMove(pos + 1)}
        >
          ↓
        </button>
        <button
          type="button"
          className="icon-btn icon-btn-danger"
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
