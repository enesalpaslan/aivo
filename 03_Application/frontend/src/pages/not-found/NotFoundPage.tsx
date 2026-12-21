import { EmptyState } from '../../components/StateViews'
import { ButtonLink } from '../../ui'

export function NotFoundPage() {
  return (
    <section>
      <EmptyState
        icon="info"
        title="Sayfa bulunamadı"
        message="Aradığın sayfa yok ya da taşınmış olabilir."
        action={
          <ButtonLink to="/" icon="home">
            Ana sayfaya dön
          </ButtonLink>
        }
      />
    </section>
  )
}
