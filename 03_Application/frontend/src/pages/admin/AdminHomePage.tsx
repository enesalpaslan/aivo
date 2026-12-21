import { PageHeader } from '../../ui'
import { AccountsPanel } from './AccountsPanel'
import { TestClockPanel } from './TestClockPanel'

/** Yönetim ana sayfası: hesaplar (FR-14) ve test modu saati (C-07b). */
export function AdminHomePage() {
  return (
    <section>
      <PageHeader
        title="Yönetim"
        description="İşletme hesaplarını yönet: askıya al, yeniden aç veya paketini değiştir."
      />
      <AccountsPanel />
      <TestClockPanel />
    </section>
  )
}
