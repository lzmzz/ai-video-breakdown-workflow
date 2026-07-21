param(
    [int]$Port = 8765
)

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
$Venv = Join-Path $Root ".venv"
$Python = Join-Path $Venv "Scripts\python.exe"
$Tools = Join-Path $Root ".tools"
$PidFile = Join-Path $Tools "douyin-login-bridge.pid"
$LogDir = Join-Path $Root "workspace\_logs"
$StdoutLog = Join-Path $LogDir "douyin-login-bridge.out.log"
$StderrLog = Join-Path $LogDir "douyin-login-bridge.err.log"

if (-not (Test-Path -LiteralPath $Python)) {
    throw "Project Python environment is missing. Run scripts/setup-video-intelligence.ps1 first."
}

$Existing = $null
try {
    $Existing = Invoke-RestMethod -Uri "http://127.0.0.1:$Port/local-auth/status" -TimeoutSec 2
} catch {
    $Existing = $null
}
if ($Existing -and $Existing.bridge -eq "ready") {
    throw "The login bridge is already running. Stop it before generating a new token."
}

New-Item -ItemType Directory -Force -Path $Tools, $LogDir | Out-Null
$Bytes = New-Object byte[] 32
$Generator = [System.Security.Cryptography.RandomNumberGenerator]::Create()
try {
    $Generator.GetBytes($Bytes)
} finally {
    $Generator.Dispose()
}
$Token = [BitConverter]::ToString($Bytes).Replace("-", "").ToLowerInvariant()

$Arguments = @(
    "-m", "uvicorn", "scripts.douyin_login_bridge:app",
    "--host", "127.0.0.1", "--port", "$Port", "--no-access-log"
)

$Process = $null
$env:DOUYIN_BRIDGE_TOKEN = $Token
try {
    $Process = Start-Process `
        -FilePath $Python `
        -ArgumentList $Arguments `
        -WorkingDirectory $Root `
        -WindowStyle Hidden `
        -RedirectStandardOutput $StdoutLog `
        -RedirectStandardError $StderrLog `
        -PassThru
} finally {
    Remove-Item Env:DOUYIN_BRIDGE_TOKEN -ErrorAction SilentlyContinue
}

Set-Content -LiteralPath $PidFile -Value $Process.Id -Encoding ascii
$Ready = $false
for ($Attempt = 0; $Attempt -lt 45; $Attempt++) {
    if ($Process.HasExited) { break }
    try {
        $Status = Invoke-RestMethod -Uri "http://127.0.0.1:$Port/local-auth/status" -TimeoutSec 2
        if ($Status.bridge -eq "ready") {
            $Ready = $true
            break
        }
    } catch {
        Start-Sleep -Milliseconds 500
    }
}

if (-not $Ready) {
    if (-not $Process.HasExited) { Stop-Process -Id $Process.Id -Force }
    Remove-Item -LiteralPath $PidFile -Force -ErrorAction SilentlyContinue
    throw "Login bridge failed to start. See workspace/_logs/douyin-login-bridge.err.log"
}

$Extension = Join-Path $Root "tools\douyin-login-bridge-extension"
Write-Host "Douyin local login bridge started."
Write-Host "Extension directory: $Extension"
Write-Host "One-time token: $Token"
Write-Host "Paste the token into the extension and click the connect button."
