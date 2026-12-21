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
import { Button, Card, StatusPill } from '../../ui'

interface Pending {
  account: Account
  change: AccountChange
}

function confirmText({ account, change }: Pending): { title: string; body: string; label: string } {
  if ('status' in change && change.status === 'SUSPENDED') {
    return {
      title: `${account.email} askıya alınsın mı?`,
      body: 'Kullanıcı giriş yapamaz; kontrol bekleyen, zamanlanmış ve yeniden denenecek paylaşımları iptal edilir, çalışan otomatik planları bekletilir. Yeniden aktifleştirmek bunları geri getirmez.',
      label: 'Askıya al',
    }
  }
  if ('status' in change) {
    return {
      title: `${account.email} yeniden aktifleştirilsin mi?`,
      body: 'Kullanıcı yeniden giriş yapabilir. İptal edilen paylaşımlar ve bekletilen otomatik planlar geri gelmez.',
      label: 'Aktifleştir',
    }
  }
  const down = change.plan === 'FREE'
  return {
    title: `${account.email} planı ${PLAN_TEXT[change.plan]} olsun mu?`,
    body: down
      ? 'Yeni video hakkı bir sonraki video oluşturmadan geçerlidir. Çalışan otomatik plan sayısı Ücretsiz paket sınırını (1) aşıyorsa hesabın çalışan tüm planları bekletilir.'
      : 'Yeni video hakkı (ayda 100 video, aynı anda 5 otomatik plan) bir sonraki video oluşturmadan geçerlidir.',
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
    <Card title="Kullanıcı hesapları" aria-label="Hesaplar">
      <div className="field admin-filter">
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
        <ul className="admin-list" aria-label="Hesap listesi">
          {data.items.map((a) => (
            <li key={a.id} className="admin-item" data-testid={`account-${a.id}`}>
              <div className="admin-account">
                <span className="admin-email">
                  {a.email}
                  {a.role === 'ADMIN' && ' (yönetici)'}
                </span>
                <span className="admin-business">{a.business_name ?? 'Markası henüz yok'}</span>
              </div>
              <StatusPill tone={a.status === 'ACTIVE' ? 'success' : 'danger'}>
                {ACCOUNT_STATUS_TEXT[a.status]}
              </StatusPill>
              <dl className="admin-stats">
                <div>
                  <dt>Paket</dt>
                  <dd>{PLAN_TEXT[a.plan]}</dd>
                </div>
                <div>
                  <dt>Bu ayki video</dt>
                  <dd>
                    {a.quota_used} / {a.quota_limit}
                  </dd>
                </div>
                <div>
                  <dt>Çalışan plan</dt>
                  <dd>{a.active_series}</dd>
                </div>
              </dl>
              <div className="admin-actions">
                {a.id !== me.data?.id &&
                  (a.status === 'ACTIVE' ? (
                    <Button
                      variant="ghost"
                      size="sm"
                      className="btn-danger-text"
                      onClick={() => setPending({ account: a, change: { status: 'SUSPENDED' } })}
                    >
                      Askıya al
                    </Button>
                  ) : (
                    <Button
                      size="sm"
                      onClick={() => setPending({ account: a, change: { status: 'ACTIVE' } })}
                    >
                      Aktifleştir
                    </Button>
                  ))}
                {a.role === 'BUSINESS' && (
                  <Button
                    variant="secondary"
                    size="sm"
                    onClick={() =>
                      setPending({
                        account: a,
                        change: { plan: a.plan === 'FREE' ? 'PRO' : 'FREE' },
                      })
                    }
                  >
                    {a.plan === 'FREE' ? "Pro'ya geçir" : 'Ücretsiz pakete geçir'}
                  </Button>
                )}
              </div>
            </li>
          ))}
        </ul>
      )}
      {data && pages > 1 && (
        <div className="pager">
          <Button
            variant="secondary"
            size="sm"
            disabled={page <= 1}
            onClick={() => setPage(page - 1)}
          >
            Önceki
          </Button>
          <span>
            Sayfa {page} / {pages}
          </span>
          <Button
            variant="secondary"
            size="sm"
            disabled={page >= pages}
            onClick={() => setPage(page + 1)}
          >
            Sonraki
          </Button>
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
    </Card>
  )
}
