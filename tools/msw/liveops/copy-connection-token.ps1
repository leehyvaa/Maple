param(
    [string]$IdentityFile = (Join-Path $env:USERPROFILE 'Downloads/ssh-key-2026-09-22.key')
)
$ErrorActionPreference = 'Stop'
# Keep the secret in process memory and the clipboard only. Never echo SSH stdout.
$script = @'
import shlex
from pathlib import Path
values = {}
for line in Path('/etc/dungeon-liveops/secrets.env').read_text().splitlines():
    if not line.strip() or line.lstrip().startswith('#'):
        continue
    key, sep, raw = line.partition('=')
    if sep and key.strip() == 'DE_LIVEOPS_INGEST_TOKEN':
        parts = shlex.split(raw)
        if len(parts) == 1:
            values[key.strip()] = parts[0]
token = values.get('DE_LIVEOPS_INGEST_TOKEN', '')
if not 32 <= len(token) <= 512 or any(c.isspace() for c in token):
    raise SystemExit('Collector credential unavailable')
print(token)
'@
$credential = $script | & ssh -o BatchMode=yes -o StrictHostKeyChecking=yes -o ConnectTimeout=10 -i $IdentityFile opc@168.107.34.109 'sudo /usr/bin/python3.11 -'
if ($LASTEXITCODE -ne 0 -or @($credential).Count -ne 1 -or $credential.Length -lt 32) {
    throw 'Unable to read the collector credential. Clipboard was not changed.'
}
Set-Clipboard -Value $credential
$credential = $null
Write-Host 'Collector token copied. Paste into the in-game server connection setting, then clear the clipboard.'
