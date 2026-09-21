param([switch]$Uninstall)
$ErrorActionPreference = 'Stop'
$projectRoot = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '../../..'))
$shortcutPath = Join-Path ([Environment]::GetFolderPath('Startup')) 'DungeonExplorers Support Exports.lnk'
if ($Uninstall) {
    if (Test-Path -LiteralPath $shortcutPath) { Remove-Item -LiteralPath $shortcutPath }
    Write-Host 'Automatic startup removed. An already running receiver stops at logout.'
    exit 0
}
$pythonExe = (& python -c 'import sys; print(sys.executable)').Trim()
if ($LASTEXITCODE -ne 0) { throw 'Python is required.' }
$pythonWindowless = Join-Path (Split-Path $pythonExe) 'pythonw.exe'
if (-not (Test-Path -LiteralPath $pythonWindowless)) { throw 'pythonw.exe was not found.' }
$receiverPath = Join-Path $projectRoot 'tools/msw/support_case_receiver.py'
& $pythonExe -X utf8 $receiverPath --check
if ($LASTEXITCODE -ne 0) { throw 'Discord connection check failed. Startup was not installed.' }
$receiverArguments = '-X utf8 "' + $receiverPath + '" --background'
$shortcut = (New-Object -ComObject WScript.Shell).CreateShortcut($shortcutPath)
$shortcut.TargetPath = $pythonWindowless
$shortcut.Arguments = $receiverArguments
$shortcut.WorkingDirectory = $projectRoot
$shortcut.WindowStyle = 7
$shortcut.Description = 'Automatically save complete DungeonExplorers support reports.'
$shortcut.Save()
Start-Process -FilePath $pythonWindowless -ArgumentList $receiverArguments -WorkingDirectory $projectRoot -WindowStyle Hidden
Write-Host 'Installed automatic startup and started the background receiver.'
Write-Host ('Output: ' + (Join-Path $projectRoot 'SupportExports'))
