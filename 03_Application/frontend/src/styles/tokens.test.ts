/// <reference types="node" />
import { describe, expect, it } from 'vitest'
import { readFileSync } from 'node:fs'
import { resolve } from 'node:path'

// Vitest CSS içe aktarımlarını boşaltır; dosya doğrudan okunur.
const tokensCss = readFileSync(resolve(__dirname, 'tokens.css'), 'utf8')

/** tokens.css içindeki `--ad: #rrggbb` değerleri. */
function tokens(): Record<string, string> {
  const out: Record<string, string> = {}
  for (const m of tokensCss.matchAll(/--([\w-]+):\s*(#[0-9a-fA-F]{6})\s*;/g)) out[m[1]] = m[2]
  return out
}

function luminance(hex: string): number {
  const [r, g, b] = [1, 3, 5].map((i) => {
    const c = parseInt(hex.slice(i, i + 2), 16) / 255
    return c <= 0.03928 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4
  })
  return 0.2126 * r + 0.7152 * g + 0.0722 * b
}

function contrast(a: string, b: string): number {
  const [hi, lo] = [luminance(a), luminance(b)].sort((x, y) => y - x)
  return (hi + 0.05) / (lo + 0.05)
}

const t = tokens()

// NFR-11: metin/zemin çiftleri WCAG AA (≥ 4.5:1).
const PAIRS: [fg: string, bg: string][] = [
  ['text', 'surface'],
  ['text', 'bg'],
  ['text-strong', 'surface'],
  ['muted', 'surface'],
  ['muted', 'bg'],
  ['muted', 'surface-muted'],
  ['on-primary', 'primary'],
  ['on-primary', 'primary-hover'],
  ['primary', 'surface'],
  ['primary-text', 'primary-soft'],
  ['success-text', 'success-soft'],
  ['warning-text', 'warning-soft'],
  ['danger-text', 'danger-soft'],
  ['danger-text', 'surface'],
  ['info-text', 'info-soft'],
  ['neutral-text', 'neutral-soft'],
  ['neutral-text', 'surface-muted'],
]

describe('tasarım belirteçleri — kontrast (NFR-11)', () => {
  it.each(PAIRS)('--%s / --%s ≥ 4.5:1', (fg, bg) => {
    expect(t[fg], fg).toBeDefined()
    expect(t[bg], bg).toBeDefined()
    expect(contrast(t[fg], t[bg])).toBeGreaterThanOrEqual(4.5)
  })

  it('beyaz yazılı tehlike düğmesi ≥ 4.5:1', () => {
    expect(contrast('#ffffff', t.danger)).toBeGreaterThanOrEqual(4.5)
  })

  it('kontrast hesabı bilinen değerleri verir', () => {
    expect(contrast('#000000', '#ffffff')).toBeCloseTo(21, 0)
    expect(contrast('#777777', '#ffffff')).toBeCloseTo(4.48, 1)
  })
})
