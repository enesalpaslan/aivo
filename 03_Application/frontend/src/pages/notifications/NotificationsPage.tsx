import { useState } from 'react'
import { Link } from 'react-router'
import {
  NOTIFICATION_LABELS,
  notificationLink,
  useMarkRead,
  useNotifications,
  type AppNotification,
} from '../../api/notifications'
import { EmptyState, ErrorState, LoadingState } from '../../components/StateViews'
import { formatDateTime } from '../../lib/datetime'

/** FR-13b, c: bildirimler (en yeni önce, 20'lik sayfa), ilgili kayda bağlantı, okundu. */
export function NotificationsPage() {
  const [page, setPage] = useState(1)
  const list = useNotifications(page)
  const markRead = useMarkRead()
  const data = list.data
  const pages = data ? Math.max(1, Math.ceil(data.total / data.page_size)) : 1
  return (
    <section>
      <h1>Bildirimler</h1>
      {data && <p>Okunmamış bildirim: {data.unread_count}</p>}
      {list.isPending && <LoadingState />}
      {list.isError && <ErrorState error={list.error} />}
      {markRead.isError && <ErrorState error={markRead.error} />}
      {data?.items.length === 0 && <EmptyState message="Henüz bildirim yok." />}
      {data && data.items.length > 0 && (
        <>
          <ul className="notification-list" aria-label="Bildirim listesi">
            {data.items.map((n) => (
              <Item key={n.id} n={n} onRead={() => markRead.mutate(n.id)} />
            ))}
          </ul>
          <div className="pager">
            <button
              type="button"
              className="secondary"
              disabled={page <= 1}
              onClick={() => setPage(page - 1)}
            >
              Önceki
            </button>
            <span>
              Sayfa {page} / {pages}
            </span>
            <button
              type="button"
              className="secondary"
              disabled={page >= pages}
              onClick={() => setPage(page + 1)}
            >
              Sonraki
            </button>
          </div>
        </>
      )}
    </section>
  )
}

function Item({ n, onRead }: { n: AppNotification; onRead: () => void }) {
  const unread = n.read_at === null
  return (
    <li className={unread ? 'unread' : undefined} data-testid={`notification-${n.id}`}>
      <span className="when">{formatDateTime(n.created_at)}</span>{' '}
      <Link to={notificationLink(n)} onClick={unread ? onRead : undefined}>
        {NOTIFICATION_LABELS[n.type]}
      </Link>
      {unread && (
        <button type="button" className="link-button" onClick={onRead}>
          Okundu işaretle
        </button>
      )}
    </li>
  )
}
