$ProjectDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$ShortcutPath = Join-Path ([Environment]::GetFolderPath('Desktop')) 'Учёт расходов.lnk'

$WshShell = New-Object -ComObject WScript.Shell
$Shortcut = $WshShell.CreateShortcut($ShortcutPath)
$Shortcut.TargetPath = Join-Path $ProjectDir 'start_server.bat'
$Shortcut.WorkingDirectory = $ProjectDir
$Shortcut.IconLocation = "$env:SystemRoot\System32\shell32.dll,165"
$Shortcut.Description = 'Запуск приложения «Учёт расходов»'
$Shortcut.Save()

Write-Host "Ярлык создан: $ShortcutPath"

