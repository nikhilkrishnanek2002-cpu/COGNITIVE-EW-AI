#!/usr/bin/env python3
import os
import sys
import subprocess
import time
import webbrowser
from pathlib import Path

def main():
    # Get the project root directory
    project_root = Path(__file__).parent.absolute()
    
    # Target directory and script
    simulator_dir = project_root / "radar_simulator"
    server_script = "dashboard_server.py"
    
    # Check if script exists
    target_path = simulator_dir / server_script
    if not target_path.exists():
        print(f"Error: Could not find {server_script} in {simulator_dir}")
        sys.exit(1)
        
    print(f"🚀 Starting Tactical EW Dashboard...")
    print(f"📂 Working Directory: {simulator_dir}")
    
    try:
        # Open browser after a short delay
        def open_browser():
            time.sleep(2)
            print("🌐 Opening dashboard in browser...")
            webbrowser.open("http://localhost:5000")
            
        import threading
        threading.Thread(target=open_browser, daemon=True).start()
        
        # Run the server
        # We run it as a subprocess to ensure environment variables and working directory are handled cleanly
        subprocess.run([sys.executable, server_script], cwd=simulator_dir, check=True)
        
    except KeyboardInterrupt:
        print("\n🛑 Stopping server...")
    except Exception as e:
        print(f"\n❌ Error: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
