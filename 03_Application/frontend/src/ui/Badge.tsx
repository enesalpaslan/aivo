import type { ReactNode } from 'react'

/** Küçük bilgi etiketi (plan adı, platform, "Deneme" vb.). Durum için `StatusPill`. */
export function Badge({
  children,
  tone = 'neutral',
}: {
  children: ReactNode
  tone?: 'neutral' | 'primary'
}) {
  return <span className={tone === 'primary' ? 'chip chip-primary' : 'chip'}>{children}</span>
}
