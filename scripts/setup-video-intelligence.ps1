param(
    [string]$PythonExe = "py",
    [string[]]$PythonArgs = @("-3.12"),
    [switch]$ForceRefreshSource
)

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
$Tools = Join-Path $Root ".tools"
$Source = Join-Path $Tools "Douyin_TikTok_Download_API"
$Venv = Join-Path $Root ".venv"
$Commit = "42784ffc83a72a516bfe952153ad7e2a3998d16c"

New-Item -ItemType Directory -Force -Path $Tools | Out-Null

if ($ForceRefreshSource -and (Test-Path -LiteralPath $Source)) {
    Write-Host "Refreshing the pinned downloader source..."
    $ResolvedTools = (Resolve-Path $Tools).Path
    $ResolvedSource = [System.IO.Path]::GetFullPath($Source)
    if (-not $ResolvedSource.StartsWith($ResolvedTools + [System.IO.Path]::DirectorySeparatorChar)) {
        throw "Refusing to remove a path outside the tools directory: $ResolvedSource"
    }
    Remove-Item -LiteralPath $ResolvedSource -Recurse -Force
}

if (-not (Test-Path -LiteralPath $Source)) {
    Write-Host "Downloading the pinned Douyin/TikTok downloader source..."
    $Zip = Join-Path $Tools "douyin-api-$Commit.zip"
    $Expanded = Join-Path $Tools "Douyin_TikTok_Download_API-$Commit"
    Invoke-WebRequest `
        -Uri "https://codeload.github.com/Evil0ctal/Douyin_TikTok_Download_API/zip/$Commit" `
        -OutFile $Zip
    Expand-Archive -LiteralPath $Zip -DestinationPath $Tools -Force
    Move-Item -LiteralPath $Expanded -Destination $Source
    Remove-Item -LiteralPath $Zip -Force
}

if (-not (Test-Path -LiteralPath $Venv)) {
    Write-Host "Creating the Python 3.12 virtual environment..."
    & $PythonExe @PythonArgs -m venv $Venv
    if ($LASTEXITCODE -ne 0) { throw "Failed to create the Python environment." }
}

$VenvPython = Join-Path $Venv "Scripts\python.exe"
Write-Host "Upgrading pip..."
& $VenvPython -m pip install --upgrade pip
$UpstreamRequirements = Get-Content (Join-Path $Source "requirements.txt") |
    Where-Object { $_ -and $_ -notmatch '^click==' }
Write-Host "Installing downloader dependencies..."
& $VenvPython -m pip install @UpstreamRequirements
Write-Host "Installing transcription and video-analysis dependencies..."
& $VenvPython -m pip install -r (Join-Path $Root "requirements-video-intelligence.txt")
Write-Host "Checking the installed dependency set..."
& $VenvPython -m pip check

Write-Host "Installation complete."
Write-Host '.\.venv\Scripts\python.exe .\scripts\video_pipeline.py --source "VIDEO_URL"'
