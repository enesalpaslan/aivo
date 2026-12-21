import { Link } from 'react-router'
import { label, PLATFORMS } from '../../api/projects'
import {
  daysLabel,
  PAUSE_REASON_LABELS,
  SERIES_STATUS_LABELS,
  useSeriesList,
} from '../../api/series'
import { EmptyState, ErrorState, LoadingState } from '../../components/StateViews'

/** FR-16: seri listesi — durum rozeti ve sistem duraklatma nedeni. */
export function SeriesListPage() {
  const series = useSeriesList()
  return (
    <section>
      <div className="page-head">
        <h1>Seriler</h1>
        <Link className="button-link" to="/otomatik-planlar/yeni">
          Yeni seri
        </Link>
      </div>
      {series.isPending && <LoadingState />}
      {series.isError && <ErrorState error={series.error} />}
      {series.data?.length === 0 && (
        <EmptyState message="Henüz seriniz yok. Düzenli paylaşım için yeni bir seri oluşturun." />
      )}
      {!!series.data?.length && (
        <table className="list">
          <thead>
            <tr>
              <th>Seri</th>
              <th>Hesap</th>
              <th>Takvim</th>
              <th>Durum</th>
            </tr>
          </thead>
          <tbody>
            {series.data.map((s) => (
              <tr key={s.id}>
                <td>
                  <Link to={`/otomatik-planlar/${s.id}`}>{s.name}</Link>
                  <div className="field-hint">{s.pillar}</div>
                </td>
                <td>
                  {s.platform ? (
                    <>
                      {label(PLATFORMS, s.platform)} <span>{s.account_handle}</span>
                    </>
                  ) : (
                    'Hesap kaldırıldı'
                  )}
                </td>
                <td>
                  {daysLabel(s.days)} · {s.time}
                </td>
                <td>
                  <span className={`badge badge-series-${s.status.toLowerCase()}`}>
                    {SERIES_STATUS_LABELS[s.status]}
                  </span>
                  {s.pause_reason && (
                    <div className="field-hint">{PAUSE_REASON_LABELS[s.pause_reason]}</div>
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </section>
  )
}
