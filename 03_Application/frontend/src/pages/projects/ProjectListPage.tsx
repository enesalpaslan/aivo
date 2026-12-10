import { useState } from 'react'
import { Link } from 'react-router'
import { PLATFORMS, STATUS_LABELS, useProjects, type ProjectFilters } from '../../api/projects'
import { EmptyState, ErrorState, LoadingState } from '../../components/StateViews'
import { formatDateTime } from '../../lib/datetime'

const platformLabel = (value: string) => PLATFORMS.find((p) => p.value === value)?.label ?? value

/** FR-13a: proje listesi — durum, platform ve tarih filtresi; sayfa başına 20. */
export function ProjectListPage() {
  const [filters, setFilters] = useState<ProjectFilters>({ page: 1 })
  const projects = useProjects(filters)
  const set = (patch: ProjectFilters) => setFilters((f) => ({ ...f, ...patch, page: 1 }))
  const page = projects.data
  const pages = page ? Math.max(1, Math.ceil(page.total / page.page_size)) : 1

  return (
    <section>
      <div className="page-head">
        <h1>Projeler</h1>
        <Link className="button-link" to="/projeler/yeni">
          Yeni proje
        </Link>
      </div>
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
      {projects.isPending && <LoadingState />}
      {projects.isError && <ErrorState error={projects.error} />}
      {page && page.items.length === 0 && (
        <EmptyState message="Bu ölçütlere uyan proje yok. Yeni bir proje oluşturarak başlayın." />
      )}
      {page && page.items.length > 0 && (
        <>
          <table className="list">
            <thead>
              <tr>
                <th>Konu / başlık</th>
                <th>Platformlar</th>
                <th>Durum</th>
                <th>Oluşturulma</th>
              </tr>
            </thead>
            <tbody>
              {page.items.map((p) => (
                <tr key={p.id}>
                  <td>
                    <Link to={`/projeler/${p.id}`}>{p.script_title ?? p.topic}</Link>
                  </td>
                  <td>{p.target_platforms.map(platformLabel).join(', ')}</td>
                  <td>
                    <span className={`badge badge-${p.status.toLowerCase()}`}>
                      {STATUS_LABELS[p.status]}
                    </span>
                  </td>
                  <td>{formatDateTime(p.created_at)}</td>
                </tr>
              ))}
            </tbody>
          </table>
          <nav className="pager" aria-label="Sayfalar">
            <button
              type="button"
              disabled={page.page <= 1}
              onClick={() => setFilters((f) => ({ ...f, page: page.page - 1 }))}
            >
              Önceki
            </button>
            <span>
              Sayfa {page.page} / {pages} ({page.total} proje)
            </span>
            <button
              type="button"
              disabled={page.page >= pages}
              onClick={() => setFilters((f) => ({ ...f, page: page.page + 1 }))}
            >
              Sonraki
            </button>
          </nav>
        </>
      )}
    </section>
  )
}
