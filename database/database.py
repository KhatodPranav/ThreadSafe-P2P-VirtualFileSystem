import sqlite3
import hashlib
import os
import time
from datetime import datetime
from pathlib import Path


DB_PATH = Path(__file__).parent / "vfs.db"


def get_connection():
    conn = sqlite3.connect(DB_PATH, timeout=20.0)
    conn.execute("PRAGMA journal_mode=WAL")
    return conn


def hash_password(password, salt=None):

    if salt is None:
        salt = os.urandom(16)

    password_hash = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt,
        100000
    )

    return (
        salt.hex(),
        password_hash.hex()
    )


def verify_password(password, salt_hex, hash_hex):

    salt = bytes.fromhex(salt_hex)

    password_hash = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt,
        100000
    )

    return password_hash.hex() == hash_hex


def initialize_database():

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            role TEXT NOT NULL
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS file_locks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            file_path TEXT UNIQUE NOT NULL,
            locked_by TEXT NOT NULL,
            lock_type TEXT NOT NULL DEFAULT 'EXCLUSIVE_WRITE',
            acquired_at REAL NOT NULL,
            expires_at REAL NOT NULL
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS audit_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp TEXT NOT NULL,
            username TEXT NOT NULL,
            role TEXT NOT NULL,
            action TEXT NOT NULL,
            file_path TEXT,
            status TEXT NOT NULL,
            details TEXT
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS deadlock_events (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp TEXT NOT NULL,
            user1 TEXT NOT NULL,
            user2 TEXT NOT NULL,
            file1 TEXT NOT NULL,
            file2 TEXT NOT NULL,
            status TEXT NOT NULL,
            resolution TEXT NOT NULL
        )
    """)

    conn.commit()
    conn.close()


def add_user(username, password, role):

    conn = get_connection()
    cursor = conn.cursor()

    salt, password_hash = hash_password(password)

    stored_password = (
        salt + ":" + password_hash
    )

    try:

        cursor.execute(
            """
            INSERT INTO users
            (username, password, role)
            VALUES (?, ?, ?)
            """,
            (
                username,
                stored_password,
                role
            )
        )

        conn.commit()

        print(
            f"User '{username}' added successfully."
        )

    except sqlite3.IntegrityError:

        print(
            f"User '{username}' already exists."
        )

    finally:

        conn.close()


# =============================
# AUDIT LOGGING
# =============================

def record_audit_log(username, role, action, file_path="", status="SUCCESS", details=""):
    conn = get_connection()
    cursor = conn.cursor()
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    try:
        cursor.execute("""
            INSERT INTO audit_logs (timestamp, username, role, action, file_path, status, details)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (now_str, username or "system", role or "SYSTEM", action, file_path, status, details))
        conn.commit()
    except Exception as e:
        print(f"Failed to record audit log: {e}")
    finally:
        conn.close()


def get_audit_logs(limit=50):
    conn = get_connection()
    cursor = conn.cursor()
    logs = []

    try:
        cursor.execute("""
            SELECT id, timestamp, username, role, action, file_path, status, details
            FROM audit_logs
            ORDER BY id DESC
            LIMIT ?
        """, (limit,))
        rows = cursor.fetchall()
        for r in rows:
            logs.append({
                "id": r[0],
                "timestamp": r[1],
                "username": r[2],
                "role": r[3],
                "action": r[4],
                "file_path": r[5],
                "status": r[6],
                "details": r[7]
            })
    finally:
        conn.close()

    return logs


# =============================
# FILE LOCK MANAGER
# =============================

def clear_expired_locks():
    now = time.time()
    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("DELETE FROM file_locks WHERE expires_at < ?", (now,))
        conn.commit()
    finally:
        conn.close()


def acquire_file_lock(file_path, username, timeout_seconds=15):
    clear_expired_locks()
    conn = get_connection()
    cursor = conn.cursor()
    now = time.time()
    expires = now + timeout_seconds

    try:
        cursor.execute("SELECT locked_by, expires_at FROM file_locks WHERE file_path = ?", (file_path,))
        row = cursor.fetchone()

        if row:
            locked_by, expires_at = row
            if locked_by == username:
                # Renew lock
                cursor.execute("UPDATE file_locks SET expires_at = ? WHERE file_path = ?", (expires, file_path))
                conn.commit()
                return True, f"Lock renewed by {username}."
            else:
                remaining = max(0, round(expires_at - now, 1))
                return False, f"File '{file_path}' is locked by '{locked_by}' (expires in {remaining}s). Mutual exclusion active."

        # Lock is free, acquire it
        cursor.execute("""
            INSERT INTO file_locks (file_path, locked_by, lock_type, acquired_at, expires_at)
            VALUES (?, ?, 'EXCLUSIVE_WRITE', ?, ?)
        """, (file_path, username, now, expires))
        conn.commit()
        return True, f"Lock acquired on '{file_path}' by '{username}'."

    except Exception as e:
        return False, f"Lock acquisition error: {str(e)}"
    finally:
        conn.close()


def release_file_lock(file_path, username=None):
    clear_expired_locks()
    conn = get_connection()
    cursor = conn.cursor()

    try:
        if username and username != "admin":
            cursor.execute("SELECT locked_by FROM file_locks WHERE file_path = ?", (file_path,))
            row = cursor.fetchone()
            if row and row[0] != username:
                return False, f"Cannot release lock: owned by '{row[0]}', not '{username}'."

        cursor.execute("DELETE FROM file_locks WHERE file_path = ?", (file_path,))
        conn.commit()
        return True, f"Lock released for '{file_path}'."
    except Exception as e:
        return False, f"Lock release error: {str(e)}"
    finally:
        conn.close()


def get_active_locks():
    clear_expired_locks()
    conn = get_connection()
    cursor = conn.cursor()
    now = time.time()
    locks = []

    try:
        cursor.execute("""
            SELECT file_path, locked_by, lock_type, acquired_at, expires_at
            FROM file_locks
            ORDER BY acquired_at ASC
        """)
        rows = cursor.fetchall()
        for r in rows:
            remaining = max(0, round(r[4] - now, 1))
            acquired_str = datetime.fromtimestamp(r[3]).strftime("%H:%M:%S")
            locks.append({
                "file_path": r[0],
                "locked_by": r[1],
                "lock_type": r[2],
                "acquired_at": acquired_str,
                "remaining_seconds": remaining
            })
    finally:
        conn.close()

    return locks


# =============================
# DEADLOCK TRACKING
# =============================

def record_deadlock_event(user1, user2, file1, file2, status, resolution):
    conn = get_connection()
    cursor = conn.cursor()
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    try:
        cursor.execute("""
            INSERT INTO deadlock_events (timestamp, user1, user2, file1, file2, status, resolution)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (now_str, user1, user2, file1, file2, status, resolution))
        conn.commit()
    finally:
        conn.close()


def get_deadlock_events(limit=20):
    conn = get_connection()
    cursor = conn.cursor()
    events = []

    try:
        cursor.execute("""
            SELECT id, timestamp, user1, user2, file1, file2, status, resolution
            FROM deadlock_events
            ORDER BY id DESC
            LIMIT ?
        """, (limit,))
        rows = cursor.fetchall()
        for r in rows:
            events.append({
                "id": r[0],
                "timestamp": r[1],
                "user1": r[2],
                "user2": r[3],
                "file1": r[4],
                "file2": r[5],
                "status": r[6],
                "resolution": r[7]
            })
    finally:
        conn.close()

    return events


if __name__ == "__main__":

    initialize_database()

    add_user(
        "admin",
        "admin123",
        "ADMIN"
    )

    add_user(
        "tanishq",
        "tanishq123",
        "EDITOR"
    )

    add_user(
        "pranav",
        "pranav123",
        "EDITOR"
    )

    add_user(
        "vaishnavi",
        "vaishnavi123",
        "VIEWER"
    )

    print(
        "Database initialized successfully with users: admin, tanishq, pranav, vaishnavi!"
    )