# Start Notter in System Tray

Write-Host "Starting Notter in system tray..." -ForegroundColor Cyan

# Check if pystray is installed
$pystrayInstalled = python -c "import pystray" 2>$null
if ($LASTEXITCODE -ne 0) {
    Write-Host "Installing system tray dependencies..." -ForegroundColor Yellow
    pip install pystray pillow
    Write-Host ""
}

# Start the tray application (no console window)
Start-Process -FilePath "pythonw" -ArgumentList "tray.py" -WindowStyle Hidden

Write-Host "Notter is starting in system tray..." -ForegroundColor Green
Write-Host "Look for the microphone icon in your taskbar notification area" -ForegroundColor Cyan
Write-Host ""
Write-Host "Right-click the icon to:" -ForegroundColor Yellow
Write-Host "  - Open web interface" -ForegroundColor Gray
Write-Host "  - Restart services" -ForegroundColor Gray
Write-Host "  - Quit application" -ForegroundColor Gray

Start-Sleep -Seconds 2
