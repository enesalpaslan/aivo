import { useState } from 'react'
import { useParams } from 'react-router'
import {
  LANGUAGES,
  PLATFORMS,
  STATUS_LABELS,
  VISUAL_STYLES,
  VOICES,
  label,
  useGenerateScript,
  useProject,
  type Project,
} from '../../api/projects'
import { ErrorState, LoadingState, PageLoadError } from '../../components/StateViews'
import { formatDateTime } from '../../lib/datetime'
import { PROJECT_TONE } from '../../lib/statusTone'
import { Button, Card, Icon, PageHeader, StatusPill, Stepper } from '../../ui'
import { CaptionEditor } from './CaptionEditor'
import { ManualScriptForm } from './ManualScriptForm'
import { RenderPanel } from './RenderPanel'
import { SchedulePostPanel } from './SchedulePostPanel'
import { ScriptEditor } from './ScriptEditor'
import { VIDEO_STEPS, currentVideoStep } from './videoSteps'

const CAN_GENERATE = ['DRAFT', 'SCRIPT_READY']
const CAN_EDIT = ['SCRIPT_READY', 'RENDERED', 'RENDER_FAILED']
/** Paylaşım yazısı yalnızca düzenlenebildiği durumlarda gösterilir (FR-09). */
const CAN_CAPTION = ['SCRIPT_READY', 'RENDERED']
/** Video oluşturma başladıktan sonra video paneli metinden önce gelir. */
const VIDEO_FIRST = ['RENDERING', 'RENDERED', 'RENDER_FAILED']

/** Video ayrıntısı: adım göstergesi, "şimdi ne yapmalısın?" ve adımlara göre paneller (FR-06…FR-10). */
export function ProjectDetailPage() {
  const id = Number(useParams().id)
  const project = useProject(id)
  if (project.isPending) return <LoadingState />
  if (project.isError)
    return <PageLoadError error={project.error} backTo="/videolar" backLabel="Videolarıma dön" />
  return <ProjectDetail project={project.data} />
}

interface NextAction {
  title: string
  text: string
  /** Uzun sayfada ilgili bölüme kaydıran düğme. */
  jump?: { target: string; label: string }
}

function nextAction(project: Project, step: number): NextAction {
  switch (project.status) {
    case 'DRAFT':
      return {
        title: 'Videonun metnini hazırla',
        text: 'Yapay zekâ markana uygun, sahnelere bölünmüş bir metin yazsın ya da metni kendin yaz.',
      }
    case 'SCRIPT_READY':
      return {
        title: 'Metni oku, beğendiysen videoyu oluştur',
        text: 'Her sahnede seslendirilecek cümleyi ve ekranda görünecek şeyi değiştirebilirsin. Hazırsan aşağıdan videoyu oluştur.',
        jump: { target: 'video-step', label: 'Videoyu oluşturmaya geç' },
      }
    case 'RENDERING':
      return {
        title: 'Video hazırlanıyor',
        text: 'Bu birkaç dakika sürer. Sayfadan ayrılabilirsin; video hazır olunca bildirim gelir.',
      }
    case 'RENDER_FAILED':
      return {
        title: 'Video oluşturulamadı',
        text: 'Nedenini aşağıda görebilirsin. Gerekirse metni düzenleyip videoyu yeniden oluştur.',
      }
    case 'RENDERED':
      return step === 5
        ? {
            title: 'Her şey hazır, paylaşma zamanı',
            text: 'Videonu hangi hesapta ve ne zaman paylaşacağını seç.',
            jump: { target: 'share-step', label: 'Paylaşıma geç' },
          }
        : {
            title: 'Videon hazır! İzle ve paylaşım yazısını hazırla',
            text: 'Videonun altında görünecek yazıyı ve etiketleri yapay zekâ önerebilir; sonra paylaşımı zamanla.',
            jump: { target: 'caption-step', label: 'Paylaşım yazısına geç' },
          }
  }
}

function ProjectDetail({ project }: { project: Project }) {
  const generate = useGenerateScript(project.id)
  const [manual, setManual] = useState(false)
  const [savedAt, setSavedAt] = useState<string>()
  const hasScript = project.scenes.length > 0
  const step = currentVideoStep(project)
  const action = nextAction(project, step)
  const jump = action.jump
  const videoFirst = VIDEO_FIRST.includes(project.status)

  const script = (
    <Card
      title="Video metni"
      description={
        hasScript
          ? undefined
          : 'Metin sahnelere bölünür: her sahnede seslendirilecek cümle ve ekranda görünecek görüntü.'
      }
    >
      {CAN_GENERATE.includes(project.status) && (
        <div className="actions">
          <Button
            icon="sparkles"
            variant={hasScript ? 'secondary' : 'primary'}
            loading={generate.isPending}
            onClick={() => {
              setManual(false)
              generate.mutate()
            }}
          >
            {generate.isPending
              ? 'Metin yazılıyor…'
              : hasScript
                ? 'Yapay zekâ yeniden yazsın'
                : 'Yapay zekâ yazsın'}
          </Button>
          <Button
            variant="secondary"
            aria-expanded={manual}
            onClick={() => {
              generate.reset()
              setManual(!manual)
            }}
          >
            Kendim yazacağım
          </Button>
        </div>
      )}
      {generate.isError && <ErrorState error={generate.error} />}
      {manual && <ManualScriptForm projectId={project.id} onDone={() => setManual(false)} />}
      {savedAt !== undefined && savedAt !== project.updated_at && (
        <p className="state state-success" role="status">
          Video metni kaydedildi.
        </p>
      )}
      {hasScript && !manual && (
        <ScriptEditor
          onSaved={() => setSavedAt(project.updated_at)}
          key={project.updated_at}
          project={project}
          editable={CAN_EDIT.includes(project.status)}
        />
      )}
    </Card>
  )

  return (
    <section className="video-detail">
      <PageHeader
        title={project.script_title ?? project.topic}
        back={{ to: '/videolar', label: 'Videolarım' }}
        status={
          <span data-testid="status">
            <StatusPill tone={PROJECT_TONE[project.status]}>
              {STATUS_LABELS[project.status]}
            </StatusPill>
          </span>
        }
      />
      <Stepper steps={VIDEO_STEPS.map((label, i) => ({ label, done: i < step }))} current={step} />
      <section className="next-action" aria-label="Şimdi ne yapmalısın?">
        <span className="next-action-icon" aria-hidden="true">
          <Icon name="info" />
        </span>
        <div>
          <p className="next-action-kicker">Şimdi ne yapmalısın?</p>
          <p className="next-action-title">{action.title}</p>
          <p className="next-action-text">{action.text}</p>
          {jump && (
            <Button
              size="sm"
              className="next-action-jump"
              onClick={() =>
                document
                  .getElementById(jump.target)
                  ?.scrollIntoView?.({ behavior: 'smooth', block: 'start' })
              }
            >
              {jump.label} ↓
            </Button>
          )}
        </div>
      </section>

      {!videoFirst && script}
      {project.status !== 'DRAFT' && (
        <div id="video-step" className="step-anchor">
          <RenderPanel project={project} />
        </div>
      )}
      {hasScript && !manual && CAN_CAPTION.includes(project.status) && (
        <div id="caption-step" className="step-anchor">
          <CaptionEditor project={project} />
        </div>
      )}
      {project.status === 'RENDERED' && (
        <div id="share-step" className="step-anchor">
          <SchedulePostPanel project={project} />
        </div>
      )}
      {videoFirst && script}

      <details className="card video-facts">
        <summary>Video ayarları</summary>
        <dl className="facts">
          <dt>Video ne hakkında?</dt>
          <dd>{project.topic}</dd>
          <dt>Nerede paylaşılacak?</dt>
          <dd>{project.target_platforms.map((p) => label(PLATFORMS, p)).join(', ')}</dd>
          <dt>Video dili</dt>
          <dd>{label(LANGUAGES, project.language)}</dd>
          <dt>Seslendiren</dt>
          <dd>{label(VOICES, project.voice)}</dd>
          <dt>Görüntü tarzı</dt>
          <dd>{label(VISUAL_STYLES, project.visual_style)}</dd>
          <dt>Video uzunluğu</dt>
          <dd>{project.target_duration} saniye</dd>
          <dt>Oluşturulma</dt>
          <dd>{formatDateTime(project.created_at)}</dd>
        </dl>
      </details>
    </section>
  )
}
