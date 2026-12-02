$ErrorActionPreference = "Stop"
$RootDir = $PSScriptRoot
Set-Location (Join-Path $RootDir "apps\api")

if (-not (Test-Path ".env") -and (Test-Path "..\..\.env.example")) {
    Copy-Item "..\..\.env.example" ".env"
    Write-Host "[AVISO] apps\api\.env criado a partir de .env.example." -ForegroundColor Yellow
}

$ApiKey = (Get-Content ".env" -ErrorAction SilentlyContinue |
    Where-Object { $_ -match "^\s*ACC_API_KEY\s*=" } |
    ForEach-Object { ($_ -split "=", 2)[1].Trim().Trim('"').Trim("'") } |
    Select-Object -First 1)
if (-not $ApiKey) { $ApiKey = "(nao configurada)" }

$LanIP = (Get-NetIPAddress -AddressFamily IPv4 -ErrorAction SilentlyContinue |
    Where-Object { $_.IPAddress -notlike "127.*" } |
    Where-Object { $_.IPAddress -notlike "169.254.*" } |
    Select-Object -First 1 -ExpandProperty IPAddress)
if (-not $LanIP) { $LanIP = "SEU-IP-LOCAL" }

$CertFile = Join-Path $RootDir "certs\cert.pem"
$KeyFile = Join-Path $RootDir "certs\key.pem"
$UseHttps = (Test-Path $CertFile) -and (Test-Path $KeyFile)
$Proto = if ($UseHttps) { "https" } else { "http" }

Write-Host ""
Write-Host "=== AGENT CONTROL CENTER (JARVIS CORE) ===" -ForegroundColor Cyan
Write-Host "Painel PC      : ${Proto}://127.0.0.1:8000"
Write-Host "Painel Celular : ${Proto}://${LanIP}:8000" -ForegroundColor Green
Write-Host "X-API-Key      : $ApiKey" -ForegroundColor Yellow
if (-not $UseHttps) {
    Write-Host "[DICA VOZ] Para microfone no celular, use Tailscale HTTPS ou coloque cert.pem/key.pem em .\certs\" -ForegroundColor DarkGray
}
Write-Host "==========================================" -ForegroundColor Cyan
Write-Host ""

$PyExe = if (Test-Path ".venv\Scripts\python.exe") { ".venv\Scripts\python.exe" } else { "python" }
if ($UseHttps) {
    & $PyExe -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000 --ssl-certfile $CertFile --ssl-keyfile $KeyFile
} else {
    & $PyExe -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
}
