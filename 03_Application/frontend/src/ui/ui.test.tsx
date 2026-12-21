import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { createMemoryRouter, RouterProvider } from 'react-router'
import { describe, expect, it, vi } from 'vitest'
import { EmptyState, LoadingState } from '../components/StateViews'
import { Badge, Button, ButtonLink, Card, HelpTip, PageHeader, StatusPill, Stepper } from '.'

function inRouter(ui: React.ReactNode) {
  const router = createMemoryRouter([{ path: '*', element: ui }], { initialEntries: ['/'] })
  return render(<RouterProvider router={router} />)
}

describe('Button', () => {
  it('varsayılan birincil düğme, type="button", tıklanınca çağırır', async () => {
    const onClick = vi.fn()
    render(<Button onClick={onClick}>Videoyu oluştur</Button>)
    const button = screen.getByRole('button', { name: 'Videoyu oluştur' })
    expect(button).toHaveAttribute('type', 'button')
    expect(button).toHaveClass('btn', 'btn-primary')
    await userEvent.setup().click(button)
    expect(onClick).toHaveBeenCalledOnce()
  })

  it('yüklenirken kilitlenir, meşgul bildirir ve tıklama çalışmaz', async () => {
    const onClick = vi.fn()
    render(
      <Button loading onClick={onClick} variant="secondary" size="sm">
        Kaydet
      </Button>,
    )
    const button = screen.getByRole('button', { name: 'Kaydet' })
    expect(button).toBeDisabled()
    expect(button).toHaveAttribute('aria-busy', 'true')
    expect(button).toHaveClass('btn-secondary', 'btn-sm')
    await userEvent.setup().click(button)
    expect(onClick).not.toHaveBeenCalled()
  })

  it('tehlikeli eylem ve simge', () => {
    const { container } = render(
      <Button variant="danger" icon="close">
        Bağlantıyı kaldır
      </Button>,
    )
    expect(screen.getByRole('button')).toHaveClass('btn-danger')
    expect(container.querySelector('svg')).toHaveAttribute('aria-hidden', 'true')
  })

  it('ButtonLink düğme görünümlü bağlantıdır', async () => {
    inRouter(
      <ButtonLink to="/videolar/yeni" icon="plus" variant="ghost">
        Yeni video
      </ButtonLink>,
    )
    const link = await screen.findByRole('link', { name: 'Yeni video' })
    expect(link).toHaveAttribute('href', '/videolar/yeni')
    expect(link).toHaveClass('btn', 'btn-ghost')
  })
})

describe('Card ve PageHeader', () => {
  it('kart başlık, açıklama ve eylemleri gösterir', () => {
    render(
      <Card title="Video hakkın" description="Bu ay" actions={<button>Yükselt</button>}>
        7 kaldı
      </Card>,
    )
    expect(screen.getByRole('heading', { name: 'Video hakkın' })).toBeInTheDocument()
    expect(screen.getByText('Bu ay')).toHaveClass('card-description')
    expect(screen.getByRole('button', { name: 'Yükselt' })).toBeInTheDocument()
    expect(screen.getByText('7 kaldı')).toBeInTheDocument()
  })

  it('başlıksız kartta başlık alanı yoktur', () => {
    const { container } = render(<Card as="div">içerik</Card>)
    expect(container.querySelector('.card-head')).toBeNull()
    expect(container.firstChild?.nodeName).toBe('DIV')
  })

  it('sayfa başlığı geri bağlantısı, durum ve eylemlerle', async () => {
    inRouter(
      <PageHeader
        title="Kış kampanyası"
        description="Videonun ayrıntıları"
        back={{ to: '/videolar', label: 'Videolarım' }}
        status={<StatusPill tone="success">Video hazır</StatusPill>}
        actions={<button>Paylaş</button>}
      />,
    )
    expect(await screen.findByRole('heading', { level: 1 })).toHaveTextContent(
      'Kış kampanyası Video hazır',
    )
    expect(screen.getByRole('link', { name: 'Videolarım' })).toHaveAttribute('href', '/videolar')
    expect(screen.getByText('Videonun ayrıntıları')).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Paylaş' })).toBeInTheDocument()
  })
})

describe('StatusPill ve Badge', () => {
  it.each(['success', 'warning', 'danger', 'info', 'neutral', 'progress'] as const)(
    '%s tonu metinle birlikte gösterilir',
    (tone) => {
      render(<StatusPill tone={tone}>Durum</StatusPill>)
      expect(screen.getByText('Durum')).toHaveClass('pill', `pill-${tone}`)
    },
  )

  it('rozet tonları', () => {
    render(
      <>
        <Badge>Ücretsiz</Badge>
        <Badge tone="primary">Pro</Badge>
      </>,
    )
    expect(screen.getByText('Ücretsiz')).toHaveClass('chip')
    expect(screen.getByText('Pro')).toHaveClass('chip', 'chip-primary')
  })
})

describe('Stepper', () => {
  it('tamamlanan, şu anki ve sıradaki adımları ayırır', () => {
    render(
      <Stepper
        current={1}
        steps={[
          { label: 'Video ne hakkında?', done: true },
          { label: 'Video metni' },
          { label: 'Videoyu oluştur' },
        ]}
      />,
    )
    const items = screen.getAllByRole('listitem')
    expect(items[0]).toHaveClass('step-done')
    expect(items[0]).toHaveTextContent('(tamamlandı)')
    expect(items[1]).toHaveClass('step-current')
    expect(items[1]).toHaveAttribute('aria-current', 'step')
    expect(items[1]).toHaveTextContent('2')
    expect(items[2]).toHaveClass('step-todo')
    expect(items[2]).not.toHaveAttribute('aria-current')
  })
})

describe('HelpTip', () => {
  it('düğmeyle açılır, Escape ile kapanır', async () => {
    const user = userEvent.setup()
    render(<HelpTip label="Ton">Videolarda nasıl konuşacağımızı belirler.</HelpTip>)
    const button = screen.getByRole('button', { name: 'Ton hakkında bilgi' })
    expect(button).toHaveAttribute('aria-expanded', 'false')
    expect(screen.queryByRole('note')).toBeNull()
    await user.click(button)
    expect(button).toHaveAttribute('aria-expanded', 'true')
    expect(screen.getByRole('note')).toHaveTextContent('nasıl konuşacağımızı')
    await user.keyboard('{Escape}')
    expect(screen.queryByRole('note')).toBeNull()
    await user.click(button)
    await user.click(button)
    expect(screen.queryByRole('note')).toBeNull()
  })
})

describe('EmptyState ve LoadingState', () => {
  it('başlıklı boş durum simge, metin ve eylem gösterir', () => {
    render(
      <EmptyState
        title="Henüz videon yok"
        message="İlk videonu 2 dakikada oluştur."
        icon="video"
        action={<button>Yeni video</button>}
      />,
    )
    expect(screen.getByRole('heading', { name: 'Henüz videon yok' })).toBeInTheDocument()
    expect(screen.getByText('İlk videonu 2 dakikada oluştur.')).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Yeni video' })).toBeInTheDocument()
  })

  it('yükleniyor metni değiştirilebilir', () => {
    render(<LoadingState label="Video hazırlanıyor…" />)
    expect(screen.getByRole('status')).toHaveTextContent('Video hazırlanıyor…')
  })
})
