# Create Desktop Shortcut for Notter System Tray

$WshShell = New-Object -ComObject WScript.Shell
$Desktop = [System.Environment]::GetFolderPath('Desktop')
$ShortcutPath = Join-Path $Desktop "Notter.lnk"
$TargetPath = "pythonw"
$Arguments = "`"" + (Join-Path $PSScriptRoot "tray.py") + "`""
$WorkingDirectory = $PSScriptRoot
$IconLocation = "shell32.dll,116"  # Microphone icon

$Shortcut = $WshShell.CreateShortcut($ShortcutPath)
$Shortcut.TargetPath = $TargetPath
$Shortcut.Arguments = $Arguments
$Shortcut.WorkingDirectory = $WorkingDirectory
$Shortcut.IconLocation = $IconLocation
$Shortcut.Description = "Notter - Audio Transcription Manager (System Tray)"
$Shortcut.Save()

Write-Host "Desktop shortcut created successfully!" -ForegroundColor Green
Write-Host "Location: $ShortcutPath" -ForegroundColor Cyan
Write-Host ""
Write-Host "Double-click the shortcut to start Notter in system tray" -ForegroundColor Yellow
