param(
    [Parameter(Mandatory = $true)][string]$WorldId,
    [switch]$AllowMaker
)
$ErrorActionPreference = 'Stop'
$discordWebhook = [Environment]::GetEnvironmentVariable('DE_DISCORD_WEBHOOK_URL', 'User')
if ($discordWebhook -notmatch '^https://discord\.com/api/webhooks/[0-9]+/[A-Za-z0-9_-]+$') {
    throw 'DE_DISCORD_WEBHOOK_URL is missing or invalid. Do not paste the secret into chat.'
}
if ([string]::IsNullOrWhiteSpace($WorldId)) { throw 'WorldId is required.' }
$discordConfiguration = @{
    enabled = $true
    worldId = $WorldId
    allowMaker = [bool]$AllowMaker
    webhook = $discordWebhook
} | ConvertTo-Json -Compress
Set-Clipboard -Value $discordConfiguration
$discordWebhook = $null
$discordConfiguration = $null
Write-Host 'Notification-only config copied. Paste only into DE_SUPPORT_DISCORD_PRIVATE_V1 / config in the intended MSW environment. Clear the clipboard after use.'
