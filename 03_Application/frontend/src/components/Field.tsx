import { useId, type ReactNode } from 'react'
import type { ApiError } from '../api/client'

export interface ControlProps {
  id: string
  name: string
  'aria-invalid'?: true
  'aria-describedby'?: string
}

interface FieldProps {
  label: string
  name: string
  /** İstemci ön doğrulama mesajı (sunucu hatasından önce gelir). */
  message?: string
  /** Sunucu hatası; `fields[name]` varsa gösterilir. */
  error?: ApiError | null
  hint?: ReactNode
  children: (props: ControlProps) => ReactNode
}

/** Etiket + denetim + açıklama + hata; select/textarea gibi denetimler için. */
export function Field({ label, name, message, error, hint, children }: FieldProps) {
  const id = useId()
  const shown = message ?? error?.fieldMessage(name)
  const describedBy = [hint ? `${id}-hint` : '', shown ? `${id}-error` : '']
    .filter(Boolean)
    .join(' ')
  return (
    <div className="field">
      <label htmlFor={id}>{label}</label>
      {children({
        id,
        name,
        'aria-invalid': shown ? true : undefined,
        'aria-describedby': describedBy || undefined,
      })}
      {hint && (
        <span id={`${id}-hint`} className="field-hint">
          {hint}
        </span>
      )}
      {shown && (
        <span id={`${id}-error`} className="field-error">
          {shown}
        </span>
      )}
    </div>
  )
}
