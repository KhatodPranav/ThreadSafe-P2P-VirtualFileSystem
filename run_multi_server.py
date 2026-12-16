"""
Multi-Node Server Launcher for ThreadSafe P2P-VFS.
Spawns two server instances on port 8000 (Node 1) and port 8001 (Node 2)
sharing the same underlying Virtual File System and SQLite concurrency engine.
"""

import sys
import time
import subprocess

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

def main():
    print("=" * 65)
    print("      THREADSAFE P2P VFS: DUAL NODE SERVER LAUNCHER")
    print("=" * 65)
    print("Starting Node 1 on http://127.0.0.1:8000 (Primary Server & Admin Port)...")
    print("Starting Node 2 on http://127.0.0.1:8001 (Secondary Server Node)...")
    print("Shared Database: database/vfs.db (SQLite WAL Mode with Mutual Exclusion)")
    print("-" * 65)
    print("RECOMMENDED DEMO SETUP:")
    print("  * Tab 1: http://127.0.0.1:8000 -> Login as 'admin' (password: admin123)")
    print("           Navigate to 'Live Locks & Deadlock' in sidebar")
    print("  * Tab 2: http://127.0.0.1:8000 -> Login as 'pranav' (password: pranav123)")
    print("           Open 'annual_budget.txt' -> Click 'Edit'")
    print("  * Tab 3: http://127.0.0.1:8001 -> Login as 'tanishq' (password: tanishq123)")
    print("           Open 'annual_budget.txt' -> Click 'Edit' -> Observe MUTUAL EXCLUSION ACTIVE!")
    print("=" * 65)

    p1 = subprocess.Popen([sys.executable, "-m", "api.api", "8000"])
    p2 = subprocess.Popen([sys.executable, "-m", "api.api", "8001"])

    try:
        while True:
            time.sleep(1)
            if p1.poll() is not None:
                print("Node 1 exited.")
                break
            if p2.poll() is not None:
                print("Node 2 exited.")
                break
    except KeyboardInterrupt:
        print("\nStopping both servers...")
        p1.terminate()
        p2.terminate()
        p1.wait()
        p2.wait()
        print("Both nodes stopped.")

if __name__ == "__main__":
    main()
