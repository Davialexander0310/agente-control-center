$ErrorActionPreference = "Stop"
$RepoRoot = (Resolve-Path (Join-Path $PSScriptRoot "..\..")).Path
$ServerPath = Join-Path $PSScriptRoot "server.py"
$EnvPath = Join-Path $RepoRoot "apps\api\.env"

$PythonCandidates = @(
    (Join-Path $RepoRoot ".venv\Scripts\python.exe"),
    (Join-Path $RepoRoot "apps\api\.venv\Scripts\python.exe")
)
$Python = $PythonCandidates | Where-Object { Test-Path $_ } | Select-Object -First 1
if (-not $Python) {
    $Python = (Get-Command python -ErrorAction Stop).Source
}

if (Test-Path $EnvPath) {
    foreach ($Line in Get-Content $EnvPath) {
        if ($Line -match '^\s*ACC_API_KEY\s*=\s*(.*)\s*$') {
            $Value = $Matches[1].Trim().Trim('"').Trim("'")
            if ($Value) { $env:ACC_API_KEY = $Value }
        }
    }
}

if (-not $env:ACC_API_KEY) {
    [Console]::Error.WriteLine("ACC_API_KEY não encontrada. Verifique apps/api/.env.")
    exit 1
}

if (-not $env:ACC_API_BASE_URL) {
    $env:ACC_API_BASE_URL = "http://127.0.0.1:8000"
}

& $Python -c "from mcp.server.mcpserver import MCPServer" 2>$null
if ($LASTEXITCODE -ne 0) {
    [Console]::Error.WriteLine("Dependência MCP ausente. Execute connectors\mcp-gateway\install.ps1.")
    exit 1
}

& $Python $ServerPath
exit $LASTEXITCODE
