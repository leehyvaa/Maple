param(
    [string]$CacheRoot = (Join-Path $env:LOCALAPPDATA "DungeonExplorers/reference-cache/msw-official-docs"),
    [switch]$DownloadMissing
)
$ErrorActionPreference = "Stop"
$projectRoot = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot "../.."))
$assetsRoot = [IO.Path]::GetFullPath((Join-Path $projectRoot "Docs/MapleStoryWorldsOfficialDocs/assets"))
$cachePath = [IO.Path]::GetFullPath($CacheRoot)
$comparison = [StringComparison]::OrdinalIgnoreCase
if ($cachePath.Equals($projectRoot, $comparison) -or $cachePath.StartsWith($projectRoot + [IO.Path]::DirectorySeparatorChar, $comparison)) {
    throw "Reference cache must be outside the project."
}
New-Item -ItemType Directory -Path $cachePath -Force | Out-Null
foreach ($name in @("media", "attachments")) {
    $source = [IO.Path]::GetFullPath((Join-Path $assetsRoot $name))
    $target = [IO.Path]::GetFullPath((Join-Path $cachePath $name))
    if (-not $source.StartsWith($assetsRoot + [IO.Path]::DirectorySeparatorChar, $comparison) -or
        -not $target.StartsWith($cachePath + [IO.Path]::DirectorySeparatorChar, $comparison)) {
        throw "Invalid reference cache path."
    }
    if (Test-Path -LiteralPath $source) {
        $item = Get-Item -LiteralPath $source -Force
        if ($item.Attributes -band [IO.FileAttributes]::ReparsePoint) {
            $existing = [IO.Path]::GetFullPath([string]$item.Target[0])
            if (-not $existing.Equals($target, $comparison)) { throw "Existing link targets a different cache: $source" }
            continue
        }
        if (Test-Path -LiteralPath $target) {
            if (@(Get-ChildItem -LiteralPath $target -Force).Count -gt 0) {
                throw "Both local assets and cache exist; refusing to overwrite either: $name"
            }
            Remove-Item -LiteralPath $target
        }
        Move-Item -LiteralPath $source -Destination $target
    } else {
        New-Item -ItemType Directory -Path $target -Force | Out-Null
    }
    New-Item -ItemType Junction -Path $source -Target $target | Out-Null
}
if ($DownloadMissing) {
    $manifest = Join-Path $assetsRoot "manifest.jsonl"
    foreach ($line in [IO.File]::ReadLines($manifest)) {
        if ([string]::IsNullOrWhiteSpace($line)) { continue }
        $entry = $line | ConvertFrom-Json
        if ($entry.status -ne "downloaded" -or $entry.localFile -notmatch '^assets/(media|attachments)/') { continue }
        $relative = $entry.localFile.Substring(7)
        $destination = [IO.Path]::GetFullPath((Join-Path $cachePath $relative))
        if (-not $destination.StartsWith($cachePath + [IO.Path]::DirectorySeparatorChar, $comparison)) { throw "Invalid asset path" }
        if (Test-Path -LiteralPath $destination) { continue }
        New-Item -ItemType Directory -Path ([IO.Path]::GetDirectoryName($destination)) -Force | Out-Null
        $partial = $destination + ".partial"
        Invoke-WebRequest -Uri $entry.url -OutFile $partial -UseBasicParsing
        if ((Get-FileHash -LiteralPath $partial -Algorithm SHA256).Hash.ToLowerInvariant() -ne $entry.sha256) {
            throw "Downloaded asset hash differs from the recorded source: $relative"
        }
        Move-Item -LiteralPath $partial -Destination $destination
    }
}
Write-Output ("Official reference assets: " + $cachePath)
