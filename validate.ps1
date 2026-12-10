$ErrorActionPreference = "Stop"
$RepoRoot = Split-Path -Parent $MyInvocation.MyCommand.Path

$PythonCandidates = @(
    (Join-Path $RepoRoot ".venv\Scripts\python.exe"),
    (Join-Path $RepoRoot "apps\api\.venv\Scripts\python.exe")
)
$Python = $PythonCandidates | Where-Object { Test-Path $_ } | Select-Object -First 1
if (-not $Python) {
    $Python = (Get-Command python -ErrorAction Stop).Source
}

Write-Host ""
Write-Host "=== ACC VALIDATION ===" -ForegroundColor Cyan
Write-Host "Python: $Python"
Write-Host ""

Push-Location (Join-Path $RepoRoot "apps\api")
try {
    & $Python -m pytest -v
    if ($LASTEXITCODE -ne 0) {
        throw "Os testes da API falharam. Consulte os erros acima."
    }
}
finally {
    Pop-Location
}

Write-Host "Verificando sintaxe dos conectores Python..." -ForegroundColor Cyan
& $Python -m compileall -q (Join-Path $RepoRoot "connectors\python-sdk") (Join-Path $RepoRoot "connectors\pc-executor") (Join-Path $RepoRoot "connectors\mcp-gateway")
if ($LASTEXITCODE -ne 0) {
    throw "A compilação de sintaxe dos conectores falhou."
}

$Node = Get-Command node -ErrorAction SilentlyContinue
if ($Node) {
    Write-Host "Verificando sintaxe do JavaScript do painel..." -ForegroundColor Cyan
    & $Node.Source --check (Join-Path $RepoRoot "apps\web\assets\acc-real-tasks.js")
    if ($LASTEXITCODE -ne 0) {
        throw "A verificação de sintaxe JavaScript das tarefas falhou."
    }
    & $Node.Source --check (Join-Path $RepoRoot "apps\\web\\assets\\acc-sessions.js")
    if ($LASTEXITCODE -ne 0) {
        throw "A verificação de sintaxe JavaScript das sessões falhou."
    }
}
else {
    Write-Host "Node.js não encontrado; verificação JavaScript foi ignorada." -ForegroundColor Yellow
}

Write-Host ""
Write-Host "VALIDAÇÃO LOCAL CONCLUÍDA" -ForegroundColor Green
Write-Host "O gateway MCP precisa ser instalado com connectors\mcp-gateway\install.ps1 antes de testar a integração com um host MCP."
