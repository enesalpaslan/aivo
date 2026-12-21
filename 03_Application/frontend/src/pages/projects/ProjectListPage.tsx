import { useState } from 'react'
import { Link } from 'react-router'
import { PLATFORMS, STATUS_LABELS, useProjects, type ProjectFilters } from '../../api/projects'
import { EmptyState, ErrorState, LoadingState } from '../../components/StateViews'
import { formatDateTime } from '../../lib/datetime'
import { PROJECT_TONE } from '../../lib/statusTone'
import { Badge, Button, ButtonLink, Icon, PageHeader, StatusPill } from '../../ui'

const platformLabel = (value: string) => PLATFORMS.find((p) => p.value === value)?.label ?? value

/** FR-13a: "Videolarım" — durum, platform ve tarih filtresi; sayfa başına 20. */
export function ProjectListPage() {
  const [filters, setFilters] = useState<ProjectFilters>({ page: 1 })
  const projects = useProjects(filters)
  const set = (patch: ProjectFilters) => setFilters((f) => ({ ...f, ...patch, page: 1 }))
  const page = projects.data
  const pages = page ? Math.max(1, Math.ceil(page.total / page.page_size)) : 1
  const filtered = Boolean(
    filters.status || filters.platform || filters.created_from || filters.created_to,
  )

  // Hiç videosu olmayan kullanıcıya boş filtre gösterme; ilk videoya yönlendir.
  const showFilters = filtered || (page?.total ?? 0) > 0

  return (
    <section>
      <PageHeader
        title="Videolarım"
        description="Hazırladığın tüm videolar. Birini açıp metnini düzenleyebilir, oluşturabilir ve paylaşabilirsin."
        actions={
          <ButtonLink to="/videolar/yeni" icon="plus">
            Yeni video
          </ButtonLink>
        }
      />
      {showFilters && (
        <form className="filters" aria-label="Filtreler" onSubmit={(e) => e.preventDefault()}>
          <label>
            Durum
            <select
              value={filters.status ?? ''}
              onChange={(e) => set({ status: e.target.value as ProjectFilters['status'] })}
            >
              <option value="">Tümü</option>
              {Object.entries(STATUS_LABELS).map(([value, text]) => (
                <option key={value} value={value}>
                  {text}
                </option>
              ))}
            </select>
          </label>
          <label>
            Platform
            <select
              value={filters.platform ?? ''}
              onChange={(e) => set({ platform: e.target.value as ProjectFilters['platform'] })}
            >
              <option value="">Tümü</option>
              {PLATFORMS.map((p) => (
                <option key={p.value} value={p.value}>
                  {p.label}
                </option>
              ))}
            </select>
          </label>
          <label>
            Başlangıç tarihi
            <input
              type="date"
              value={filters.created_from ?? ''}
              onChange={(e) => set({ created_from: e.target.value })}
            />
          </label>
          <label>
            Bitiş tarihi
            <input
              type="date"
              value={filters.created_to ?? ''}
              onChange={(e) => set({ created_to: e.target.value })}
            />
          </label>
        </form>
      )}
      {projects.isPending && <LoadingState />}
      {projects.isError && <ErrorState error={projects.error} />}
      {page &&
        page.items.length === 0 &&
        (filtered ? (
          <EmptyState
            title="Bu seçimlere uyan video yok"
            message="Filtreleri değiştirerek tekrar dene."
            icon="video"
            action={
              <Button variant="secondary" onClick={() => setFilters({ page: 1 })}>
                Filtreleri temizle
              </Button>
            }
          />
        ) : (
          <EmptyState
            title="Henüz videon yok"
            message="Konusunu yaz; metni, sesi ve görüntüleri yapay zekâ hazırlasın. İlk videon birkaç dakikada hazır."
            icon="video"
            action={
              <ButtonLink to="/videolar/yeni" icon="plus">
                İlk videonu oluştur
              </ButtonLink>
            }
          />
        ))}
      {page && page.items.length > 0 && (
        <>
          <ul className="video-list" aria-label="Videolar">
            {page.items.map((p) => (
              <li key={p.id} className="video-item">
                <span className="video-item-icon" aria-hidden="true">
                  <Icon name="video" />
                </span>
                <div className="video-item-body">
                  <Link to={`/videolar/${p.id}`} className="video-item-title">
                    {p.script_title ?? p.topic}
                  </Link>
                  <div className="video-item-meta">
                    {p.target_platforms.map((pl) => (
                      <Badge key={pl}>{platformLabel(pl)}</Badge>
                    ))}
                    <span>{formatDateTime(p.created_at)}</span>
                  </div>
                </div>
                <StatusPill tone={PROJECT_TONE[p.status]}>{STATUS_LABELS[p.status]}</StatusPill>
              </li>
            ))}
          </ul>
          {pages > 1 && (
            <nav className="pager" aria-label="Sayfalar">
              <Button
                variant="secondary"
                size="sm"
                disabled={page.page <= 1}
                onClick={() => setFilters((f) => ({ ...f, page: page.page - 1 }))}
              >
                Önceki
              </Button>
              <span>
                Sayfa {page.page} / {pages} ({page.total} video)
              </span>
              <Button
                variant="secondary"
                size="sm"
                disabled={page.page >= pages}
                onClick={() => setFilters((f) => ({ ...f, page: page.page + 1 }))}
              >
                Sonraki
              </Button>
            </nav>
          )}
        </>
      )}
    </section>
  )
}
