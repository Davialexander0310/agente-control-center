$ErrorActionPreference = "Stop"
Set-Location (Join-Path $PSScriptRoot "apps\api")

if (-not (Test-Path ".env") -and (Test-Path "..\..\.env.example")) {
    Copy-Item "..\..\.env.example" ".env"
    Write-Host "[AVISO] apps\api\.env criado a partir de .env.example." -ForegroundColor Yellow
}

$ApiKey = (Get-Content ".env" -ErrorAction SilentlyContinue |
    Where-Object { $_ -match "^\s*ACC_API_KEY\s*=" } |
    ForEach-Object { ($_ -split "=", 2)[1].Trim().Trim('"').Trim("'") } |
    Select-Object -First 1)
if (-not $ApiKey) {
    $ApiKey = "(nao configurada)"
}

$LanIP = (Get-NetIPAddress -AddressFamily IPv4 -ErrorAction SilentlyContinue |
    Where-Object { $_.IPAddress -notlike "127.*" } |
    Where-Object { $_.IPAddress -notlike "169.254.*" } |
    Select-Object -First 1 -ExpandProperty IPAddress)
if (-not $LanIP) {
    $LanIP = "SEU-IP-LOCAL"
}

Write-Host ""
Write-Host "=== AGENT CONTROL CENTER ===" -ForegroundColor Cyan
Write-Host "Painel PC      : http://127.0.0.1:8000"
Write-Host ("Painel Celular : http://" + $LanIP + ":8000") -ForegroundColor Green
Write-Host ("X-API-Key      : " + $ApiKey) -ForegroundColor Yellow
Write-Host "============================" -ForegroundColor Cyan
Write-Host ""

if (Test-Path ".venv\Scripts\python.exe") {
    & ".venv\Scripts\python.exe" -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
} else {
    python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
}
