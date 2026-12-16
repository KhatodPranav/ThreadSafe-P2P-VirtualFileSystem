"""
ThreadSafe P2P-VFS Complete System Launcher
Launches:
 1. TCP Socket Server on 127.0.0.1:5000
 2. Web API Node 1 on http://127.0.0.1:8000 (Admin & Primary Node)
 3. Web API Node 2 on http://127.0.0.1:8001 (Secondary Editor Node)
"""

import sys
import time
import subprocess

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

def main():
    print("=" * 65)
    print("      THREADSAFE P2P-VFS: ALL SERVERS LAUNCHER")
    print("=" * 65)
    print("  [1] TCP Socket Server  : 127.0.0.1:5000")
    print("  [2] Web Node 1 (Admin) : http://127.0.0.1:8000")
    print("  [3] Web Node 2 (Editor): http://127.0.0.1:8001")
    print("=" * 65)
    print("Starting all servers...")

    p_tcp = subprocess.Popen([sys.executable, "-m", "server.server"])
    p_web1 = subprocess.Popen([sys.executable, "-m", "api.api", "8000"])
    p_web2 = subprocess.Popen([sys.executable, "-m", "api.api", "8001"])

    print("All 3 servers are running.")
    print("Press Ctrl+C to stop all servers.")
    print("=" * 65)

    try:
        while True:
            time.sleep(1)
            if p_tcp.poll() is not None:
                print("TCP Socket server stopped.")
                break
            if p_web1.poll() is not None:
                print("Web Node 1 stopped.")
                break
            if p_web2.poll() is not None:
                print("Web Node 2 stopped.")
                break
    except KeyboardInterrupt:
        print("\nStopping all servers...")
        for p in [p_tcp, p_web1, p_web2]:
            try:
                p.terminate()
                p.wait()
            except Exception:
                pass
        print("All servers stopped successfully.")

if __name__ == "__main__":
    main()
