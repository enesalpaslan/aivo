import { useState } from 'react'
import { Link } from 'react-router'
import {
  NOTIFICATION_LABELS,
  NOTIFICATION_TONE,
  notificationLink,
  useMarkRead,
  useNotifications,
  type AppNotification,
} from '../../api/notifications'
import { EmptyState, ErrorState, LoadingState } from '../../components/StateViews'
import { formatDateTime } from '../../lib/datetime'
import { Button, Icon, PageHeader, type IconName } from '../../ui'

const TONE_ICON: Record<'success' | 'danger' | 'warning', IconName> = {
  success: 'check',
  danger: 'close',
  warning: 'info',
}

/** FR-13b, c: bildirimler (en yeni önce, 20'lik sayfa), ilgili kayda bağlantı, okundu. */
export function NotificationsPage() {
  const [page, setPage] = useState(1)
  const list = useNotifications(page)
  const markRead = useMarkRead()
  const data = list.data
  const pages = data ? Math.max(1, Math.ceil(data.total / data.page_size)) : 1
  return (
    <section>
      <PageHeader
        title="Bildirimler"
        description={
          data && data.total > 0
            ? data.unread_count > 0
              ? `${data.unread_count} okunmamış bildirimin var.`
              : 'Hepsini okudun.'
            : 'Videoların, paylaşımların ve otomatik planların hakkındaki haberler burada.'
        }
      />
      {list.isPending && <LoadingState />}
      {list.isError && <ErrorState error={list.error} />}
      {markRead.isError && <ErrorState error={markRead.error} />}
      {data?.items.length === 0 && (
        <EmptyState
          icon="bell"
          title="Henüz bildirim yok"
          message="Bir video hazır olduğunda, paylaşıldığında veya kontrolün gerektiğinde burada haber veririz."
        />
      )}
      {data && data.items.length > 0 && (
        <>
          <ul className="notification-list" aria-label="Bildirim listesi">
            {data.items.map((n) => (
              <Item key={n.id} n={n} onRead={() => markRead.mutate(n.id)} />
            ))}
          </ul>
          {pages > 1 && (
            <div className="pager">
              <Button
                variant="secondary"
                size="sm"
                disabled={page <= 1}
                onClick={() => setPage(page - 1)}
              >
                Önceki
              </Button>
              <span>
                Sayfa {page} / {pages}
              </span>
              <Button
                variant="secondary"
                size="sm"
                disabled={page >= pages}
                onClick={() => setPage(page + 1)}
              >
                Sonraki
              </Button>
            </div>
          )}
        </>
      )}
    </section>
  )
}

function Item({ n, onRead }: { n: AppNotification; onRead: () => void }) {
  const unread = n.read_at === null
  const tone = NOTIFICATION_TONE[n.type]
  return (
    <li
      className={`notification-item${unread ? ' is-unread' : ''}`}
      data-testid={`notification-${n.id}`}
    >
      <span className={`notification-icon tone-${tone}`} aria-hidden="true">
        <Icon name={TONE_ICON[tone]} size={16} />
      </span>
      <div className="notification-body">
        <Link to={notificationLink(n)} onClick={unread ? onRead : undefined}>
          {NOTIFICATION_LABELS[n.type]}
        </Link>
        <span className="notification-when">{formatDateTime(n.created_at)}</span>
      </div>
      {unread && (
        <Button variant="ghost" size="sm" onClick={onRead}>
          Okundu işaretle
        </Button>
      )}
    </li>
  )
}
