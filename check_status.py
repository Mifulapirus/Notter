"""
Notter Status Checker - Check if services are running
"""

import subprocess
import requests

def check_process(process_name):
    """Check if a process is running."""
    try:
        output = subprocess.check_output(['tasklist'], shell=True).decode()
        return process_name.lower() in output.lower()
    except:
        return False

def check_flask():
    """Check if Flask is responding."""
    try:
        response = requests.get('http://localhost:5010', timeout=2)
        return response.status_code == 200
    except:
        return False

def check_ollama():
    """Check if Ollama API is responding."""
    try:
        response = requests.get('http://localhost:11434/api/tags', timeout=2)
        return response.status_code == 200
    except:
        return False

def main():
    print("\n" + "="*60)
    print("  🎙️  Notter - Status Check")
    print("="*60 + "\n")
    
    # Check processes
    flask_proc = check_process("python")
    ollama_proc = check_process("ollama")
    
    # Check services
    flask_web = check_flask()
    ollama_api = check_ollama()
    
    # Flask status
    if flask_web:
        print("✅ Flask Web Server:  Running (http://localhost:6000)")
    elif flask_proc:
        print("⚠️  Flask Process:     Running (but web not responding)")
    else:
        print("❌ Flask:              Not running")
    
    print()
    
    # Ollama status
    if ollama_api:
        print("✅ Ollama API:         Running (http://localhost:11434)")
    elif ollama_proc:
        print("⚠️  Ollama Process:    Running (but API not responding)")
    else:
        print("❌ Ollama:             Not running")
    
    print()
    print("="*60)
    
    # Overall status
    if flask_web and ollama_api:
        print("✅ Status: All systems operational")
    elif flask_web:
        print("⚠️  Status: Flask running, Ollama needs attention")
    elif ollama_api:
        print("⚠️  Status: Ollama running, Flask needs attention")
    else:
        print("❌ Status: Services not running")
    
    print("="*60)
    
    if not flask_web:
        print("\n💡 To start Flask: python app.py")
    if not ollama_api:
        print("💡 To start Ollama: ollama serve")
    
    print()

if __name__ == "__main__":
    main()
    input("Press Enter to close...")
