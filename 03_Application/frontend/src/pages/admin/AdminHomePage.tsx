import { AccountsPanel } from './AccountsPanel'
import { TestClockPanel } from './TestClockPanel'

/** Yönetim ana sayfası: hesaplar (FR-14) ve test modu saati (C-07b). */
export function AdminHomePage() {
  return (
    <section>
      <h1>Yönetim</h1>
      <AccountsPanel />
      <TestClockPanel />
    </section>
  )
}
