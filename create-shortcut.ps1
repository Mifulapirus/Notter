# Create Desktop Shortcut for Notter

$WshShell = New-Object -ComObject WScript.Shell
$Desktop = [System.Environment]::GetFolderPath('Desktop')
$ShortcutPath = Join-Path $Desktop "Notter.lnk"
$TargetPath = Join-Path $PSScriptRoot "start.bat"
$IconLocation = "shell32.dll,116"  # Microphone icon

$Shortcut = $WshShell.CreateShortcut($ShortcutPath)
$Shortcut.TargetPath = $TargetPath
$Shortcut.WorkingDirectory = $PSScriptRoot
$Shortcut.IconLocation = $IconLocation
$Shortcut.Description = "Notter - Audio Transcription Manager"
$Shortcut.Save()

Write-Host "Desktop shortcut created successfully!" -ForegroundColor Green
Write-Host "Location: $ShortcutPath" -ForegroundColor Cyan
