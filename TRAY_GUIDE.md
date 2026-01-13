# 🎙️ Notter System Tray Quick Start Guide

## What is System Tray Mode?

System tray mode runs Notter completely in the background with a small icon in your Windows taskbar (bottom-right corner, near the clock). No console windows clutter your screen!

## First Time Setup

1. **Install dependencies** (one-time):
   ```powershell
   pip install -r requirements.txt
   ```

2. **Pull Ollama model** (one-time):
   ```bash
   ollama pull llama3.2
   ```

3. **Create desktop shortcut** (optional):
   ```powershell
   .\create-tray-shortcut.ps1
   ```

## How to Start

### Method 1: Double-Click (Easiest)
- Double-click `start-tray.bat`
- That's it! Look for the 🎙️ icon in your taskbar

### Method 2: Desktop Shortcut
- After running `create-tray-shortcut.ps1`, double-click "Notter" on desktop
- Runs completely in background

## Using the System Tray Icon

**Left-click or double-click:**
- Opens Notter web interface in your browser

**Right-click:**
- **Open Notter** - Opens web interface
- **Restart Services** - Restarts Flask if something goes wrong
- **Quit** - Stops Notter completely

## Features

✅ **Silent Operation** - No console windows
✅ **Auto-Recovery** - Automatically restarts if Flask crashes
✅ **Notifications** - Shows Windows notifications for status updates
✅ **Easy Access** - Always available in your taskbar
✅ **Clean Exit** - Properly stops all services when you quit

## Troubleshooting

**Icon doesn't appear:**
- Check Windows taskbar settings: "Select which icons appear on the taskbar"
- Look in the overflow area (click the ^ arrow near the clock)

**Can't open web interface:**
- Right-click icon and select "Restart Services"
- Check that port 6000 isn't being used by another application

**Ollama errors:**
- Make sure Ollama is installed from https://ollama.ai
- Verify you've run `ollama pull llama3.2`

## What Runs in Background?

1. **Ollama** - Local LLM for AI chat (if not already running)
2. **Flask Server** - Web application on port 6000
3. **Monitor Thread** - Watches Flask and restarts if needed
4. **System Tray Icon** - Your control center

## Tips

💡 **Add to Windows Startup:**
- Press `Win + R`, type `shell:startup`, press Enter
- Copy the desktop shortcut into this folder
- Notter will start automatically when Windows boots

💡 **Check Status:**
- Hover over the tray icon to see service status

💡 **Quick Access:**
- Pin the web interface to your browser bookmarks
- http://localhost:6000

## Differences from Console Mode

| Feature | System Tray | Console Window |
|---------|-------------|----------------|
| Background running | ✅ Yes | ❌ No |
| Shows output | ❌ No | ✅ Yes |
| Auto-restart | ✅ Yes | ❌ No |
| Clean desktop | ✅ Yes | ❌ No |
| Easy debugging | ❌ No | ✅ Yes |

**Recommendation:** Use system tray for daily use, console mode for debugging.
