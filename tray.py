"""
Notter System Tray Application
Runs Flask server and Ollama in background with system tray icon
"""

import os
import sys
import time
import subprocess
import webbrowser
import threading
from pathlib import Path

# Check if pystray is available, if not, provide instructions
try:
    import pystray
    from pystray import MenuItem as item
    from PIL import Image, ImageDraw
except ImportError:
    print("Installing required packages...")
    subprocess.check_call([sys.executable, "-m", "pip", "install", "pystray", "pillow"])
    import pystray
    from pystray import MenuItem as item
    from PIL import Image, ImageDraw

class NotterTray:
    def __init__(self):
        self.flask_process = None
        self.ollama_process = None
        self.icon = None
        self.running = False
        
    def create_icon_image(self):
        """Create a simple microphone icon."""
        # Create a 64x64 image with a microphone symbol
        width = 64
        height = 64
        image = Image.new('RGB', (width, height), 'white')
        dc = ImageDraw.Draw(image)
        
        # Draw microphone shape
        # Microphone body (rectangle)
        dc.rectangle([24, 10, 40, 35], fill='#2563eb', outline='#1d4ed8')
        # Microphone stand (line)
        dc.rectangle([30, 35, 34, 50], fill='#2563eb')
        # Microphone base (ellipse)
        dc.ellipse([20, 48, 44, 54], fill='#2563eb')
        
        return image
    
    def is_process_running(self, process_name):
        """Check if a process is running."""
        try:
            output = subprocess.check_output(['tasklist'], shell=True).decode()
            return process_name.lower() in output.lower()
        except:
            return False
    
    def start_ollama(self):
        """Start Ollama if not already running."""
        if self.is_process_running("ollama"):
            print("Ollama is already running")
            return None
        
        print("Starting Ollama...")
        try:
            process = subprocess.Popen(
                ["ollama", "serve"],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                creationflags=subprocess.CREATE_NO_WINDOW
            )
            time.sleep(3)
            return process
        except FileNotFoundError:
            print("Warning: Ollama not found")
            return None
    
    def start_flask(self):
        """Start Flask web server."""
        print("Starting Flask server...")
        
        # Set environment variable
        os.environ['OLLAMA_HOST'] = 'http://localhost:11434'
        
        # Change to script directory
        os.chdir(Path(__file__).parent)
        
        try:
            process = subprocess.Popen(
                [sys.executable, "app.py"],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                creationflags=subprocess.CREATE_NO_WINDOW
            )
            time.sleep(2)
            return process
        except Exception as e:
            print(f"Failed to start Flask: {e}")
            return None
    
    def open_browser(self, icon, item):
        """Open the web interface in browser."""
        webbrowser.open("http://localhost:5010")
    
    def quit_app(self, icon, item):
        """Quit the application."""
        self.running = False
        
        # Stop Flask
        if self.flask_process and self.flask_process.poll() is None:
            self.flask_process.terminate()
            try:
                self.flask_process.wait(timeout=5)
            except:
                self.flask_process.kill()
        
        # Stop Ollama if we started it
        if self.ollama_process and self.ollama_process.poll() is None:
            self.ollama_process.terminate()
            try:
                self.ollama_process.wait(timeout=5)
            except:
                self.ollama_process.kill()
        
        # Stop the icon
        if self.icon:
            self.icon.stop()
    
    def show_logs(self, icon, item):
        """Open a console window showing Flask logs."""
        script_dir = Path(__file__).parent
        batch_file = script_dir / "show-logs.bat"
        
        try:
            # Launch the batch file which opens a new console
            subprocess.Popen(
                f'cmd /c start "Notter Logs" cmd /k "{batch_file}"',
                shell=True,
                cwd=script_dir
            )
            
            if self.icon:
                self.icon.notify("Log viewer opened - check taskbar", "Notter")
        except Exception as e:
            if self.icon:
                self.icon.notify(f"Failed to open logs: {str(e)}", "Notter")
            print(f"Error opening logs: {e}")
    
    def check_status(self, icon, item):
        """Check status of services."""
        flask_status = "Running" if self.flask_process and self.flask_process.poll() is None else "Stopped"
        ollama_status = "Running" if self.is_process_running("ollama") else "Stopped"
        
        # Update icon title with status
        self.icon.title = f"Notter\nFlask: {flask_status}\nOllama: {ollama_status}"
        
        return f"Flask: {flask_status}, Ollama: {ollama_status}"
    
    def restart_services(self, icon, item):
        """Restart Flask server."""
        print("Restarting services...")
        
        # Stop Flask
        if self.flask_process and self.flask_process.poll() is None:
            self.flask_process.terminate()
            self.flask_process.wait(timeout=5)
        
        # Restart Flask
        self.flask_process = self.start_flask()
        
        if self.flask_process:
            self.icon.notify("Services restarted successfully", "Notter")
    
    def monitor_processes(self):
        """Monitor Flask process and restart if needed."""
        while self.running:
            if self.flask_process and self.flask_process.poll() is not None:
                print("Flask stopped, restarting...")
                self.flask_process = self.start_flask()
                if self.icon:
                    self.icon.notify("Flask server restarted", "Notter")
            time.sleep(10)
    
    def run(self):
        """Run the system tray application."""
        print("Starting Notter...")
        
        self.running = True
        
        # Start services
        self.ollama_process = self.start_ollama()
        self.flask_process = self.start_flask()
        
        if not self.flask_process:
            print("Failed to start Flask server")
            return
        
        # Start monitoring thread
        monitor_thread = threading.Thread(target=self.monitor_processes, daemon=True)
        monitor_thread.start()
        
        # Create system tray icon
        icon_image = self.create_icon_image()
        
        menu = pystray.Menu(
            item('Open Notter', self.open_browser, default=True),
            item('Show Logs', self.show_logs),
            item('Restart Services', self.restart_services),
            pystray.Menu.SEPARATOR,
            item('Quit', self.quit_app)
        )
        
        self.icon = pystray.Icon(
            "Notter",
            icon_image,
            "Notter - Audio Transcription Manager\nClick to open",
            menu
        )
        
        # Open browser on startup
        time.sleep(1)
        webbrowser.open("http://localhost:6000")
        
        # Show notification
        self.icon.notify("Notter is running!\nClick icon to open web interface", "Notter Started")
        
        # Run the icon (this blocks)
        self.icon.run()

def main():
    """Main entry point."""
    app = NotterTray()
    try:
        app.run()
    except KeyboardInterrupt:
        print("\nShutting down...")
    except Exception as e:
        print(f"Error: {e}")
        input("Press Enter to exit...")

if __name__ == "__main__":
    main()
