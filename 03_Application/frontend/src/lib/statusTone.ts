import type { PostStatus } from '../api/posts'
import type { ProjectStatus } from '../api/projects'
import type { SeriesRunStatus, SeriesStatus } from '../api/series'
import type { AccountStatus } from '../api/socialAccounts'
import type { Tone } from '../ui/StatusPill'

/** Durum → renk tonu (UI_GLOSSARY §3). Metinler api/*_LABELS'ta. */
export const PROJECT_TONE: Record<ProjectStatus, Tone> = {
  DRAFT: 'neutral',
  SCRIPT_READY: 'info',
  RENDERING: 'progress',
  RENDERED: 'success',
  RENDER_FAILED: 'danger',
}

export const POST_TONE: Record<PostStatus, Tone> = {
  PENDING_APPROVAL: 'warning',
  SCHEDULED: 'info',
  RETRY_WAIT: 'warning',
  PUBLISHING: 'progress',
  PUBLISHED: 'success',
  FAILED: 'danger',
  CANCELLED: 'neutral',
  REJECTED: 'neutral',
  EXPIRED: 'neutral',
}

export const SERIES_TONE: Record<SeriesStatus, Tone> = {
  ACTIVE: 'success',
  PAUSED: 'warning',
  STOPPED: 'neutral',
}

export const RUN_TONE: Record<SeriesRunStatus, Tone> = {
  RUNNING: 'progress',
  COMPLETED: 'success',
  SKIPPED: 'warning',
}

export const ACCOUNT_TONE: Record<AccountStatus, Tone> = {
  ACTIVE: 'success',
  EXPIRED: 'warning',
}
