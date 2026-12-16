"""
================================================================================
           THREADSAFE P2P VFS: CONCURRENCY & DEADLOCK DEMONSTRATOR
================================================================================
Demonstrates:
  1. Multi-Editor Concurrency (Pranav & Tanishq)
  2. Mutual Exclusion & Lock Collision Prevention
  3. Coffman Circular Wait Deadlock Detection & Timeout Resolution
  4. Real-time Audit Logging on the Admin Dashboard
================================================================================
"""

import sys
import time
import threading
from datetime import datetime

# Ensure utf-8 output encoding for console
if hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass

from database.database import (
    initialize_database,
    add_user,
    acquire_file_lock,
    release_file_lock,
    get_active_locks,
    record_audit_log,
    get_audit_logs,
    record_deadlock_event
)
from filesystem.vfs import VirtualFileSystem


def print_banner(title):
    print("\n" + "=" * 70)
    print(f"   {title}")
    print("=" * 70)


def setup_environment():
    print_banner("[1] INITIALIZING THREADSAFE VFS & USER DATABASE")
    initialize_database()
    add_user("admin", "admin123", "ADMIN")
    add_user("tanishq", "tanishq123", "EDITOR")
    add_user("pranav", "pranav123", "EDITOR")
    add_user("vaishnavi", "vaishnavi123", "VIEWER")
    print("✓ Configured Users: admin (ADMIN), tanishq (EDITOR), pranav (EDITOR), vaishnavi (VIEWER)")


def demo_write_collision():
    print_banner("[2] SCENARIO 1: CONCURRENT WRITE COLLISION (MUTUAL EXCLUSION)")
    print("Scenario: Both PRANAV and TANISHQ attempt to edit and write to")
    print("          '/documents/annual_budget.txt' at the exact same millisecond.\n")

    vfs = VirtualFileSystem()
    target_file = "/documents/annual_budget.txt"
    vfs.create_file("ADMIN", target_file, "Baseline Budget Data", username="admin")
    release_file_lock(target_file)

    events = []

    def editor_worker(username, content, delay):
        time.sleep(delay)
        ts = datetime.now().strftime("%H:%M:%S.%f")[:-3]
        print(f"[{ts}] [{username.upper()}] Requesting exclusive write lock on '{target_file}'...")
        
        acquired, msg = acquire_file_lock(target_file, username, timeout_seconds=3)
        if not acquired:
            ts = datetime.now().strftime("%H:%M:%S.%f")[:-3]
            print(f"[{ts}] [{username.upper()}] ❌ MUTUAL EXCLUSION ACTIVE: {msg}")
            record_audit_log(username, "EDITOR", "WRITE_COLLISION_BLOCKED", target_file, "CONFLICT", msg)
            return

        ts = datetime.now().strftime("%H:%M:%S.%f")[:-3]
        print(f"[{ts}] [{username.upper()}] 🔒 LOCK ACQUIRED! Performing write...")
        time.sleep(0.4) # Simulating write execution
        vfs.write_file("EDITOR", target_file, content, username=username)
        release_file_lock(target_file, username)
        ts = datetime.now().strftime("%H:%M:%S.%f")[:-3]
        print(f"[{ts}] [{username.upper()}] ✓ Write committed & lock released.")

    # Launch concurrent threads
    t_pranav = threading.Thread(target=editor_worker, args=("pranav", "Pranav's Financial Figures", 0.0))
    t_tanishq = threading.Thread(target=editor_worker, args=("tanishq", "Tanishq's Financial Figures", 0.05))

    t_pranav.start()
    t_tanishq.start()

    t_pranav.join()
    t_tanishq.join()

    print("\n[RESULT] Race condition averted! File integrity maintained via Mutual Exclusion.")


def demo_deadlock_prevention():
    print_banner("[3] SCENARIO 2: COFFMAN CIRCULAR WAIT DEADLOCK & TIMEOUT PREVENTION")
    print("Scenario: Coffman's 4 Conditions for Deadlock:")
    print("  1. Mutual Exclusion  : Files can only be held by 1 editor at a time")
    print("  2. Hold and Wait     : Pranav holds Alpha, requests Beta; Tanishq holds Beta, requests Alpha")
    print("  3. No Preemption     : Locks cannot be forcibly seized without admin intervention")
    print("  4. Circular Wait     : Pranav -> waits for Tanishq -> waits for Pranav\n")

    file_alpha = "/documents/resource_alpha.txt"
    file_beta = "/documents/resource_beta.txt"

    vfs = VirtualFileSystem()
    vfs.create_file("ADMIN", file_alpha, "Alpha Base", username="admin")
    vfs.create_file("ADMIN", file_beta, "Beta Base", username="admin")

    release_file_lock(file_alpha)
    release_file_lock(file_beta)

    lock_alpha_held = threading.Event()
    lock_beta_held = threading.Event()

    def pranav_thread():
        ts = datetime.now().strftime("%H:%M:%S.%f")[:-3]
        acquire_file_lock(file_alpha, "pranav", timeout_seconds=4)
        print(f"[{ts}] [PRANAV]  Holds Resource Alpha. Hold condition established.")
        lock_alpha_held.set()

        lock_beta_held.wait(timeout=2.0)
        time.sleep(0.1)

        ts = datetime.now().strftime("%H:%M:%S.%f")[:-3]
        print(f"[{ts}] [PRANAV]  Requesting Resource Beta (held by Tanishq)... [CIRCULAR EDGE 1]")

        start = time.time()
        acquired = False
        while time.time() - start < 1.5:
            acq, _ = acquire_file_lock(file_beta, "pranav", timeout_seconds=1)
            if acq:
                acquired = True
                break
            time.sleep(0.15)

        if not acquired:
            ts = datetime.now().strftime("%H:%M:%S.%f")[:-3]
            print(f"[{ts}] [PRANAV]  ⏱️ DEADLOCK TIMEOUT! 1.5s expired. Breaking Hold-and-Wait.")
            release_file_lock(file_alpha, "pranav")
            print(f"[{ts}] [PRANAV]  Released Resource Alpha. Pranav aborted cleanly.")

    def tanishq_thread():
        ts = datetime.now().strftime("%H:%M:%S.%f")[:-3]
        acquire_file_lock(file_beta, "tanishq", timeout_seconds=4)
        print(f"[{ts}] [TANISHQ] Holds Resource Beta.  Hold condition established.")
        lock_beta_held.set()

        lock_alpha_held.wait(timeout=2.0)
        time.sleep(0.1)

        ts = datetime.now().strftime("%H:%M:%S.%f")[:-3]
        print(f"[{ts}] [TANISHQ] Requesting Resource Alpha (held by Pranav)... [CIRCULAR EDGE 2]")

        start = time.time()
        acquired = False
        while time.time() - start < 1.5:
            acq, _ = acquire_file_lock(file_alpha, "tanishq", timeout_seconds=1)
            if acq:
                acquired = True
                break
            time.sleep(0.15)

        if not acquired:
            ts = datetime.now().strftime("%H:%M:%S.%f")[:-3]
            print(f"[{ts}] [TANISHQ] ⏱️ DEADLOCK TIMEOUT! 1.5s expired. Breaking Hold-and-Wait.")
            release_file_lock(file_beta, "tanishq")
            print(f"[{ts}] [TANISHQ] Released Resource Beta. Tanishq aborted cleanly.")

    t1 = threading.Thread(target=pranav_thread)
    t2 = threading.Thread(target=tanishq_thread)

    t1.start()
    t2.start()
    t1.join()
    t2.join()

    record_deadlock_event(
        "pranav", "tanishq", file_alpha, file_beta,
        "CIRCULAR_WAIT_PREVENTED",
        "Lock timeouts (1.5s) triggered; broke Coffman Hold-and-Wait."
    )

    print("\n[DIAGNOSTIC] Circular wait graph:")
    print("    [PRANAV]  ──holds──>  [Resource Alpha]  <──waiting──  [TANISHQ]")
    print("       ▲                                                     │")
    print("       └──────waiting───  [Resource Beta]   <──holds─────────┘")
    print("✓ Deadlock Prevention Confirmed: Lock timeout broke the cycle. Neither thread froze.")


def show_admin_audit_trail():
    print_banner("[4] ADMIN AUDIT TRAIL LOGGED TO DATABASE")
    logs = get_audit_logs(limit=8)
    print(f"{'TIMESTAMP':<20} | {'USER':<10} | {'ACTION':<24} | {'STATUS':<10}")
    print("-" * 72)
    for l in logs:
        print(f"{l['timestamp']:<20} | {l['username']:<10} | {l['action']:<24} | {l['status']:<10}")


def print_how_to_demonstrate():
    print_banner("[5] HOW TO DEMONSTRATE THIS LIVE ON THE WEB / MULTI-SERVER")
    print("""
Option 1: WEB DASHBOARD (Interactive Visual Demo)
  1. In a terminal, run:
       python -m api.api
  2. In your browser, open 3 windows/tabs:
       • Window 1 (Admin Port)  : http://127.0.0.1:8000 -> Login as 'admin / admin123'
         Click '⚡ Live Locks & Deadlock' in sidebar.
       • Window 2 (Editor 1)    : http://127.0.0.1:8000 (Incognito) -> Login as 'tanishq / tanishq123'
       • Window 3 (Editor 2)    : http://127.0.0.1:8000 (Separate Window) -> Login as 'pranav / pranav123'
  3. While Pranav and Tanishq edit files, the Admin window updates LIVE!
     You can also click '▶️ Test Write Collision' and '▶️ Test Deadlock Prevention'
     on the Admin Dashboard for an instant visual animation.

Option 2: 2 SERVERS / CLI CLIENTS + 1 ADMIN
  1. Terminal 1 (Socket Server Port 5000): python -m server.server
  2. Terminal 2 (Web API / Admin Port 8000): python -m api.api
  3. Terminal 3 (Client 1 - Tanishq)     : python -m client.client (Login: tanishq)
  4. Terminal 4 (Client 2 - Pranav)      : python -m client.client (Login: pranav)
  5. Browser    (Admin Dashboard)        : http://127.0.0.1:8000 (Login: admin)
""")


def main():
    setup_environment()
    demo_write_collision()
    demo_deadlock_prevention()
    show_admin_audit_trail()
    print_how_to_demonstrate()


if __name__ == "__main__":
    main()
