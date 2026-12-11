import { useState } from 'react'
import { Link, useParams } from 'react-router'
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
import { ErrorState, LoadingState } from '../../components/StateViews'
import { formatDateTime } from '../../lib/datetime'
import { CaptionEditor } from './CaptionEditor'
import { ManualScriptForm } from './ManualScriptForm'
import { RenderPanel } from './RenderPanel'
import { SchedulePostPanel } from './SchedulePostPanel'
import { ScriptEditor } from './ScriptEditor'

const CAN_GENERATE = ['DRAFT', 'SCRIPT_READY']
const CAN_EDIT = ['SCRIPT_READY', 'RENDERED', 'RENDER_FAILED']

/** Proje detayı: bilgiler, senaryo üretme/girme (FR-06) ve düzenleme (FR-07). */
export function ProjectDetailPage() {
  const id = Number(useParams().id)
  const project = useProject(id)
  if (project.isPending) return <LoadingState />
  if (project.isError) return <ErrorState error={project.error} />
  return <ProjectDetail project={project.data} />
}

function ProjectDetail({ project }: { project: Project }) {
  const generate = useGenerateScript(project.id)
  const [manual, setManual] = useState(false)
  const [savedAt, setSavedAt] = useState<string>()
  const hasScript = project.scenes.length > 0

  return (
    <section>
      <p>
        <Link to="/projeler">← Projeler</Link>
      </p>
      <div className="page-head">
        <h1>{project.script_title ?? project.topic}</h1>
        <span className={`badge badge-${project.status.toLowerCase()}`} data-testid="status">
          {STATUS_LABELS[project.status]}
        </span>
      </div>
      <dl className="facts">
        <dt>Konu</dt>
        <dd>{project.topic}</dd>
        <dt>Platformlar</dt>
        <dd>{project.target_platforms.map((p) => label(PLATFORMS, p)).join(', ')}</dd>
        <dt>Dil / ses</dt>
        <dd>
          {label(LANGUAGES, project.language)} / {label(VOICES, project.voice)}
        </dd>
        <dt>Görsel stil</dt>
        <dd>{label(VISUAL_STYLES, project.visual_style)}</dd>
        <dt>Hedef süre</dt>
        <dd>{project.target_duration} sn</dd>
        <dt>Oluşturulma</dt>
        <dd>{formatDateTime(project.created_at)}</dd>
      </dl>

      {project.status !== 'DRAFT' && <RenderPanel project={project} />}

      {CAN_GENERATE.includes(project.status) && (
        <div className="actions">
          <button
            type="button"
            disabled={generate.isPending}
            onClick={() => {
              setManual(false)
              generate.mutate()
            }}
          >
            {generate.isPending
              ? 'Senaryo üretiliyor…'
              : hasScript
                ? 'AI ile yeniden üret'
                : 'AI ile senaryo üret'}
          </button>
          <button
            type="button"
            className="secondary"
            aria-expanded={manual}
            onClick={() => {
              generate.reset()
              setManual(!manual)
            }}
          >
            Kendi senaryomu gir
          </button>
        </div>
      )}
      {generate.isError && <ErrorState error={generate.error} />}
      {manual && <ManualScriptForm projectId={project.id} onDone={() => setManual(false)} />}

      {savedAt !== undefined && savedAt !== project.updated_at && (
        <p className="state state-success" role="status">
          Senaryo kaydedildi.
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
      {hasScript && !manual && project.status !== 'DRAFT' && <CaptionEditor project={project} />}
      {project.status === 'RENDERED' && <SchedulePostPanel project={project} />}
      {!hasScript && !manual && (
        <p className="state state-empty">
          Bu projenin henüz senaryosu yok. Yapay zekâyla üretin ya da kendiniz yazın.
        </p>
      )}
    </section>
  )
}
