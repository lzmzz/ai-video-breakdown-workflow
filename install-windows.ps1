[CmdletBinding()]
param(
    [string]$InstallDir,
    [switch]$InstallCodexSkill
)

$ErrorActionPreference = "Stop"
$RepoUrl = "https://github.com/lzmzz/ai-video-breakdown-workflow.git"

function Refresh-ProcessPath {
    $MachinePath = [Environment]::GetEnvironmentVariable("Path", "Machine")
    $UserPath = [Environment]::GetEnvironmentVariable("Path", "User")
    $env:Path = @($MachinePath, $UserPath) -join [IO.Path]::PathSeparator
}

function Test-NativeCommand {
    param([string]$Name, [string[]]$Arguments = @("--version"))
    try {
        & $Name @Arguments *> $null
        return $LASTEXITCODE -eq 0
    } catch {
        return $false
    }
}

function Install-WingetPackage {
    param([string]$Id, [string]$Label)
    Write-Host "Installing $Label..."
    & winget install --exact --id $Id `
        --accept-package-agreements --accept-source-agreements --disable-interactivity
    if ($LASTEXITCODE -ne 0) {
        throw "winget failed to install $Label ($Id)."
    }
    Refresh-ProcessPath
}

if (-not (Get-Command winget -ErrorAction SilentlyContinue)) {
    throw "winget is required. Install or update Microsoft App Installer, then run this script again: https://aka.ms/getwinget"
}

Write-Host "Checking Python 3.12, Git, FFmpeg, and FFprobe..."
if (-not (Test-NativeCommand "py" @("-3.12", "--version"))) {
    Install-WingetPackage "Python.Python.3.12" "Python 3.12"
}
if (-not (Test-NativeCommand "git")) {
    Install-WingetPackage "Git.Git" "Git"
}
if (-not ((Test-NativeCommand "ffmpeg" @("-version")) -and (Test-NativeCommand "ffprobe" @("-version")))) {
    Install-WingetPackage "Gyan.FFmpeg" "FFmpeg"
}

Refresh-ProcessPath
if (-not (Test-NativeCommand "py" @("-3.12", "--version"))) {
    throw "Python 3.12 was installed but is not available yet. Reopen PowerShell and run this script again."
}
if (-not (Test-NativeCommand "git")) {
    throw "Git was installed but is not available yet. Reopen PowerShell and run this script again."
}
if (-not ((Test-NativeCommand "ffmpeg" @("-version")) -and (Test-NativeCommand "ffprobe" @("-version")))) {
    throw "FFmpeg was installed but is not available yet. Reopen PowerShell and run this script again."
}

$BundledSetup = Join-Path $PSScriptRoot "scripts\setup-video-intelligence.ps1"
if (Test-Path -LiteralPath $BundledSetup) {
    $RepoRoot = $PSScriptRoot
} else {
    if (-not $InstallDir) {
        $Documents = [Environment]::GetFolderPath("MyDocuments")
        if (-not $Documents) { $Documents = $HOME }
        $InstallDir = Join-Path $Documents "ai-video-breakdown-workflow"
    }
    $RepoRoot = [IO.Path]::GetFullPath($InstallDir)
    if (Test-Path -LiteralPath $RepoRoot) {
        if (-not (Test-Path -LiteralPath (Join-Path $RepoRoot "scripts\setup-video-intelligence.ps1"))) {
            throw "Install directory already exists but is not this project: $RepoRoot"
        }
        Write-Host "Using the existing project directory: $RepoRoot"
    } else {
        Write-Host "Downloading the public repository..."
        & git clone $RepoUrl $RepoRoot
        if ($LASTEXITCODE -ne 0) { throw "Failed to clone $RepoUrl" }
    }
}

$Setup = Join-Path $RepoRoot "scripts\setup-video-intelligence.ps1"
& $Setup
if ($LASTEXITCODE -ne 0) { throw "Project environment setup failed." }

if ($InstallCodexSkill) {
    & (Join-Path $RepoRoot "scripts\install-codex-skills.ps1")
    if ($LASTEXITCODE -ne 0) { throw "Codex skill installation failed." }
}

Write-Host ""
Write-Host "All checks passed. The project is ready: $RepoRoot"
Write-Host "Run a video with:"
Write-Host "  Set-Location `"$RepoRoot`""
Write-Host '  .\run-windows.ps1 "VIDEO_URL"'
if (-not $InstallCodexSkill) {
    Write-Host "Optional Codex skill: .\scripts\install-codex-skills.ps1"
}
