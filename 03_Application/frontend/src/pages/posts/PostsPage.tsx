import { useState } from 'react'
import { Link, useSearchParams } from 'react-router'
import { usePendingApprovals } from '../../api/posts'
import { isDay, istanbulDay, weekStart } from '../../lib/calendar'
import { ButtonLink, Icon, PageHeader } from '../../ui'
import { PostCalendar } from './PostCalendar'
import { PostList } from './PostList'

type View = 'takvim' | 'liste'

/** "Paylaşımlar": haftalık takvim (varsayılan) ve filtreli liste (FR-13a, FR-11). */
export function PostsPage() {
  const [params, setParams] = useSearchParams()
  const view: View = params.get('gorunum') === 'liste' ? 'liste' : 'takvim'
  // Bugün sayfa açılışında bir kez okunur (render saf kalsın).
  const [today] = useState(() => istanbulDay(new Date()))
  const hafta = params.get('hafta')
  const week = weekStart(isDay(hafta) ? hafta : today)

  const switchTo = (next: View) => {
    const p = new URLSearchParams(params)
    if (next === 'liste') p.set('gorunum', 'liste')
    else p.delete('gorunum')
    return `?${p.toString()}`
  }

  return (
    <section>
      <PageHeader
        title="Paylaşımlar"
        description="Zamanlanmış ve geçmiş paylaşımların. Bir paylaşımı açıp ayrıntısını görebilir, zamanını değiştirebilir veya iptal edebilirsin."
      />
      <ApprovalsNotice />
      <nav className="segmented" aria-label="Görünüm">
        <Link
          to={switchTo('takvim')}
          aria-current={view === 'takvim' ? 'page' : undefined}
          className="segmented-item"
        >
          <Icon name="calendar" size={16} /> Takvim
        </Link>
        <Link
          to={switchTo('liste')}
          aria-current={view === 'liste' ? 'page' : undefined}
          className="segmented-item"
        >
          <Icon name="list" size={16} /> Liste
        </Link>
      </nav>
      {view === 'takvim' ? (
        <PostCalendar
          week={week}
          today={today}
          onWeek={(day) => {
            const p = new URLSearchParams(params)
            p.set('hafta', day)
            setParams(p)
          }}
        />
      ) : (
        <PostList />
      )}
    </section>
  )
}

/** Otomatik planların kontrolünü bekleyen videolar varsa üstte uyarı (FR-19a). */
function ApprovalsNotice() {
  const pending = usePendingApprovals()
  const count = pending.data?.total ?? 0
  if (count === 0) return null
  return (
    <div className="approvals-notice" role="status">
      <Icon name="bell" />
      <p>
        <strong>{count} video kontrolünü bekliyor.</strong> Paylaşım saatinden en geç 60 dakika önce
        onaylamazsan paylaşılmaz.
      </p>
      <ButtonLink to="/paylasimlar/kontrol" size="sm">
        Kontrol et
      </ButtonLink>
    </div>
  )
}
