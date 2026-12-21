import { useId, useState } from 'react'

/** "?" düğmesiyle açılan kısa açıklama (klavye ve ekran okuyucu uyumlu). */
export function HelpTip({ label, children }: { label: string; children: string }) {
  const [open, setOpen] = useState(false)
  const id = useId()
  return (
    <span className="helptip">
      <button
        type="button"
        className="helptip-button"
        aria-expanded={open}
        aria-controls={id}
        aria-label={`${label} hakkında bilgi`}
        onClick={() => setOpen((v) => !v)}
        onKeyDown={(e) => e.key === 'Escape' && setOpen(false)}
      >
        ?
      </button>
      {open && (
        <span id={id} role="note" className="helptip-bubble">
          {children}
        </span>
      )}
    </span>
  )
}
