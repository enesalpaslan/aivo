import { Link } from 'react-router'
import { label, PLATFORMS } from '../../api/projects'
import {
  PAUSE_REASON_LABELS,
  scheduleSentence,
  SERIES_STATUS_LABELS,
  useSeriesList,
} from '../../api/series'
import { EmptyState, ErrorState, LoadingState } from '../../components/StateViews'
import { SERIES_TONE } from '../../lib/statusTone'
import { ButtonLink, Icon, PageHeader, StatusPill } from '../../ui'

/** FR-16: otomatik planlar listesi — durum, takvim cümlesi ve sistem duraklatma nedeni. */
export function SeriesListPage() {
  const series = useSeriesList()
  const list = series.data ?? []
  const hasAny = list.length > 0
  return (
    <section>
      <PageHeader
        title="Otomatik planlar"
        description="Belirlediğin günlerde, sıradaki konulardan kendiliğinden video üretip paylaşır."
        actions={
          hasAny && (
            <ButtonLink to="/otomatik-planlar/yeni" icon="plus">
              Yeni plan
            </ButtonLink>
          )
        }
      />
      {series.isPending && <LoadingState />}
      {series.isError && <ErrorState error={series.error} />}
      {series.data?.length === 0 && (
        <EmptyState
          icon="repeat"
          title="Henüz otomatik planın yok"
          message="Örneğin “Her Salı ve Cuma 18:00’de kahve ipuçları paylaş” gibi bir plan kur; videoları senin yerine hazırlayalım."
          action={
            <ButtonLink to="/otomatik-planlar/yeni" icon="plus">
              İlk planını kur
            </ButtonLink>
          }
        />
      )}
      {hasAny && (
        <ul className="plan-list">
          {list.map((s) => (
            <li key={s.id} className="plan-item" data-testid={`plan-${s.id}`}>
              <div className="plan-item-head">
                <Link to={`/otomatik-planlar/${s.id}`} className="plan-item-name">
                  {s.name}
                </Link>
                <StatusPill tone={SERIES_TONE[s.status]}>
                  {SERIES_STATUS_LABELS[s.status]}
                </StatusPill>
              </div>
              <p className="plan-item-pillar">{s.pillar}</p>
              <p className="plan-item-meta">
                <span>
                  <Icon name="calendar" size={16} /> {scheduleSentence(s.days, s.time)}
                </span>
                <span>
                  <Icon name="link" size={16} />{' '}
                  {s.platform
                    ? `${label(PLATFORMS, s.platform)} ${s.account_handle ?? ''}`
                    : 'Hesap kaldırıldı'}
                </span>
              </p>
              {s.pause_reason && (
                <p className="plan-item-warning">Durdu: {PAUSE_REASON_LABELS[s.pause_reason]}</p>
              )}
            </li>
          ))}
        </ul>
      )}
    </section>
  )
}
