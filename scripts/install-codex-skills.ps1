param(
    [switch]$Force
)

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
$SourceRoot = Join-Path $Root "skills"
$CodexHome = if ($env:CODEX_HOME) { $env:CODEX_HOME } else { Join-Path $HOME ".codex" }
$DestinationRoot = Join-Path $CodexHome "skills"
$SkillNames = @("analyze-viral-video")

New-Item -ItemType Directory -Force -Path $DestinationRoot | Out-Null
$ResolvedDestinationRoot = [System.IO.Path]::GetFullPath($DestinationRoot)

foreach ($Name in $SkillNames) {
    $Source = Join-Path $SourceRoot $Name
    $Destination = Join-Path $DestinationRoot $Name

    if (-not (Test-Path -LiteralPath (Join-Path $Source "SKILL.md"))) {
        throw "Skill snapshot is incomplete: $Source"
    }

    if (Test-Path -LiteralPath $Destination) {
        if (-not $Force) {
            throw "Skill already exists: $Destination. Re-run with -Force to replace it."
        }

        $ResolvedDestination = [System.IO.Path]::GetFullPath($Destination)
        if (-not $ResolvedDestination.StartsWith(
            $ResolvedDestinationRoot + [System.IO.Path]::DirectorySeparatorChar,
            [System.StringComparison]::OrdinalIgnoreCase
        )) {
            throw "Refusing to replace a path outside the Codex skills directory: $ResolvedDestination"
        }
        Remove-Item -LiteralPath $ResolvedDestination -Recurse -Force
    }

    Copy-Item -LiteralPath $Source -Destination $Destination -Recurse
    Write-Host "Installed $Name to $Destination"
}

Write-Host "Restart Codex or begin a new task before invoking the installed skills."
