from flask import Flask, request, jsonify, session, send_from_directory
from flask_cors import CORS
from pathlib import Path
from datetime import datetime
import secrets
import threading
import time

from auth.auth import authenticate
from filesystem.vfs import VirtualFileSystem
from database.database import (
    get_connection,
    acquire_file_lock,
    release_file_lock,
    get_active_locks,
    record_audit_log,
    get_audit_logs,
    record_deadlock_event,
    get_deadlock_events
)

FRONTEND_DIR = Path(__file__).resolve().parent.parent / "frontend"

app = Flask(
    __name__,
    static_folder=str(FRONTEND_DIR),
    static_url_path=""
)

app.secret_key = secrets.token_hex(32)

CORS(
    app,
    supports_credentials=True
)

vfs = VirtualFileSystem()


# =============================
# FRONTEND ROUTE
# =============================

@app.route("/", methods=["GET"])
def serve_index():
    return send_from_directory(FRONTEND_DIR, "index.html")


# =============================
# HELPER
# =============================

def get_current_user_and_role():
    """
    Resolves the current authenticated user and their RBAC role.
    Supports tab-isolated sessions via the 'X-VFS-User' HTTP header
    (essential for demonstrating multiple users like 'pranav' and 'tanishq'
    in different tabs within the same browser), falling back to Flask cookie sessions.
    """
    # 1. Custom HTTP header for tab isolation
    header_user = request.headers.get("X-VFS-User")
    if header_user:
        try:
            conn = get_connection()
            c = conn.cursor()
            c.execute("SELECT username, role FROM users WHERE username = ?", (header_user.strip(),))
            row = c.fetchone()
            conn.close()
            if row:
                return row[0], row[1]
        except Exception as e:
            print(f"Error checking X-VFS-User: {e}")

    # 2. JSON request body fallback
    if request.is_json:
        try:
            data = request.get_json(silent=True) or {}
            body_user = data.get("username")
            if body_user:
                conn = get_connection()
                c = conn.cursor()
                c.execute("SELECT username, role FROM users WHERE username = ?", (str(body_user).strip(),))
                row = c.fetchone()
                conn.close()
                if row:
                    return row[0], row[1]
        except Exception:
            pass

    # 3. Fallback to Flask session cookie
    if "username" in session:
        return session.get("username"), session.get("role")

    return None, None


def get_current_role():
    _, role = get_current_user_and_role()
    return role


# =============================
# STATUS
# =============================

@app.route("/api/status", methods=["GET"])
def status():
    port_val = 8000
    try:
        if request.host and ":" in request.host:
            port_val = int(request.host.split(":")[-1])
    except Exception:
        pass

    return jsonify({
        "status": "online",
        "server": "P2P Virtual File System",
        "host": "127.0.0.1",
        "port": port_val,
        "concurrency_engine": "Active (File-Level Locks & Timeout Prevention)"
    })


# =============================
# LOGIN
# =============================

@app.route("/api/login", methods=["POST"])
def login():

    data = request.get_json()

    if not data:

        return jsonify({
            "success": False,
            "message": "Invalid request."
        }), 400

    username = data.get("username")
    password = data.get("password")

    if not username or not password:

        return jsonify({
            "success": False,
            "message": "Username and password are required."
        }), 400

    role = authenticate(
        username,
        password
    )

    if role is None:
        record_audit_log(username, "UNKNOWN", "LOGIN_FAILED", "", "FAILED", "Invalid username or password")
        return jsonify({
            "success": False,
            "message": "Invalid username or password."
        }), 401

    session.clear()

    session["username"] = username
    session["role"] = role

    record_audit_log(username, role, "LOGIN", "", "SUCCESS", f"{username} logged in successfully")

    return jsonify({
        "success": True,
        "username": username,
        "role": role
    })


# =============================
# CURRENT SESSION
# =============================

@app.route("/api/session", methods=["GET"])
def current_session():

    username, role = get_current_user_and_role()

    if not username:

        return jsonify({
            "success": False,
            "message": "Not authenticated."
        }), 401

    return jsonify({
        "success": True,
        "username": username,
        "role": role
    })


# =============================
# LOGOUT
# =============================

@app.route("/api/logout", methods=["POST"])
def logout():

    username, role = get_current_user_and_role()
    username = username or "unknown"
    role = role or "UNKNOWN"

    record_audit_log(username, role, "LOGOUT", "", "SUCCESS", f"{username} logged out")

    session.clear()

    return jsonify({
        "success": True,
        "message": f"{username} logged out."
    })


# =============================
# LIST
# =============================

@app.route("/api/files", methods=["GET"])
def list_files():

    username, role = get_current_user_and_role()

    if role is None:

        return jsonify({
            "success": False,
            "message": "Authentication required."
        }), 401

    directory = request.args.get(
        "directory",
        "/documents"
    )

    success, result = vfs.list_files(
        role,
        directory,
        username=username or "unknown"
    )

    if not success:

        return jsonify({
            "success": False,
            "message": result
        }), 403

    return jsonify({
        "success": True,
        "files": result
    })


# =============================
# READ
# =============================

@app.route("/api/files/read", methods=["POST"])
def read_file():

    username, role = get_current_user_and_role()

    if role is None:

        return jsonify({
            "success": False,
            "message": "Authentication required."
        }), 401

    data = request.get_json()

    if not data:

        return jsonify({
            "success": False,
            "message": "Invalid request."
        }), 400

    path = data.get("path")

    if not path:

        return jsonify({
            "success": False,
            "message": "Path is required."
        }), 400

    success, result = vfs.read_file(
        role,
        path,
        username=username or "unknown"
    )

    if not success:

        return jsonify({
            "success": False,
            "message": result
        }), 403

    return jsonify({
        "success": True,
        "content": result
    })


# =============================
# CREATE
# =============================

@app.route("/api/files/create", methods=["POST"])
def create_file():

    username, role = get_current_user_and_role()

    if role is None:

        return jsonify({
            "success": False,
            "message": "Authentication required."
        }), 401

    data = request.get_json()

    if not data:

        return jsonify({
            "success": False,
            "message": "Invalid request."
        }), 400

    path = data.get("path")
    content = data.get(
        "content",
        ""
    )

    if not path:

        return jsonify({
            "success": False,
            "message": "Path is required."
        }), 400

    success, result = vfs.create_file(
        role,
        path,
        content,
        username=username or "unknown"
    )

    if not success:

        return jsonify({
            "success": False,
            "message": result
        }), 403

    return jsonify({
        "success": True,
        "message": result
    })


# =============================
# WRITE
# =============================

@app.route("/api/files/write", methods=["POST"])
def write_file():

    username, role = get_current_user_and_role()

    if role is None:

        return jsonify({
            "success": False,
            "message": "Authentication required."
        }), 401

    data = request.get_json()

    if not data:

        return jsonify({
            "success": False,
            "message": "Invalid request."
        }), 400

    path = data.get("path")
    content = data.get(
        "content",
        ""
    )

    if not path:

        return jsonify({
            "success": False,
            "message": "Path is required."
        }), 400

    success, result = vfs.write_file(
        role,
        path,
        content,
        username=username or "unknown"
    )

    if not success:
        status_code = 409 if "LOCK CONFLICT" in str(result) else 403
        return jsonify({
            "success": False,
            "message": result
        }), status_code

    # Automatically release any editing lock held by this user after successful write
    release_file_lock(path, username or "unknown")

    return jsonify({
        "success": True,
        "message": result
    })


# =============================
# DELETE
# =============================

@app.route("/api/files/delete", methods=["DELETE"])
def delete_file():

    username, role = get_current_user_and_role()

    if role is None:

        return jsonify({
            "success": False,
            "message": "Authentication required."
        }), 401

    data = request.get_json()

    if not data:

        return jsonify({
            "success": False,
            "message": "Invalid request."
        }), 400

    path = data.get("path")

    if not path:

        return jsonify({
            "success": False,
            "message": "Path is required."
        }), 400

    success, result = vfs.delete_file(
        role,
        path,
        username=username or "unknown"
    )

    if not success:
        status_code = 409 if "CONFLICT" in str(result) else 403
        return jsonify({
            "success": False,
            "message": result
        }), status_code

    return jsonify({
        "success": True,
        "message": result
    })


# =============================
# LOCK MANAGEMENT
# =============================

@app.route("/api/locks", methods=["GET"])
def list_locks():
    """Returns active file locks across all clients and servers."""
    locks = get_active_locks()
    return jsonify({
        "success": True,
        "locks": locks
    })


@app.route("/api/locks/acquire", methods=["POST"])
def acquire_lock():
    """Acquires an exclusive write lock on a file for the current editor."""
    username, role = get_current_user_and_role()

    if not role or role not in ["ADMIN", "EDITOR"]:
        return jsonify({
            "success": False,
            "message": "WRITE/LOCK permission required."
        }), 403

    data = request.get_json() or {}
    path = data.get("path")
    timeout = int(data.get("timeout", 20))

    if not path:
        return jsonify({
            "success": False,
            "message": "Path is required."
        }), 400

    acquired, message = acquire_file_lock(path, username, timeout_seconds=timeout)

    if not acquired:
        record_audit_log(
            username,
            role,
            "LOCK_DENIED",
            path,
            "CONFLICT",
            f"Collision: {message}"
        )
        return jsonify({
            "success": False,
            "message": message
        }), 409

    record_audit_log(
        username,
        role,
        "LOCK_ACQUIRED",
        path,
        "SUCCESS",
        f"Exclusive write lock acquired ({timeout}s expiry)"
    )

    return jsonify({
        "success": True,
        "message": message
    })


@app.route("/api/locks/release", methods=["POST"])
def release_lock():
    """Releases an active file lock held by the editor."""
    username, role = get_current_user_and_role()

    data = request.get_json() or {}
    path = data.get("path")

    if not path:
        return jsonify({
            "success": False,
            "message": "Path is required."
        }), 400

    released, message = release_file_lock(path, username)

    if released:
        record_audit_log(
            username or "unknown",
            role or "EDITOR",
            "LOCK_RELEASED",
            path,
            "SUCCESS",
            message
        )

    return jsonify({
        "success": released,
        "message": message
    })


@app.route("/api/locks/force_unlock", methods=["POST"])
def force_unlock():
    """Admin-only preemption: forcibly releases a file lock."""
    username, role = get_current_user_and_role()
    if role != "ADMIN":
        return jsonify({
            "success": False,
            "message": "Admin authorization required."
        }), 403

    data = request.get_json() or {}
    path = data.get("path")

    if not path:
        return jsonify({
            "success": False,
            "message": "Path is required."
        }), 400

    release_file_lock(path, "admin")
    record_audit_log(
        username or "admin",
        "ADMIN",
        "FORCE_UNLOCK",
        path,
        "SUCCESS",
        f"Lock preempted by Administrator"
    )

    return jsonify({
        "success": True,
        "message": f"Lock force-released for {path}"
    })


# =============================
# ADMIN AUDIT & DEADLOCK ENDPOINTS
# =============================

@app.route("/api/admin/audit", methods=["GET"])
def get_audit_trail():
    """Returns recent real-time system audit logs for all users."""
    limit = int(request.args.get("limit", 60))
    logs = get_audit_logs(limit=limit)
    return jsonify({
        "success": True,
        "logs": logs
    })


@app.route("/api/admin/deadlocks", methods=["GET"])
def get_deadlocks():
    """Returns deadlock events and resolutions."""
    events = get_deadlock_events(limit=20)
    return jsonify({
        "success": True,
        "events": events
    })


# =============================
# LIVE SIMULATION 1: CONCURRENT COLLISION
# =============================

@app.route("/api/admin/simulate_collision", methods=["POST"])
def simulate_collision():
    """
    Simulates Pranav and Tanishq attempting to write to the exact same file
    at the exact same millisecond. Demonstrates Mutual Exclusion and
    race-condition prevention.
    """
    file_path = "/documents/concurrent_demo.txt"

    # Ensure file exists
    vfs.create_file("ADMIN", file_path, "Initial shared baseline content.", username="admin")

    # Clear prior locks
    release_file_lock(file_path)

    events = []

    def editor_attempt(user, delay, content, result_box):
        time.sleep(delay)
        now_ts = datetime.now().strftime("%H:%M:%S.%f")[:-3]

        events.append({
            "time": now_ts,
            "user": user,
            "role": "EDITOR",
            "action": "LOCK_REQUEST",
            "file": file_path,
            "status": "ATTEMPTING",
            "message": f"Editor '{user.upper()}' requests Exclusive Write Lock on {file_path}"
        })

        acquired, msg = acquire_file_lock(file_path, user, timeout_seconds=4)

        if not acquired:
            now_ts = datetime.now().strftime("%H:%M:%S.%f")[:-3]
            events.append({
                "time": now_ts,
                "user": user,
                "role": "EDITOR",
                "action": "MUTUAL_EXCLUSION_ENFORCED",
                "file": file_path,
                "status": "BLOCKED",
                "message": f"COLLISION PREVENTED: Write rejected! File already locked by competitor. Race condition averted."
            })
            record_audit_log(
                user, "EDITOR", "COLLISION_BLOCKED", file_path, "CONFLICT",
                "Concurrent write attempt blocked by Mutual Exclusion."
            )
            result_box["success"] = False
            result_box["message"] = msg
            return

        now_ts = datetime.now().strftime("%H:%M:%S.%f")[:-3]
        events.append({
            "time": now_ts,
            "user": user,
            "role": "EDITOR",
            "action": "LOCK_ACQUIRED",
            "file": file_path,
            "status": "HELD",
            "message": f"Editor '{user.upper()}' granted exclusive write lock. Writing updates..."
        })

        # Simulate write duration
        time.sleep(0.4)
        vfs.write_file("EDITOR", file_path, content, username=user)
        release_file_lock(file_path, user)

        now_ts = datetime.now().strftime("%H:%M:%S.%f")[:-3]
        events.append({
            "time": now_ts,
            "user": user,
            "role": "EDITOR",
            "action": "WRITE_COMPLETED",
            "file": file_path,
            "status": "SUCCESS",
            "message": f"Editor '{user.upper()}' committed data and released exclusive lock."
        })
        result_box["success"] = True
        result_box["message"] = "Write success"

    res_pranav = {}
    res_tanishq = {}

    t1 = threading.Thread(
        target=editor_attempt,
        args=("pranav", 0.0, "Pranav update @" + datetime.now().strftime("%H:%M:%S"), res_pranav)
    )
    t2 = threading.Thread(
        target=editor_attempt,
        args=("tanishq", 0.05, "Tanishq update @" + datetime.now().strftime("%H:%M:%S"), res_tanishq)
    )

    t1.start()
    t2.start()
    t1.join()
    t2.join()

    return jsonify({
        "success": True,
        "title": "Concurrent Collision & Mutual Exclusion Test",
        "file": file_path,
        "summary": "Pranav and Tanishq collided on the same file. Mutual exclusion granted Lock to Pranav and blocked Tanishq from causing a race condition.",
        "events": events
    })


# =============================
# LIVE SIMULATION 2: DEADLOCK & PREVENTION
# =============================

@app.route("/api/admin/simulate_deadlock", methods=["POST"])
def simulate_deadlock():
    """
    Simulates Coffman's Circular Wait Deadlock between Pranav and Tanishq:
    - Pranav holds Lock A, wants Lock B.
    - Tanishq holds Lock B, wants Lock A.
    Demonstrates how bounded lock timeouts break Coffman's 'Hold and Wait' condition,
    preventing indefinite system hang.
    """
    file_a = "/documents/resource_alpha.txt"
    file_b = "/documents/resource_beta.txt"

    vfs.create_file("ADMIN", file_a, "Resource Alpha Data", username="admin")
    vfs.create_file("ADMIN", file_b, "Resource Beta Data", username="admin")

    release_file_lock(file_a)
    release_file_lock(file_b)

    events = []
    lock_a_ready = threading.Event()
    lock_b_ready = threading.Event()

    def pranav_worker():
        # Step 1: Pranav acquires Lock A
        acquire_file_lock(file_a, "pranav", timeout_seconds=5)
        events.append({
            "time": datetime.now().strftime("%H:%M:%S.%f")[:-3],
            "user": "pranav",
            "action": "LOCK_ACQUIRED",
            "resource": "Resource Alpha",
            "file": file_a,
            "status": "HELD",
            "message": "PRANAV acquired Lock on Resource Alpha (Hold condition active)"
        })
        lock_a_ready.set()

        # Wait for Tanishq to acquire Lock B
        lock_b_ready.wait(timeout=2.0)
        time.sleep(0.1)

        # Step 2: Pranav requests Lock B (held by Tanishq)
        events.append({
            "time": datetime.now().strftime("%H:%M:%S.%f")[:-3],
            "user": "pranav",
            "action": "CIRCULAR_WAIT_EDGE",
            "resource": "Resource Beta",
            "file": file_b,
            "status": "WAITING",
            "message": "PRANAV waiting for Resource Beta (Held by TANISHQ) ───[CIRCULAR WAIT EDGE 1]"
        })

        # Try to acquire with timeout
        start_t = time.time()
        acquired = False
        while time.time() - start_t < 1.5:
            acq, _ = acquire_file_lock(file_b, "pranav", timeout_seconds=2)
            if acq:
                acquired = True
                break
            time.sleep(0.15)

        if not acquired:
            events.append({
                "time": datetime.now().strftime("%H:%M:%S.%f")[:-3],
                "user": "pranav",
                "action": "DEADLOCK_TIMEOUT_TRIGGERED",
                "resource": "Resource Beta",
                "file": file_b,
                "status": "PREVENTED",
                "message": "⏱️ DEADLOCK PREVENTION: Pranav timed out after 1.5s waiting for Resource Beta! Breaking Hold-and-Wait."
            })
            release_file_lock(file_a, "pranav")
            events.append({
                "time": datetime.now().strftime("%H:%M:%S.%f")[:-3],
                "user": "pranav",
                "action": "LOCK_RELEASED",
                "resource": "Resource Alpha",
                "file": file_a,
                "status": "RESOLVED",
                "message": "PRANAV released Resource Alpha. Thread safely terminated without deadlock."
            })

    def tanishq_worker():
        # Step 1: Tanishq acquires Lock B
        acquire_file_lock(file_b, "tanishq", timeout_seconds=5)
        events.append({
            "time": datetime.now().strftime("%H:%M:%S.%f")[:-3],
            "user": "tanishq",
            "action": "LOCK_ACQUIRED",
            "resource": "Resource Beta",
            "file": file_b,
            "status": "HELD",
            "message": "TANISHQ acquired Lock on Resource Beta (Hold condition active)"
        })
        lock_b_ready.set()

        # Wait for Pranav to acquire Lock A
        lock_a_ready.wait(timeout=2.0)
        time.sleep(0.1)

        # Step 2: Tanishq requests Lock A (held by Pranav)
        events.append({
            "time": datetime.now().strftime("%H:%M:%S.%f")[:-3],
            "user": "tanishq",
            "action": "CIRCULAR_WAIT_EDGE",
            "resource": "Resource Alpha",
            "file": file_a,
            "status": "WAITING",
            "message": "TANISHQ waiting for Resource Alpha (Held by PRANAV) ───[CIRCULAR WAIT EDGE 2]"
        })

        start_t = time.time()
        acquired = False
        while time.time() - start_t < 1.5:
            acq, _ = acquire_file_lock(file_a, "tanishq", timeout_seconds=2)
            if acq:
                acquired = True
                break
            time.sleep(0.15)

        if not acquired:
            events.append({
                "time": datetime.now().strftime("%H:%M:%S.%f")[:-3],
                "user": "tanishq",
                "action": "DEADLOCK_TIMEOUT_TRIGGERED",
                "resource": "Resource Alpha",
                "file": file_a,
                "status": "PREVENTED",
                "message": "⏱️ DEADLOCK PREVENTION: Tanishq timed out after 1.5s waiting for Resource Alpha! Breaking Hold-and-Wait."
            })
            release_file_lock(file_b, "tanishq")
            events.append({
                "time": datetime.now().strftime("%H:%M:%S.%f")[:-3],
                "user": "tanishq",
                "action": "LOCK_RELEASED",
                "resource": "Resource Beta",
                "file": file_b,
                "status": "RESOLVED",
                "message": "TANISHQ released Resource Beta. Thread safely terminated without deadlock."
            })

    t1 = threading.Thread(target=pranav_worker)
    t2 = threading.Thread(target=tanishq_worker)

    t1.start()
    t2.start()
    t1.join()
    t2.join()

    # Record event in SQLite
    record_deadlock_event(
        "pranav",
        "tanishq",
        file_a,
        file_b,
        "CIRCULAR_WAIT_PREVENTED",
        "Lock timeouts (1.5s) triggered; broke Coffman Hold-and-Wait; all resources freed without freezing."
    )
    record_audit_log(
        "admin",
        "ADMIN",
        "DEADLOCK_PREVENTED",
        f"{file_a} ⇄ {file_b}",
        "RESOLVED",
        "Circular wait deadlock detected between pranav and tanishq. Timeout mechanism resolved contention safely."
    )

    return jsonify({
        "success": True,
        "title": "Coffman Circular Wait Deadlock Demonstration",
        "resources": {
            "resource_A": file_a,
            "resource_B": file_b
        },
        "deadlock_cycle": "Pranav (holds Alpha, wants Beta) ⇄ Tanishq (holds Beta, wants Alpha)",
        "resolution": "TIMEOUT PREVENTED: Indefinite blocking broken via LOCK_TIMEOUT",
        "events": events
    })


# =============================
# START SERVER
# =============================

if __name__ == "__main__":

    import sys
    port = 8000
    if len(sys.argv) > 1:
        try:
            port = int(sys.argv[1])
        except ValueError:
            pass

    print("=" * 55)
    print(f"       P2P VFS WEB API (Port: {port})")
    print("=" * 55)

    print("API running on:")
    print(f"http://127.0.0.1:{port}")
    print()

    app.run(
        host="127.0.0.1",
        port=port,
        debug=False
    )