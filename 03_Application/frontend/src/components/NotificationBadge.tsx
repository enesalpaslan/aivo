import { useNotifications } from '../api/notifications'

/** FR-13c: üst çubukta okunmamış bildirim sayısı (sıfırsa gösterilmez). */
export function NotificationBadge() {
  const list = useNotifications(1)
  const count = list.data?.unread_count ?? 0
  if (count === 0) return null
  return (
    <span className="count-badge" aria-label={`${count} okunmamış bildirim`}>
      {count > 99 ? '99+' : count}
    </span>
  )
}
