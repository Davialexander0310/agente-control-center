$ErrorActionPreference = "Stop"

$CursorHome = Join-Path $env:USERPROFILE ".cursor"
$HooksDir = Join-Path $CursorHome "hooks"
$HookSource = Join-Path $PSScriptRoot "acc_cursor_hook.py"
$HookTarget = Join-Path $HooksDir "acc_cursor_hook.py"
$ConfigPath = Join-Path $CursorHome "hooks.json"

if (-not (Test-Path $HookSource)) {
    throw "Não encontrei acc_cursor_hook.py. Execute o instalador a partir da pasta connectors\\cursor."
}
if (-not (Get-Command python -ErrorAction SilentlyContinue)) {
    throw "Python não foi encontrado no PATH. Instale/adicione Python ao PATH e execute novamente."
}

$RepoRoot = Split-Path (Split-Path $PSScriptRoot -Parent) -Parent
$plainKey = $null
$envFiles = @(
    (Join-Path $RepoRoot "apps\\api\\.env"),
    (Join-Path $RepoRoot ".env")
)
foreach ($envFile in $envFiles) {
    if ($plainKey) { break }
    if (Test-Path $envFile) {
        foreach ($line in Get-Content -LiteralPath $envFile) {
            if ($line -match '^\\s*ACC_API_KEY\\s*=\\s*(.+?)\\s*New-Item -ItemType Directory -Force -Path $HooksDir | Out-Null
Copy-Item -LiteralPath $HookSource -Destination $HookTarget -Force

if (Test-Path $ConfigPath) {
    $stamp = Get-Date -Format "yyyyMMdd-HHmmss"
    Copy-Item -LiteralPath $ConfigPath -Destination "$ConfigPath.backup-$stamp"
    $config = Get-Content -LiteralPath $ConfigPath -Raw -Encoding UTF8 | ConvertFrom-Json
} else {
    $config = [pscustomobject]@{ version = 1; hooks = [pscustomobject]@{} }
}

if ($config.version -ne 1) {
    throw "A versão do hooks.json existente não é 1. Nenhuma configuração foi sobrescrita."
}
if (-not $config.hooks) {
    $config | Add-Member -NotePropertyName hooks -NotePropertyValue ([pscustomobject]@{})
}

$command = 'python "$HOME/.cursor/hooks/acc_cursor_hook.py"'
$events = @("sessionStart", "sessionEnd", "postToolUse", "postToolUseFailure", "stop")
foreach ($event in $events) {
    $property = $config.hooks.PSObject.Properties[$event]
    $items = @()
    if ($property) { $items = @($property.Value) }
    $alreadyAdded = $false
    foreach ($item in $items) {
        if ($item.command -eq $command) { $alreadyAdded = $true }
    }
    if (-not $alreadyAdded) {
        $items += [pscustomobject]@{ command = $command; timeout = 5 }
    }
    $config.hooks | Add-Member -NotePropertyName $event -NotePropertyValue @($items) -Force
}

[System.IO.File]::WriteAllText($ConfigPath, ($config | ConvertTo-Json -Depth 30), [System.Text.UTF8Encoding]::new($false))

[Environment]::SetEnvironmentVariable("ACC_API_KEY", $plainKey, "User")
$plainKey = $null

if (-not [Environment]::GetEnvironmentVariable("ACC_API_BASE_URL", "User")) {
    [Environment]::SetEnvironmentVariable("ACC_API_BASE_URL", "http://127.0.0.1:8000", "User")
}

Write-Host ""
Write-Host "Conector ACC para Cursor instalado." -ForegroundColor Green
Write-Host "Configuração: $ConfigPath"
Write-Host "Backup (se já existia): $ConfigPath.backup-*"
Write-Host "Feche e abra o Cursor para carregar a variável ACC_API_KEY."
Write-Host "Se o ACC estiver em outro endereço, ajuste ACC_API_BASE_URL nas variáveis do Windows."
) {
                $plainKey = $Matches[1].Trim().Trim('"').Trim("'")
                break
            }
        }
    }
}
if (-not $plainKey) {
    $secureKey = Read-Host "Não encontrei ACC_API_KEY nos arquivos .env. Cole a chave do ACC" -AsSecureString
    if ($secureKey.Length -lt 16) {
        throw "A chave parece curta demais. Nenhuma configuração foi alterada."
    }
    $ptr = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($secureKey)
    try {
        $plainKey = [Runtime.InteropServices.Marshal]::PtrToStringBSTR($ptr)
    } finally {
        [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($ptr)
    }
}

New-Item -ItemType Directory -Force -Path $HooksDir | Out-Null
Copy-Item -LiteralPath $HookSource -Destination $HookTarget -Force

if (Test-Path $ConfigPath) {
    $stamp = Get-Date -Format "yyyyMMdd-HHmmss"
    Copy-Item -LiteralPath $ConfigPath -Destination "$ConfigPath.backup-$stamp"
    $config = Get-Content -LiteralPath $ConfigPath -Raw -Encoding UTF8 | ConvertFrom-Json
} else {
    $config = [pscustomobject]@{ version = 1; hooks = [pscustomobject]@{} }
}

if ($config.version -ne 1) {
    throw "A versão do hooks.json existente não é 1. Nenhuma configuração foi sobrescrita."
}
if (-not $config.hooks) {
    $config | Add-Member -NotePropertyName hooks -NotePropertyValue ([pscustomobject]@{})
}

$command = 'python "$HOME/.cursor/hooks/acc_cursor_hook.py"'
$events = @("sessionStart", "sessionEnd", "postToolUse", "postToolUseFailure", "stop")
foreach ($event in $events) {
    $property = $config.hooks.PSObject.Properties[$event]
    $items = @()
    if ($property) { $items = @($property.Value) }
    $alreadyAdded = $false
    foreach ($item in $items) {
        if ($item.command -eq $command) { $alreadyAdded = $true }
    }
    if (-not $alreadyAdded) {
        $items += [pscustomobject]@{ command = $command; timeout = 5 }
    }
    $config.hooks | Add-Member -NotePropertyName $event -NotePropertyValue @($items) -Force
}

[System.IO.File]::WriteAllText($ConfigPath, ($config | ConvertTo-Json -Depth 30), [System.Text.UTF8Encoding]::new($false))

$ptr = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($secureKey)
try {
    $plainKey = [Runtime.InteropServices.Marshal]::PtrToStringBSTR($ptr)
    [Environment]::SetEnvironmentVariable("ACC_API_KEY", $plainKey, "User")
} finally {
    [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($ptr)
    $plainKey = $null
}

if (-not [Environment]::GetEnvironmentVariable("ACC_API_BASE_URL", "User")) {
    [Environment]::SetEnvironmentVariable("ACC_API_BASE_URL", "http://127.0.0.1:8000", "User")
}

Write-Host ""
Write-Host "Conector ACC para Cursor instalado." -ForegroundColor Green
Write-Host "Configuração: $ConfigPath"
Write-Host "Backup (se já existia): $ConfigPath.backup-*"
Write-Host "Feche e abra o Cursor para carregar a variável ACC_API_KEY."
Write-Host "Se o ACC estiver em outro endereço, ajuste ACC_API_BASE_URL nas variáveis do Windows."
