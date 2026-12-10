import { useId, type InputHTMLAttributes } from 'react'
import type { ApiError } from '../api/client'

interface FormFieldProps extends InputHTMLAttributes<HTMLInputElement> {
  label: string
  name: string
  /** Sunucudan gelen hata; `fields[name]` varsa alanın yanında gösterilir. */
  error?: ApiError | null
}

export function FormField({ label, name, error, ...inputProps }: FormFieldProps) {
  const id = useId()
  const message = error?.fieldMessage(name)
  const errorId = `${id}-error`
  return (
    <div className="field">
      <label htmlFor={id}>{label}</label>
      <input
        id={id}
        name={name}
        aria-invalid={message ? true : undefined}
        aria-describedby={message ? errorId : undefined}
        {...inputProps}
      />
      {message && (
        <span id={errorId} className="field-error">
          {message}
        </span>
      )}
    </div>
  )
}
