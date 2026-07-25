<#
.SYNOPSIS
    Mirrors the msw-* agent skills from .agents/skills into .kiro/skills so the
    Kiro agent can auto-discover them.

.DESCRIPTION
    The canonical skill source in this repo is .agents/skills (tracked in git,
    managed by the .mswai toolchain + skills-lock.json). Kiro only scans
    .kiro/skills, so the two locations have to be kept in sync.

    A directory junction would normally be the right tool here, but this repo
    lives on an exFAT volume, which has no reparse-point support. Junctions and
    symlinks therefore fail with ERROR_INVALID_FUNCTION regardless of
    privileges. A mirrored copy is the portable alternative.

    A manifest at .kiro/skills/.mirrored-from-agents.json records which skills
    this script owns, so stale mirrors can be purged without ever touching
    skills installed directly through Kiro's "Import a skill" UI. The manifest
    lives beside the skill folders (not inside them) so each mirror stays a
    byte-exact copy of its source.

.PARAMETER Quiet
    Suppress per-skill output; only emit the summary line.

.EXAMPLE
    powershell -ExecutionPolicy Bypass -File tools/sync_kiro_skills.ps1
#>
[CmdletBinding()]
param(
    [switch]$Quiet
)

$ErrorActionPreference = 'Stop'

$RepoRoot     = Split-Path -Parent $PSScriptRoot
$SourceRoot   = Join-Path $RepoRoot '.agents\skills'
$TargetRoot   = Join-Path $RepoRoot '.kiro\skills'
$ManifestPath = Join-Path $TargetRoot '.mirrored-from-agents.json'

function Write-Step {
    param([string]$Message)
    if (-not $Quiet) { Write-Host $Message }
}

if (-not (Test-Path -LiteralPath $SourceRoot)) {
    Write-Error "Skill source not found: $SourceRoot"
    exit 1
}

New-Item -ItemType Directory -Path $TargetRoot -Force | Out-Null

# A valid skill is a directory containing SKILL.md (Agent Skills standard).
$sourceSkills = @(Get-ChildItem -LiteralPath $SourceRoot -Directory |
    Where-Object { Test-Path -LiteralPath (Join-Path $_.FullName 'SKILL.md') })

if ($sourceSkills.Count -eq 0) {
    Write-Error "No skill directories with SKILL.md found under $SourceRoot"
    exit 1
}

# Skills this script mirrored on a previous run. Anything not in here is
# treated as user-owned and is never deleted.
$previouslyMirrored = @()
if (Test-Path -LiteralPath $ManifestPath) {
    try {
        $previouslyMirrored = @((Get-Content -LiteralPath $ManifestPath -Raw |
            ConvertFrom-Json).skills)
    } catch {
        Write-Step "  warning: unreadable manifest, purge step will be skipped"
        $previouslyMirrored = @()
    }
}

$copied  = 0
$current = 0
$failed  = @()

foreach ($skill in $sourceSkills) {
    $dest = Join-Path $TargetRoot $skill.Name

    # /MIR makes dest a byte-exact copy of source (adds, updates, deletes).
    # Scoped to one skill folder so unrelated skills are never touched.
    $null = & robocopy.exe $skill.FullName $dest `
        /MIR /NFL /NDL /NJH /NJS /NP /R:2 /W:1
    $code = $LASTEXITCODE

    # robocopy exit code is a bit field: 1 = files copied, 2 = extras present,
    # 4 = mismatches, 8+ = failure.
    if ($code -ge 8) {
        $failed += "$($skill.Name) (robocopy exit $code)"
        continue
    }

    if ($code -band 1) {
        $copied++
        Write-Step "  synced      $($skill.Name)"
    } else {
        $current++
        Write-Step "  up-to-date  $($skill.Name)"
    }
}

# Purge mirrors whose source skill is gone. Only names recorded in the previous
# manifest are eligible, so hand-installed Kiro skills survive untouched.
$sourceNames = @($sourceSkills.Name)
$purged = 0
foreach ($name in $previouslyMirrored) {
    if ($sourceNames -contains $name) { continue }
    $stale = Join-Path $TargetRoot $name
    if (-not (Test-Path -LiteralPath $stale)) { continue }
    Remove-Item -LiteralPath $stale -Recurse -Force
    $purged++
    Write-Step "  purged      $name"
}

if ($failed.Count -gt 0) {
    Write-Error ("kiro-skills sync failed for: " + ($failed -join ', '))
    exit 1
}

[pscustomobject]@{
    generatedBy = 'tools/sync_kiro_skills.ps1'
    generatedAt = (Get-Date).ToString('o')
    source      = '.agents/skills'
    note        = 'Auto-generated mirror. Edit the source, not these copies.'
    skills      = $sourceNames
} | ConvertTo-Json -Depth 3 |
    Set-Content -LiteralPath $ManifestPath -Encoding UTF8

Write-Host ("kiro-skills sync: {0} skill(s) available ({1} synced, {2} up-to-date, {3} purged)" -f `
    $sourceSkills.Count, $copied, $current, $purged)
exit 0
