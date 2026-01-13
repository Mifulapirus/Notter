"""
Notter Log Viewer - Display Flask and system logs in real-time
"""

import os
import sys
import subprocess
import time
from pathlib import Path
from datetime import datetime

def monitor_flask_logs():
    """Monitor Flask application output."""
    print("="*60)
    print("  Notter - Log Viewer")
    print("="*60)
    print(f"Started: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("="*60)
    print()
    
    # Change to script directory
    os.chdir(Path(__file__).parent)
    
    # Set environment
    os.environ['OLLAMA_HOST'] = 'http://localhost:11434'
    
    print("[*] Starting Flask with logging enabled...")
    print()
    
    process = None
    try:
        # Run Flask with output visible
        process = subprocess.Popen(
            [sys.executable, "app.py"],
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            universal_newlines=True,
            bufsize=1
        )
        
        print("[✓] Flask started - showing logs below:")
        print("-"*60)
        
        # Stream output
        if process.stdout:
            for line in process.stdout:
                print(line, end='')
        
        process.wait()
        
    except KeyboardInterrupt:
        print("\n" + "="*60)
        print("Stopped by user")
        if process:
            process.terminate()
            try:
                process.wait(timeout=5)
            except:
                process.kill()
    except Exception as e:
        print(f"\nError: {e}")
        import traceback
        traceback.print_exc()
    finally:
        if process and process.poll() is None:
            process.terminate()
        print("="*60)
        print("Log viewer closed")
        print("="*60)

if __name__ == "__main__":
    try:
        monitor_flask_logs()
    except Exception as e:
        print(f"Failed to start log viewer: {e}")
        import traceback
        traceback.print_exc()
    finally:
        input("\nPress Enter to close...")
