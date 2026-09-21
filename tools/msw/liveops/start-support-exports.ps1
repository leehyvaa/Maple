$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath (Join-Path $PSScriptRoot '../../..')
$botToken = [Environment]::GetEnvironmentVariable('DE_DISCORD_BOT_TOKEN', 'User')
if (-not $botToken) { $botToken = $env:DE_DISCORD_BOT_TOKEN }
if (-not $botToken) {
    Write-Host 'Create/invite your Discord bot first. Enable Message Content Intent and grant View Channel + Read Message History.'
    $secureToken = Read-Host 'Paste the BOT token here (hidden; never paste it into chat)' -AsSecureString
    $tokenPointer = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($secureToken)
    try { $botToken = [Runtime.InteropServices.Marshal]::PtrToStringBSTR($tokenPointer) }
    finally { [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($tokenPointer) }
    if (-not $botToken) { throw 'No bot token entered.' }
    [Environment]::SetEnvironmentVariable('DE_DISCORD_BOT_TOKEN', $botToken, 'User')
}
$env:DE_DISCORD_BOT_TOKEN = $botToken
$botToken = $null
& (Join-Path $PSScriptRoot 'install-support-exports.ps1')
