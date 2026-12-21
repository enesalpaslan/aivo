import { ButtonLink, Icon } from '../../ui'

export interface GuideStep {
  title: string
  description: string
  to: string
  action: string
  done: boolean
  /** Adım henüz başlatılamıyorsa düğme yerine gösterilen açıklama. */
  blockedHint?: string
}

/** İlk kurulum rehberi (FR-25b): 3 adım, tamamlanma durumu, sıradaki adım vurgulu. */
export function SetupGuide({ steps }: { steps: GuideStep[] }) {
  const doneCount = steps.filter((s) => s.done).length
  const current = steps.findIndex((s) => !s.done)
  return (
    <section className="card setup-guide" aria-labelledby="setup-guide-title">
      <header className="setup-guide-head">
        <div>
          <h2 id="setup-guide-title" className="card-title">
            Başlarken: {steps.length} adımda ilk videon
          </h2>
          <p className="card-description">
            {doneCount} / {steps.length} adım tamamlandı
          </p>
        </div>
        <div
          className="meter setup-guide-meter"
          role="progressbar"
          aria-label="Kurulum ilerlemesi"
          aria-valuemin={0}
          aria-valuemax={steps.length}
          aria-valuenow={doneCount}
        >
          <span style={{ width: `${(doneCount / steps.length) * 100}%` }} />
        </div>
      </header>
      <ol className="guide-steps">
        {steps.map((step, i) => {
          const state = step.done ? 'done' : i === current ? 'current' : 'todo'
          return (
            <li key={step.title} className={`guide-step guide-step-${state}`}>
              <span className="guide-marker" aria-hidden="true">
                {step.done ? <Icon name="check" size={18} /> : i + 1}
              </span>
              <div className="guide-body">
                <h3>
                  {step.title}
                  {step.done && <span className="visually-hidden"> (tamamlandı)</span>}
                </h3>
                <p>{step.description}</p>
              </div>
              <div className="guide-action">
                {step.done ? (
                  <span className="guide-done">Tamamlandı</span>
                ) : step.blockedHint ? (
                  <span className="field-hint">{step.blockedHint}</span>
                ) : (
                  <ButtonLink
                    to={step.to}
                    variant={i === current ? 'primary' : 'secondary'}
                    size="sm"
                  >
                    {step.action}
                  </ButtonLink>
                )}
              </div>
            </li>
          )
        })}
      </ol>
    </section>
  )
}
