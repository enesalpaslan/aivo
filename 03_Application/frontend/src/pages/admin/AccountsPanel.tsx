import { useState } from 'react'
import {
  ACCOUNT_STATUS_TEXT,
  PLAN_TEXT,
  useAccounts,
  useChangeAccount,
  type Account,
  type AccountChange,
  type AccountStatus,
} from '../../api/admin'
import { useCurrentUser } from '../../auth/session'
import { ConfirmDialog } from '../../components/ConfirmDialog'
import { EmptyState, ErrorState, LoadingState } from '../../components/StateViews'

interface Pending {
  account: Account
  change: AccountChange
}

function confirmText({ account, change }: Pending): { title: string; body: string; label: string } {
  if ('status' in change && change.status === 'SUSPENDED') {
    return {
      title: `${account.email} askıya alınsın mı?`,
      body: 'Kullanıcı giriş yapamaz; onay bekleyen, planlı ve yeniden denenecek yayınları iptal edilir, aktif serileri duraklatılır. Yeniden aktifleştirmek bunları geri getirmez.',
      label: 'Askıya al',
    }
  }
  if ('status' in change) {
    return {
      title: `${account.email} yeniden aktifleştirilsin mi?`,
      body: 'Kullanıcı yeniden giriş yapabilir. İptal edilen yayınlar ve duraklatılan seriler geri gelmez.',
      label: 'Aktifleştir',
    }
  }
  const down = change.plan === 'FREE'
  return {
    title: `${account.email} planı ${PLAN_TEXT[change.plan]} olsun mu?`,
    body: down
      ? 'Yeni kota bir sonraki video üretiminden geçerlidir. Aktif seri sayısı Free sınırını (1) aşıyorsa hesabın tüm aktif serileri duraklatılır.'
      : 'Yeni kota (ayda 100 video, 5 aktif seri) bir sonraki video üretiminden geçerlidir.',
    label: 'Planı değiştir',
  }
}

/** FR-14: hesap tablosu, durum filtresi, askıya al / aktifleştir, plan değiştir. */
export function AccountsPanel() {
  const [status, setStatus] = useState<AccountStatus | ''>('')
  const [page, setPage] = useState(1)
  const [pending, setPending] = useState<Pending | null>(null)
  const me = useCurrentUser()
  const accounts = useAccounts(status, page)
  const change = useChangeAccount()
  const data = accounts.data
  const pages = data ? Math.max(1, Math.ceil(data.total / data.page_size)) : 1
  const text = pending ? confirmText(pending) : null

  function apply() {
    if (!pending) return
    change.mutate(
      { id: pending.account.id, change: pending.change },
      { onSettled: () => setPending(null) },
    )
  }

  return (
    <section aria-label="Hesaplar">
      <h2>Hesaplar</h2>
      <div className="field">
        <label htmlFor="account-status">Durum</label>
        <select
          id="account-status"
          value={status}
          onChange={(e) => {
            setStatus(e.target.value as AccountStatus | '')
            setPage(1)
          }}
        >
          <option value="">Tümü</option>
          <option value="ACTIVE">Aktif</option>
          <option value="SUSPENDED">Askıda</option>
        </select>
      </div>
      {accounts.isPending && <LoadingState />}
      {accounts.isError && <ErrorState error={accounts.error} />}
      {change.isError && <ErrorState error={change.error} />}
      {data?.items.length === 0 && <EmptyState message="Bu filtreyle hesap yok." />}
      {data && data.items.length > 0 && (
        <table className="list" aria-label="Hesap listesi">
          <thead>
            <tr>
              <th>E-posta</th>
              <th>İşletme</th>
              <th>Plan</th>
              <th>Durum</th>
              <th>Bu ayki kota</th>
              <th>Aktif seri</th>
              <th>İşlemler</th>
            </tr>
          </thead>
          <tbody>
            {data.items.map((a) => (
              <tr key={a.id} data-testid={`account-${a.id}`}>
                <td>
                  {a.email}
                  {a.role === 'ADMIN' && ' (yönetici)'}
                </td>
                <td>{a.business_name ?? '—'}</td>
                <td>{PLAN_TEXT[a.plan]}</td>
                <td>
                  <span className={`badge badge-account-${a.status.toLowerCase()}`}>
                    {ACCOUNT_STATUS_TEXT[a.status]}
                  </span>
                </td>
                <td>
                  {a.quota_used} / {a.quota_limit}
                </td>
                <td>{a.active_series}</td>
                <td className="row-actions">
                  {a.id !== me.data?.id &&
                    (a.status === 'ACTIVE' ? (
                      <button
                        type="button"
                        className="danger"
                        onClick={() => setPending({ account: a, change: { status: 'SUSPENDED' } })}
                      >
                        Askıya al
                      </button>
                    ) : (
                      <button
                        type="button"
                        onClick={() => setPending({ account: a, change: { status: 'ACTIVE' } })}
                      >
                        Aktifleştir
                      </button>
                    ))}
                  {a.role === 'BUSINESS' && (
                    <button
                      type="button"
                      className="secondary"
                      onClick={() =>
                        setPending({
                          account: a,
                          change: { plan: a.plan === 'FREE' ? 'PRO' : 'FREE' },
                        })
                      }
                    >
                      {a.plan === 'FREE' ? "Pro'ya geçir" : "Free'ye düşür"}
                    </button>
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
      {data && pages > 1 && (
        <div className="pager">
          <button
            type="button"
            className="secondary"
            disabled={page <= 1}
            onClick={() => setPage(page - 1)}
          >
            Önceki
          </button>
          <span>
            Sayfa {page} / {pages}
          </span>
          <button
            type="button"
            className="secondary"
            disabled={page >= pages}
            onClick={() => setPage(page + 1)}
          >
            Sonraki
          </button>
        </div>
      )}
      {pending && text && (
        <ConfirmDialog
          title={text.title}
          confirmLabel={text.label}
          busy={change.isPending}
          onConfirm={apply}
          onCancel={() => setPending(null)}
        >
          {text.body}
        </ConfirmDialog>
      )}
    </section>
  )
}
