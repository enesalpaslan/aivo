import type { Project } from '../../api/projects'

/** "Yeni video" akışının adımları (UI_GLOSSARY §6.2): sihirbaz ve video ayrıntısı aynı göstergeyi kullanır. */
export const VIDEO_STEPS = [
  'Konu',
  'Video metni',
  'Videoyu oluştur',
  'İzle',
  'Paylaşım yazısı',
  'Paylaş',
] as const

/** Videonun durumuna göre sıradaki adımın sırası (0'dan). */
export function currentVideoStep(project: Project): number {
  switch (project.status) {
    case 'DRAFT':
      return 1
    case 'SCRIPT_READY':
    case 'RENDERING':
    case 'RENDER_FAILED':
      return 2
    case 'RENDERED': {
      const ready = project.target_platforms.every((p) =>
        project.captions.some((c) => c.platform === p && c.text.trim()),
      )
      return ready ? 5 : 4
    }
  }
}
