param(
    [Parameter(Mandatory = $true, Position = 0)]
    [string]$Source,
    [string]$Model = "base",
    [switch]$SkipTranscript
)

$ErrorActionPreference = "Stop"
$Root = $PSScriptRoot
$Python = Join-Path $Root ".venv\Scripts\python.exe"
if (-not (Test-Path -LiteralPath $Python)) {
    throw "Project environment is missing. Run .\install-windows.ps1 first."
}

$Arguments = @(
    (Join-Path $Root "scripts\video_pipeline.py"),
    "--source", $Source,
    "--model", $Model
)
if ($SkipTranscript) { $Arguments += "--skip-transcript" }

& $Python @Arguments
exit $LASTEXITCODE
