import { Link } from 'react-router'
import { POST_STATUS_LABELS, useWeekPosts, type Post } from '../../api/posts'
import { PLATFORMS, label } from '../../api/projects'
import { ErrorState, LoadingState } from '../../components/StateViews'
import {
  addDays,
  dayMonth,
  formatTime,
  istanbulDay,
  weekDays,
  weekRangeLabel,
  weekStart,
  weekdayName,
} from '../../lib/calendar'
import { POST_TONE } from '../../lib/statusTone'
import { Button, ButtonLink, StatusPill } from '../../ui'

/** Haftalık paylaşım takvimi: pazartesiden pazara, her gün o günün paylaşımları. */
export function PostCalendar({
  week,
  today,
  onWeek,
}: {
  week: string
  today: string
  onWeek: (day: string) => void
}) {
  const days = weekDays(week)
  const posts = useWeekPosts(days[0], days[6])
  const thisWeek = weekStart(today)
  const byDay = new Map<string, Post[]>(days.map((d) => [d, []]))
  for (const post of posts.data ?? []) byDay.get(istanbulDay(post.scheduled_at))?.push(post)

  return (
    <div className="post-calendar">
      <div className="calendar-toolbar">
        <h2 className="calendar-title">{weekRangeLabel(week)}</h2>
        <div className="calendar-nav">
          <Button variant="secondary" size="sm" onClick={() => onWeek(addDays(week, -7))}>
            ← Önceki hafta
          </Button>
          {week !== thisWeek && (
            <Button variant="ghost" size="sm" onClick={() => onWeek(thisWeek)}>
              Bu hafta
            </Button>
          )}
          <Button variant="secondary" size="sm" onClick={() => onWeek(addDays(week, 7))}>
            Sonraki hafta →
          </Button>
        </div>
      </div>
      {posts.isPending && <LoadingState />}
      {posts.isError && <ErrorState error={posts.error} />}
      {posts.data && (
        <>
          {posts.data.length === 0 && (
            <div className="calendar-empty">
              <p>Bu hafta zamanlanmış paylaşım yok.</p>
              <ButtonLink to="/videolar" size="sm" variant="secondary">
                Bir videoyu paylaş
              </ButtonLink>
            </div>
          )}
          <ol className="calendar-week" aria-label={`Hafta: ${weekRangeLabel(week)}`}>
            {days.map((day) => {
              const items = byDay.get(day) ?? []
              return (
                <li
                  key={day}
                  className={[
                    'calendar-day',
                    day === today ? 'is-today' : '',
                    items.length ? '' : 'is-empty',
                  ]
                    .filter(Boolean)
                    .join(' ')}
                  aria-label={`${weekdayName(day)} ${dayMonth(day)}`}
                  data-testid={`day-${day}`}
                >
                  <div className="calendar-day-head">
                    <span className="calendar-weekday">{weekdayName(day)}</span>
                    <span className="calendar-date">
                      {dayMonth(day)}
                      {day === today && <span className="today-tag">Bugün</span>}
                    </span>
                  </div>
                  {items.length === 0 ? (
                    <p className="calendar-none">Paylaşım yok</p>
                  ) : (
                    <ul className="calendar-posts">
                      {items.map((post) => (
                        <li key={post.id}>
                          <Link to={`/paylasimlar/${post.id}`} className="calendar-post">
                            <span className="calendar-time">{formatTime(post.scheduled_at)}</span>
                            <span className="calendar-account">
                              {label(PLATFORMS, post.platform)}
                              <span className="calendar-handle">{post.account_handle}</span>
                            </span>
                            <StatusPill tone={POST_TONE[post.status]}>
                              {POST_STATUS_LABELS[post.status]}
                            </StatusPill>
                          </Link>
                        </li>
                      ))}
                    </ul>
                  )}
                </li>
              )
            })}
          </ol>
        </>
      )}
    </div>
  )
}
