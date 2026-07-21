$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
$Venv = Join-Path $Root ".venv"
$Python = [System.IO.Path]::GetFullPath((Join-Path $Venv "Scripts\python.exe"))
$PidFile = Join-Path (Join-Path $Root ".tools") "douyin-login-bridge.pid"

if (-not (Test-Path -LiteralPath $PidFile)) {
    Write-Host "Login bridge is not running."
    exit 0
}

$ProcessId = [int](Get-Content -LiteralPath $PidFile -Raw).Trim()
$ProcessInfo = Get-CimInstance Win32_Process -Filter "ProcessId = $ProcessId"
if ($null -eq $ProcessInfo) {
    Remove-Item -LiteralPath $PidFile -Force
    Write-Host "Login bridge process is already gone; runtime state was cleaned."
    exit 0
}

$ExecutableMatches = $ProcessInfo.ExecutablePath -and
    [string]::Equals(
        [System.IO.Path]::GetFullPath($ProcessInfo.ExecutablePath),
        $Python,
        [System.StringComparison]::OrdinalIgnoreCase
    )
$CommandMatches = $ProcessInfo.CommandLine -and
    $ProcessInfo.CommandLine.Contains("scripts.douyin_login_bridge:app")

if (-not ($ExecutableMatches -and $CommandMatches)) {
    throw "PID file does not identify this project's login bridge; refusing to stop it."
}

Stop-Process -Id $ProcessId -Force
Remove-Item -LiteralPath $PidFile -Force
Write-Host "Douyin local login bridge stopped; the in-memory session is gone."
