# AIVO — Windows için geliştirme sunucularını birlikte başlatır (tools/dev.sh'ın PowerShell karşılığı).
#   backend : http://localhost:8000  (FastAPI)
#   frontend: http://localhost:5173  (Vite; /api istekleri backend'e gider)
# Ctrl+C ikisini birden kapatır. Sanal makine, WSL veya Git Bash gerekmez.
#
# Çalıştırma (repo kökünden, PowerShell'de):
#   powershell -ExecutionPolicy Bypass -File tools\dev.ps1
#   powershell -ExecutionPolicy Bypass -File tools\dev.ps1 -TestMode     # test modu (C-07)
#
# İlk çalıştırmada: .env yoksa .env.example'dan oluşturur ve iki gizli anahtarı üretir,
# bağımlılıkları kurar, veritabanını ve demo hesapları hazırlar.

param([switch]$TestMode)

$ErrorActionPreference = 'Stop'
$Root = Split-Path -Parent $PSScriptRoot
$Backend = Join-Path $Root '03_Application\backend'
$Frontend = Join-Path $Root '03_Application\frontend'

function Fail($msg) { Write-Host $msg -ForegroundColor Red; exit 1 }

# 1) Gerekli programlar
foreach ($cmd in 'uv', 'node', 'npm', 'ffmpeg') {
  if (-not (Get-Command $cmd -ErrorAction SilentlyContinue)) {
    Fail "'$cmd' bulunamadı. Kurulum rehberindeki Windows adımlarını yapın (winget install ...), sonra PowerShell'i kapatıp yeniden açın."
  }
}

# 2) Portlar boş mu?
foreach ($port in 8000, 5173) {
  $busy = Get-NetTCPConnection -State Listen -LocalPort $port -ErrorAction SilentlyContinue
  if ($busy) { Fail "Port $port kullanımda. Önceki AIVO penceresini kapatın (Ctrl+C) veya bilgisayarı yeniden başlatın." }
}

# 3) .env (ilk kurulum)
$envFile = Join-Path $Root '.env'
$firstRun = $false
if (-not (Test-Path $envFile)) {
  Write-Host '.env bulunamadı; .env.example kopyalanıp yeni gizli anahtarlar üretiliyor…'
  $rng = [System.Security.Cryptography.RandomNumberGenerator]::Create()
  $secretBytes = New-Object byte[] 48; $rng.GetBytes($secretBytes)
  $encBytes = New-Object byte[] 32; $rng.GetBytes($encBytes)
  $secret = [Convert]::ToBase64String($secretBytes).Replace('+', '-').Replace('/', '_').TrimEnd('=')
  $enc = [Convert]::ToBase64String($encBytes)
  $text = [IO.File]::ReadAllText((Join-Path $Root '.env.example'))
  $text = [regex]::Replace($text, '(?m)^SECRET_KEY=.*$', "SECRET_KEY=$secret")
  $text = [regex]::Replace($text, '(?m)^ENCRYPTION_KEY=.*$', "ENCRYPTION_KEY=$enc")
  [IO.File]::WriteAllText($envFile, $text, (New-Object System.Text.UTF8Encoding $false))
  $firstRun = $true
}

if ($TestMode) { $env:TEST_MODE = 'true' }

# 4) Bağımlılıklar
Push-Location $Backend
try {
  if (-not (Test-Path '.venv')) { uv sync; if ($LASTEXITCODE) { Fail 'uv sync başarısız.' } }
  Write-Host 'Veritabanı şeması güncelleniyor (alembic upgrade head)…'
  uv run alembic upgrade head
  if ($LASTEXITCODE) { Fail 'Göç başarısız; uygulama başlatılmadı.' }
  if ($firstRun) {
    uv run python ..\..\tools\seed_demo.py
    if ($LASTEXITCODE) { Fail 'Demo verisi kurulamadı.' }
  }
} finally { Pop-Location }

if (-not (Test-Path (Join-Path $Frontend 'node_modules'))) {
  Push-Location $Frontend
  try { npm ci; if ($LASTEXITCODE) { Fail 'npm ci başarısız.' } } finally { Pop-Location }
}

# 5) Sunucuları başlat (aynı pencerede); Ctrl+C ikisini birden kapatır.
$procs = @()
try {
  $procs += Start-Process -FilePath 'uv' -WorkingDirectory $Backend -NoNewWindow -PassThru `
    -ArgumentList 'run', 'uvicorn', '--factory', 'app.main:create_app', '--host', '127.0.0.1', '--port', '8000', '--reload'
  $procs += Start-Process -FilePath 'cmd.exe' -WorkingDirectory $Frontend -NoNewWindow -PassThru `
    -ArgumentList '/c', 'npx', 'vite', '--port', '5173', '--strictPort'

  Write-Host ''
  Write-Host 'AIVO çalışıyor →  http://localhost:5173   (API: http://localhost:8000/api/health)' -ForegroundColor Green
  Write-Host 'Kapatmak için Ctrl+C'
  Write-Host ''

  while (-not ($procs | Where-Object { $_.HasExited })) { Start-Sleep -Seconds 1 }
  Write-Host 'Sunuculardan biri kapandı; diğeri de durduruluyor.'
} finally {
  foreach ($p in $procs) {
    if ($p -and -not $p.HasExited) { & taskkill.exe /PID $p.Id /T /F *> $null }
  }
}
