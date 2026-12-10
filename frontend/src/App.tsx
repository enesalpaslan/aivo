import { useEffect, useState } from 'react'

type ApiStatus = 'checking' | 'ok' | 'down'

const statusText: Record<ApiStatus, string> = {
  checking: 'Sunucu kontrol ediliyor…',
  ok: 'Sunucu çalışıyor',
  down: 'Sunucuya ulaşılamadı',
}

function App() {
  const [status, setStatus] = useState<ApiStatus>('checking')

  useEffect(() => {
    fetch('/api/health')
      .then((res) => (res.ok ? res.json() : Promise.reject(new Error(String(res.status)))))
      .then((body: { status?: string }) => setStatus(body.status === 'ok' ? 'ok' : 'down'))
      .catch(() => setStatus('down'))
  }, [])

  return (
    <main style={{ maxWidth: 640, margin: '0 auto', padding: '64px 16px' }}>
      <h1>AIVO</h1>
      <p>KOBİ'ler için yapay zekâ ile kısa video otomasyonu.</p>
      <p data-testid="api-status" role="status">
        {statusText[status]}
      </p>
    </main>
  )
}

export default App
