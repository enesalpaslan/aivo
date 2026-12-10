import { useId, type InputHTMLAttributes } from 'react'
import type { ApiError } from '../api/client'

interface FormFieldProps extends InputHTMLAttributes<HTMLInputElement> {
  label: string
  name: string
  /** Sunucudan gelen hata; `fields[name]` varsa alanın yanında gösterilir. */
  error?: ApiError | null
  /** İstemci tarafı ön doğrulama mesajı; sunucu hatasından önce gelir. */
  message?: string
  /** Alanın altında her zaman görünen kısa açıklama. */
  hint?: string
}

export function FormField({ label, name, error, message, hint, ...inputProps }: FormFieldProps) {
  const id = useId()
  const shown = message ?? error?.fieldMessage(name)
  const errorId = `${id}-error`
  const hintId = `${id}-hint`
  const describedBy = [hint ? hintId : '', shown ? errorId : ''].filter(Boolean).join(' ')
  return (
    <div className="field">
      <label htmlFor={id}>{label}</label>
      <input
        id={id}
        name={name}
        aria-invalid={shown ? true : undefined}
        aria-describedby={describedBy || undefined}
        {...inputProps}
      />
      {hint && (
        <span id={hintId} className="field-hint">
          {hint}
        </span>
      )}
      {shown && (
        <span id={errorId} className="field-error">
          {shown}
        </span>
      )}
    </div>
  )
}
