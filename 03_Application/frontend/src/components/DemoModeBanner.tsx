import { useSystemInfo } from '../api/system'
import { Icon } from '../ui/Icon'

/** FR-25(a): DENEME modunda her ekranda kalıcı şerit; GERÇEK modda veya bilgi alınamazsa yok. */
export function DemoModeBanner() {
  const info = useSystemInfo()
  if (info.data?.mode !== 'DENEME') return null
  return (
    <div className="demo-banner" role="note" aria-label="Deneme modu">
      <Icon name="info" size={18} />
      <p>
        <strong>Deneme modundasın:</strong> videolar örnek görsellerle hazırlanır ve gerçek
        hesaplarda paylaşılmaz.
      </p>
    </div>
  )
}
