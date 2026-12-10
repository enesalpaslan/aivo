import { Link } from 'react-router'

export function NotFoundPage() {
  return (
    <section>
      <h1>Sayfa bulunamadı</h1>
      <p>
        Aradığınız sayfa yok. <Link to="/">Panoya dön</Link>
      </p>
    </section>
  )
}
