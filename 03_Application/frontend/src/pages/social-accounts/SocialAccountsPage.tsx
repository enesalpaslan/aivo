import { useEffect, useState } from 'react'
import { useLocation, useSearchParams } from 'react-router'
import { PLATFORMS, type Platform } from '../../api/projects'
import {
  ACCOUNT_STATUS_LABELS,
  useConnectAccount,
  useRemoveAccount,
  useSocialAccounts,
  visibilityLimitLabel,
  type SocialAccount,
} from '../../api/socialAccounts'
import { useSystemInfo } from '../../api/system'
import { ERROR_MESSAGES } from '../../lib/errorMessages'
import { ConfirmDialog } from '../../components/ConfirmDialog'
import { EmptyState, ErrorState, LoadingState } from '../../components/StateViews'
import { formatDateTime } from '../../lib/datetime'
import { ACCOUNT_TONE } from '../../lib/statusTone'
import { Button, Card, PageHeader, StatusPill } from '../../ui'

/** ["A", "B", "C"] → "A, B ve C" */
const joinTurkish = (items: string[]) =>
  items.length < 2 ? items.join('') : `${items.slice(0, -1).join(', ')} ve ${items.at(-1)}`

const FOREVER_MS = 5 * 365 * 24 * 3600 * 1000 // süresiz belirteç (Instagram birleşik giriş, K-122)

/** Bağlantının geçerlilik notu: dolmuş / kendini yenileyen / süresiz / bitiş tarihi. */
function connectionNote(a: SocialAccount): string {
  if (a.status === 'EXPIRED')
    return 'Bağlantının süresi doldu; paylaşım yapabilmek için yeniden bağla.'
  if (a.auto_renews) return 'Bağlantı süresi dolmadan otomatik yenilenir.'
  if (Date.parse(a.token_expires_at) - Date.now() > FOREVER_MS) return 'Bağlantının süresi dolmaz.'
  return `Bağlantı ${formatDateTime(a.token_expires_at)} tarihine kadar geçerli.`
}

const platformLabel = (value: Platform) => PLATFORMS.find((p) => p.value === value)?.label ?? value

/** Platformdan dönüş hatası (K-107: `/hesaplar?hata=<KOD>`) → çözüm yolu gösteren metin. */
function returnError(code: string): string {
  if (code === 'ACCESS_DENIED')
    return 'Bağlantı iptal edildi; izin verilmediği için hesap bağlanmadı.'
  if (code === 'INTERNAL_ERROR') return 'Platforma şu an ulaşılamıyor; biraz sonra tekrar dene.'
  if (code === 'ACCOUNT_ALREADY_CONNECTED') return ERROR_MESSAGES.ACCOUNT_ALREADY_CONNECTED
  return 'Bağlantı doğrulanamadı; bağlamayı baştan başlat.'
}

/** FR-04: platform başına bağlama, bağlı hesap listesi, kaldırma onayı (SRS 6.1). */
export function SocialAccountsPage() {
  const accounts = useSocialAccounts()
  const connect = useConnectAccount()
  const remove = useRemoveAccount()
  const [removing, setRemoving] = useState<SocialAccount | null>(null)
  const [removed, setRemoved] = useState<string | null>(null)
  const info = useSystemInfo()
  const [params, setParams] = useSearchParams()
  // Dönüş sonucu bir kez okunur; adres temizlenir ki yenilemede mesaj tekrar çıkmasın
  const [returned] = useState(() => params.get('baglandi') as Platform | null)
  const [returnFailure] = useState(() => params.get('hata'))
  useEffect(() => {
    if (params.has('baglandi') || params.has('hata')) setParams({}, { replace: true })
  }, [params, setParams])
  const stateConnected = (useLocation().state as { connected?: string } | null)?.connected
  const connected =
    stateConnected ?? (returned ? `${platformLabel(returned)} hesabın bağlandı.` : null)
  const list = accounts.data ?? []
  // Bilgi alınamazsa (eski sunucu, ağ) tüm platformlar gösterilir; sunucu yine doğrular.
  const available = info.isError
    ? PLATFORMS
    : PLATFORMS.filter((p) => info.data?.platforms.includes(p.value))

  return (
    <section>
      <PageHeader
        title="Bağlı hesaplar"
        description={
          available.length > 0
            ? `Videolarını paylaşacağın hesaplar: ${joinTurkish(available.map((p) => p.label))}.`
            : 'Videolarını paylaşacağın hesaplar.'
        }
      />
      {connected && !removed && (
        <p className="state state-success" role="status">
          {stateConnected ? `Hesap bağlandı: ${connected}` : connected}
        </p>
      )}
      {returnFailure && !removed && (
        <p className="state state-error" role="alert">
          {returnError(returnFailure)}
        </p>
      )}
      {removed && (
        <p className="state state-success" role="status">
          Hesap bağlantısı kaldırıldı: {removed}
        </p>
      )}

      <Card
        title="Hesap bağla"
        description="Platformun izin sayfasına gidersin; izin verince buraya geri dönersin. AIVO şifreni görmez."
      >
        {info.data?.mode === 'DENEME' && (
          <p className="inline-note">
            Deneme modu: bağlantılar deneme hesabıyla yapılır; videoların gerçek hesabında
            paylaşılmaz.
          </p>
        )}
        {info.isPending && <LoadingState />}
        {info.isSuccess && available.length === 0 && (
          <p className="inline-note">
            Bu kurulumda henüz bağlanabilecek platform yok. Platform ayarlarının yapılması için
            uygulamayı kuran kişiye haber ver.
          </p>
        )}
        <div className="connect-grid">
          {available.map((p) => (
            <div key={p.value} className="connect-option">
              <span className="connect-name">{p.label}</span>
              <span className="connect-hint">En fazla {p.maxDuration} saniyelik video</span>
              <Button
                size="sm"
                icon="link"
                disabled={connect.isPending}
                onClick={() => connect.mutate(p.value)}
              >
                {p.label.split(' ')[0]} hesabını bağla
              </Button>
            </div>
          ))}
        </div>
        {connect.isError && <ErrorState error={connect.error} />}
      </Card>

      <Card title="Hesapların" className="accounts-card">
        {accounts.isPending && <LoadingState />}
        {accounts.isError && <ErrorState error={accounts.error} />}
        {accounts.data?.length === 0 && (
          <EmptyState message="Henüz bağlı hesabın yok. Yukarıdan bir platform seçip bağla." />
        )}
        {list.length > 0 && (
          <ul className="account-list">
            {list.map((a) => (
              <li key={a.id} className="account-item" data-testid={`account-${a.id}`}>
                <div className="account-main">
                  <span className="account-name">
                    {platformLabel(a.platform)} <strong>{a.handle}</strong>
                  </span>
                  <StatusPill tone={ACCOUNT_TONE[a.status]}>
                    {ACCOUNT_STATUS_LABELS[a.status]}
                  </StatusPill>
                  {visibilityLimitLabel(a.visibility_limit) && (
                    <StatusPill tone="warning">
                      {visibilityLimitLabel(a.visibility_limit)}
                    </StatusPill>
                  )}
                </div>
                <p className="account-meta">{connectionNote(a)}</p>
                <div className="account-actions">
                  {a.status === 'EXPIRED' && (
                    <Button
                      size="sm"
                      icon="link"
                      disabled={connect.isPending}
                      onClick={() => connect.mutate(a.platform)}
                    >
                      Yeniden bağla
                    </Button>
                  )}
                  <Button
                    variant="ghost"
                    size="sm"
                    className="btn-danger-text"
                    aria-label={`${platformLabel(a.platform)} ${a.handle} bağlantısını kaldır`}
                    onClick={() => {
                      remove.reset()
                      setRemoving(a)
                    }}
                  >
                    Kaldır
                  </Button>
                </div>
              </li>
            ))}
          </ul>
        )}
      </Card>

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
            Bu hesaptaki zamanlanmış ve kontrolünü bekleyen paylaşımlar iptal edilir (o anda
            paylaşılmakta olan hariç); bu hesabı kullanan otomatik planlar bekletilir.
          </p>
          {remove.isError && <ErrorState error={remove.error} />}
        </ConfirmDialog>
      )}
    </section>
  )
}
