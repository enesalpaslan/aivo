import { Icon } from './Icon'

export interface Step {
  label: string
  done?: boolean
}

/** Numaralı adım göstergesi (sihirbaz ve ilk kurulum rehberi). */
export function Stepper({ steps, current }: { steps: Step[]; current: number }) {
  return (
    <ol className="stepper" aria-label="Adımlar">
      {steps.map((step, i) => {
        const state = step.done ? 'done' : i === current ? 'current' : 'todo'
        return (
          <li
            key={step.label}
            className={`step step-${state}`}
            aria-current={i === current ? 'step' : undefined}
          >
            <span className="step-marker">
              {step.done ? <Icon name="check" size={16} /> : i + 1}
            </span>
            <span className="step-label">
              {step.label}
              {step.done && <span className="visually-hidden"> (tamamlandı)</span>}
            </span>
          </li>
        )
      })}
    </ol>
  )
}
