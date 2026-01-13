#!/usr/bin/env python3
"""
Notter Launcher - Cross-platform startup script
Launches Ollama and Flask web server, then opens browser
"""

import os
import sys
import time
import subprocess
import webbrowser
import platform
from pathlib import Path

def is_process_running(process_name):
    """Check if a process is running."""
    try:
        if platform.system() == "Windows":
            output = subprocess.check_output(['tasklist'], shell=True).decode()
            return process_name.lower() in output.lower()
        else:
            output = subprocess.check_output(['ps', 'aux']).decode()
            return process_name in output
    except:
        return False

def start_ollama():
    """Start Ollama if not already running."""
    print("🔍 Checking Ollama...")
    
    if is_process_running("ollama"):
        print("✅ Ollama is already running")
        return None
    
    print("🚀 Starting Ollama...")
    try:
        if platform.system() == "Windows":
            process = subprocess.Popen(
                ["ollama", "serve"],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                creationflags=subprocess.CREATE_NO_WINDOW
            )
        else:
            process = subprocess.Popen(
                ["ollama", "serve"],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL
            )
        time.sleep(3)
        print("✅ Ollama started")
        return process
    except FileNotFoundError:
        print("⚠️  Ollama not found. Please install from https://ollama.ai")
        return None

def start_flask():
    """Start Flask web server."""
    print("🚀 Starting Flask web server...")
    
    # Set environment variable
    os.environ['OLLAMA_HOST'] = 'http://localhost:11434'
    
    try:
        if platform.system() == "Windows":
            process = subprocess.Popen(
                [sys.executable, "app.py"],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                creationflags=subprocess.CREATE_NO_WINDOW
            )
        else:
            process = subprocess.Popen(
                [sys.executable, "app.py"],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL
            )
        time.sleep(2)
        print("✅ Flask server started")
        return process
    except Exception as e:
        print(f"❌ Failed to start Flask: {e}")
        return None

def main():
    """Main launcher function."""
    print("\n" + "="*50)
    print("  🎙️  Notter - Audio Transcription Manager")
    print("="*50 + "\n")
    
    # Change to script directory
    os.chdir(Path(__file__).parent)
    
    # Start services
    ollama_process = start_ollama()
    flask_process = start_flask()
    
    if not flask_process:
        print("\n❌ Failed to start. Please check your installation.")
        sys.exit(1)
    
    # Open browser
    print("🌐 Opening browser...")
    time.sleep(1)
    webbrowser.open("http://localhost:5010")
    
    print("\n" + "="*50)
    print("✅ Notter is running!")
    print("   Web UI: http://localhost:5010")
    print("="*50)
    print("\nPress Ctrl+C to stop the application\n")
    
    # Keep running and monitor
    try:
        while True:
            if flask_process.poll() is not None:
                print("\n❌ Flask server stopped unexpectedly")
                break
            time.sleep(5)
    except KeyboardInterrupt:
        print("\n\n🛑 Shutting down...")
        
        # Cleanup
        if flask_process and flask_process.poll() is None:
            flask_process.terminate()
            flask_process.wait(timeout=5)
        
        print("✅ Stopped successfully")

if __name__ == "__main__":
    main()
