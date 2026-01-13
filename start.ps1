# Notter - Audio Transcription Manager Startup Script

Write-Host "Starting Notter..." -ForegroundColor Cyan

# Check if Ollama is already running
$ollamaProcess = Get-Process -Name "ollama" -ErrorAction SilentlyContinue
if (-not $ollamaProcess) {
    Write-Host "Starting Ollama..." -ForegroundColor Yellow
    Start-Process -FilePath "ollama" -ArgumentList "serve" -WindowStyle Hidden
    Start-Sleep -Seconds 3
} else {
    Write-Host "Ollama is already running" -ForegroundColor Green
}

# Set Ollama host environment variable
$env:OLLAMA_HOST = "http://localhost:11434"

# Start Flask app in background
Write-Host "Starting Flask web server..." -ForegroundColor Yellow
$flaskProcess = Start-Process -FilePath "python" -ArgumentList "app.py" -WindowStyle Hidden -PassThru

# Wait a moment for Flask to start
Start-Sleep -Seconds 2

# Open browser
Write-Host "Opening browser..." -ForegroundColor Yellow
Start-Process "http://localhost:5010"

Write-Host ""
Write-Host "Notter is running!" -ForegroundColor Green
Write-Host "Web UI: http://localhost:5010" -ForegroundColor Cyan
Write-Host ""
Write-Host "To stop the application, press Ctrl+C or close this window" -ForegroundColor Yellow
Write-Host "Flask Process ID: $($flaskProcess.Id)" -ForegroundColor Gray

# Keep the script running and monitor the Flask process
try {
    while ($true) {
        if ($flaskProcess.HasExited) {
            Write-Host "Flask server has stopped" -ForegroundColor Red
            break
        }
        Start-Sleep -Seconds 5
    }
} finally {
    # Cleanup on exit
    Write-Host "Shutting down..." -ForegroundColor Yellow
    if (-not $flaskProcess.HasExited) {
        Stop-Process -Id $flaskProcess.Id -Force -ErrorAction SilentlyContinue
    }
}
