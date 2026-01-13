@echo off
title Notter System Tray

echo Starting Notter in system tray...
echo.

REM Install required packages if needed
python -c "import pystray" 2>NUL
if errorlevel 1 (
    echo Installing system tray dependencies...
    pip install pystray pillow
    echo.
)

REM Start the tray application
pythonw tray.py

REM pythonw runs without console window
REM If you want to see console output for debugging, use: python tray.py
