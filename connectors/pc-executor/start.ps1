$ErrorActionPreference = "Stop"
$RepoRoot = (Resolve-Path (Join-Path $PSScriptRoot "..\\..")).Path
$EnvFile = Join-Path $RepoRoot "apps\\api\\.env"
$PythonScript = Join-Path $PSScriptRoot "pc_executor.py"

if (-not (Test-Path $EnvFile)) {
    Write-Host "[ERRO] Não encontrei apps\\api\\.env. Inicie o ACC primeiro." -ForegroundColor Red
    exit 1
}

$ApiKeyLine = Get-Content $EnvFile |
    Where-Object { $_ -match "^\\s*ACC_API_KEY\\s*=" } |
    Select-Object -First 1

if (-not $ApiKeyLine) {
    Write-Host "[ERRO] ACC_API_KEY não está configurada em apps\\api\\.env." -ForegroundColor Red
    exit 1
}

$env:ACC_API_KEY = ($ApiKeyLine -split "=", 2)[1].Trim().Trim('"').Trim("'")
if (-not $env:ACC_API_KEY) {
    Write-Host "[ERRO] ACC_API_KEY está vazia." -ForegroundColor Red
    exit 1
}

if (-not $env:ACC_API_BASE_URL) {
    $env:ACC_API_BASE_URL = "http://127.0.0.1:8000"
}

$RootPython = Join-Path $RepoRoot ".venv\\Scripts\\python.exe"
$ApiPython = Join-Path $RepoRoot "apps\\api\\.venv\\Scripts\\python.exe"
$Python = if (Test-Path $RootPython) {
    $RootPython
} elseif (Test-Path $ApiPython) {
    $ApiPython
} else {
    "python"
}

Write-Host ""
Write-Host "=== ACC WINDOWS EXECUTOR ===" -ForegroundColor Cyan
Write-Host "Agente : pc-executor-01"
Write-Host "Core   : $env:ACC_API_BASE_URL"
Write-Host "Modo   : catálogo de ações fixas com aprovação humana" -ForegroundColor Green
Write-Host "============================" -ForegroundColor Cyan
Write-Host ""

& $Python $PythonScript
exit $LASTEXITCODE
