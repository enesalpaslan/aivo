import { useState } from 'react'
import { useLocation } from 'react-router'
import { PLATFORMS, type Platform } from '../../api/projects'
import {
  ACCOUNT_STATUS_LABELS,
  useConnectAccount,
  useRemoveAccount,
  useSocialAccounts,
  type SocialAccount,
} from '../../api/socialAccounts'
import { ConfirmDialog } from '../../components/ConfirmDialog'
import { EmptyState, ErrorState, LoadingState } from '../../components/StateViews'
import { formatDateTime } from '../../lib/datetime'

const platformLabel = (value: Platform) => PLATFORMS.find((p) => p.value === value)?.label ?? value

/** FR-04: platform başına bağlama, bağlı hesap listesi, kaldırma onayı (SRS 6.1). */
export function SocialAccountsPage() {
  const accounts = useSocialAccounts()
  const connect = useConnectAccount()
  const remove = useRemoveAccount()
  const [removing, setRemoving] = useState<SocialAccount | null>(null)
  const [removed, setRemoved] = useState<string | null>(null)
  const connected = (useLocation().state as { connected?: string } | null)?.connected

  return (
    <section>
      <h1>Sosyal hesaplar</h1>
      {connected && !removed && (
        <p className="state state-success" role="status">
          Hesap bağlandı: {connected}
        </p>
      )}
      {removed && (
        <p className="state state-success" role="status">
          Hesap bağlantısı kaldırıldı: {removed}
        </p>
      )}

      <div className="panel">
        <h2>Hesap bağla</h2>
        <p className="field-hint">
          Platformun izin sayfasına yönlendirilirsiniz (v1.0'da sandbox — gerçek hesap kullanılmaz).
        </p>
        <div className="actions">
          {PLATFORMS.map((p) => (
            <button
              key={p.value}
              type="button"
              disabled={connect.isPending}
              onClick={() => connect.mutate(p.value)}
            >
              {p.label} bağla
            </button>
          ))}
        </div>
        {connect.isError && <ErrorState error={connect.error} />}
      </div>

      <h2>Bağlı hesaplar</h2>
      {accounts.isPending && <LoadingState />}
      {accounts.isError && <ErrorState error={accounts.error} />}
      {accounts.data?.length === 0 && <EmptyState message="Henüz bağlı hesabınız yok." />}
      {accounts.data && accounts.data.length > 0 && (
        <table className="list">
          <thead>
            <tr>
              <th>Platform</th>
              <th>Hesap</th>
              <th>Durum</th>
              <th>Yetki bitişi</th>
              <th>
                <span className="visually-hidden">İşlem</span>
              </th>
            </tr>
          </thead>
          <tbody>
            {accounts.data.map((a) => (
              <tr key={a.id} data-testid={`account-${a.id}`}>
                <td>{platformLabel(a.platform)}</td>
                <td>{a.handle}</td>
                <td>
                  <span className={`badge badge-account-${a.status.toLowerCase()}`}>
                    {ACCOUNT_STATUS_LABELS[a.status]}
                  </span>
                </td>
                <td>{formatDateTime(a.token_expires_at)}</td>
                <td>
                  <button
                    type="button"
                    className="secondary"
                    aria-label={`${platformLabel(a.platform)} ${a.handle} bağlantısını kaldır`}
                    onClick={() => {
                      remove.reset()
                      setRemoving(a)
                    }}
                  >
                    Kaldır
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      )}

      {removing && (
        <ConfirmDialog
          title="Hesap bağlantısı kaldırılsın mı?"
          confirmLabel="Bağlantıyı kaldır"
          busy={remove.isPending}
          onCancel={() => setRemoving(null)}
          onConfirm={() =>
            remove.mutate(removing.id, {
              onSuccess: () => {
                setRemoved(`${platformLabel(removing.platform)} ${removing.handle}`)
                setRemoving(null)
              },
            })
          }
        >
          <p>
            <strong>
              {platformLabel(removing.platform)} {removing.handle}
            </strong>{' '}
            bağlantısı kaldırılacak.
          </p>
          <p>
            Bu hesaba ait planlı ve onay bekleyen yayınlar iptal edilir (o anda yayınlanmakta olan
            hariç); bu hesabı kullanan seriler duraklatılır.
          </p>
          {remove.isError && <ErrorState error={remove.error} />}
        </ConfirmDialog>
      )}
    </section>
  )
}
