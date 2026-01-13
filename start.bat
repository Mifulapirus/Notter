@echo off
title Notter - Audio Transcription Manager

echo Starting Notter...
echo.

REM Check if Ollama is running
tasklist /FI "IMAGENAME eq ollama.exe" 2>NUL | find /I /N "ollama.exe">NUL
if "%ERRORLEVEL%"=="0" (
    echo [OK] Ollama is already running
) else (
    echo [*] Starting Ollama...
    start /B ollama serve >NUL 2>&1
    timeout /t 3 /nobreak >NUL
)

REM Set environment variable
set OLLAMA_HOST=http://localhost:11434

echo [*] Starting Flask web server...
start /B python app.py

REM Wait for Flask to start
timeout /t 2 /nobreak >NUL

echo [*] Opening browser...
start http://localhost:5010

echo.
echo ======================================
echo   Notter is running!
echo   Web UI: http://localhost:5010
echo ======================================
echo.
echo Press Ctrl+C to stop the application
echo.

REM Keep window open
pause
