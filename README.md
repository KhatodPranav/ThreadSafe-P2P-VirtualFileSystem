# Thread-Safe P2P Virtual File System with RBAC

A concurrent virtual file system implemented in Python featuring Role-Based Access Control (RBAC), thread-safe VFS locking, cross-node SQLite WAL file-level mutual exclusion, Coffman circular-wait deadlock prevention, PBKDF2-HMAC-SHA256 authentication, audit logging, a multi-threaded TCP server & CLI client, and a multi-node Flask REST API with a live web dashboard.

---

## Table of Contents

1. [Features](#1-features)
2. [System Architecture](#2-system-architecture)
3. [Project Structure](#3-project-structure)
4. [Quick Start](#4-quick-start)
5. [Demo Credentials & RBAC Matrix](#5-demo-credentials--rbac-matrix)
6. [Multi-Node Live Concurrency Demo](#6-multi-node-live-concurrency-demo)
7. [Flask REST API Endpoints](#7-flask-rest-api-endpoints)
8. [TCP Client-Server Protocol](#8-tcp-client-server-protocol)
9. [Concurrency, Security & Audit Logging](#9-concurrency-security--audit-logging)
10. [Testing & CLI Demonstrator](#10-testing--cli-demonstrator)
11. [Tech Stack](#11-tech-stack)

---

## 1. Features

- **User Authentication:** PBKDF2-HMAC-SHA256 password hashing (100,000 iterations) with per-user 16-byte random salts stored in SQLite.
- **Role-Based Access Control (RBAC):** Enforces `ADMIN`, `EDITOR`, and `VIEWER` permissions on both TCP and HTTP APIs.
- **Thread-Safe Virtual File System:** Protects shared storage operations with `threading.Lock()` and a 5-second `LOCK_TIMEOUT` to prevent indefinite blocking.
- **Cross-Node File-Level Mutual Exclusion:** SQLite WAL-mode `file_locks` table coordinates exclusive editing locks across multiple Flask server nodes (`8000` and `8001`), with admin force-unlock preemption.
- **Deadlock Prevention:** Demonstrates and resolves Coffman circular-wait deadlocks using bounded lock timeouts.
- **Path Traversal Protection:** Resolves requested virtual paths against `storage/files/` and rejects directory escape attempts (e.g. `/../../outside.txt`).
- **Dual Audit Trail:** Records system events to `logs/vfs.log` and persists structured audit and deadlock records in SQLite (`audit_logs` and `deadlock_events` tables).
- **Web Dashboard & Control Center:** Built-in HTML/CSS/JS frontend served directly by Flask with file explorer, activity log, security overview, and an admin-only **Live Locks & Deadlock** monitor (2s polling + one-click collision and deadlock simulations).
- **Multi-Threaded TCP Server:** Accepts concurrent socket clients on `127.0.0.1:5000`, spawning a dedicated thread per connection.

---

## 2. System Architecture

```text
                       ┌──────────────────────────────────┐
                       │     Web Browser (HTML/CSS/JS)    │
                       │  Tab-isolated via X-VFS-User     │
                       └───────────┬────────────┬─────────┘
                                   │ HTTP       │ HTTP
                                   ▼            ▼
                       ┌────────────────┐  ┌────────────────┐
                       │ Flask Web Node │  │ Flask Web Node │
                       │  Port 8000     │  │  Port 8001     │
                       └───────┬────────┘  └───────┬────────┘
                               └─────────┬─────────┘
                                         ▼
 ┌──────────────────────┐      ┌───────────────────┐
 │  TCP Clients (CLI)   │      │ Auth + RBAC Layer │
 └──────────┬───────────┘      └─────────┬─────────┘
            │ TCP (Port 5000)            │
            ▼                            ▼
 ┌──────────────────────┐      ┌───────────────────┐
 │ Multi-Threaded       ├─────►│ Thread-Safe VFS   │
 │ TCP Server           │      │ Lock + 5s Timeout │
 └──────────────────────┘      └─────────┬─────────┘
                                         │
                 ┌───────────────────────┴───────────────────────┐
                 ▼                                               ▼
   ┌───────────────────────────┐                   ┌───────────────────────────┐
   │  SQLite (WAL Mode)        │                   │  Local Storage            │
   │  users, file_locks,       │                   │  storage/files/           │
   │  audit_logs, deadlocks    │                   │  & logs/vfs.log           │
   └───────────────────────────┘                   └───────────────────────────┘
```

> **Note:** This project uses a centralized TCP server and shared SQLite WAL lock coordinator rather than decentralized peer discovery.

---

## 3. Project Structure

```text
ThreadSafe-P2P-VFS/
│
├── api/
│   ├── __init__.py
│   └── api.py                     # Flask REST API + static frontend server (ports 8000 / 8001)
│
├── auth/
│   ├── __init__.py
│   ├── auth.py                    # PBKDF2-HMAC-SHA256 authentication
│   └── rbac.py                    # Role permissions (ADMIN, EDITOR, VIEWER)
│
├── client/
│   ├── __init__.py
│   └── client.py                  # Interactive TCP CLI client
│
├── database/
│   ├── __init__.py
│   ├── database.py                # SQLite WAL DB init, users, file_locks, audit_logs, deadlock_events
│   └── migrate_passwords.py       # Utility to upgrade legacy password hashes
│
├── filesystem/
│   ├── __init__.py
│   └── vfs.py                     # VirtualFileSystem (CREATE, READ, WRITE, DELETE, LIST + path security)
│
├── frontend/
│   ├── index.html                 # Web dashboard & Live Locks / Deadlock UI
│   ├── style.css                  # Dashboard styling
│   └── script.js                  # Frontend logic & API client
│
├── logs/
│   └── .gitkeep                   # Runtime logs written to logs/vfs.log (gitignored)
│
├── server/
│   ├── __init__.py
│   └── server.py                  # Multi-threaded TCP socket server (127.0.0.1:5000)
│
├── storage/
│   └── files/
│       └── documents/             # Sample virtual files (annual_budget.txt, concurrent_demo.txt,
│                                  # resource_alpha.txt, resource_beta.txt)
├── tests/
│   ├── __init__.py
│   ├── test_auth_vfs.py
│   ├── test_deadlock.py
│   ├── test_full_system.py
│   ├── test_logger.py
│   ├── test_multi_client.py
│   ├── test_rbac_vfs.py
│   └── test_threads.py
│
├── utils/
│   ├── __init__.py
│   └── logger.py                  # File logger writing to logs/vfs.log
│
├── .gitignore
├── demonstrate_concurrency.py     # CLI concurrency collision & Coffman deadlock demonstrator
├── requirements.txt               # Python dependencies
├── run_all_servers.py             # Launches TCP server (5000) + Web Node 1 (8000) + Web Node 2 (8001)
├── run_multi_server.py            # Launches dual Web API nodes (8000 & 8001)
├── start_servers.bat              # Windows batch launcher for run_all_servers.py
└── README.md
```

---

## 4. Quick Start

### 1. Clone and Install Dependencies

```powershell
git clone https://github.com/<your-username>/ThreadSafe-P2P-VFS.git
cd ThreadSafe-P2P-VFS

python -m venv .venv
.\.venv\Scripts\Activate.ps1    # On Linux/macOS: source .venv/bin/activate

pip install -r requirements.txt
```

### 2. Initialize the Database (Required on First Run)

`database/vfs.db` is generated at runtime and excluded from Git. Initialize it before starting any server:

```bash
python -m database.database
```

This creates `database/vfs.db` (SQLite WAL mode) with the `users`, `file_locks`, `audit_logs`, and `deadlock_events` tables and seeds the four demo accounts.

### 3. Run the Project

**Option A — Launch All Servers (Recommended):**
Starts the TCP server (`127.0.0.1:5000`) plus Web Node 1 (`http://127.0.0.1:8000`) and Web Node 2 (`http://127.0.0.1:8001`):

```bash
python run_all_servers.py
```

*(On Windows, you can also double-click `start_servers.bat`.)*

**Option B — Launch Dual Web Nodes Only:**

```bash
python run_multi_server.py
```

**Option C — Run Components Individually:**

```bash
# Flask API + Web Dashboard (serves frontend/index.html at http://127.0.0.1:8000)
python -m api.api
# Optional second node on port 8001:
python -m api.api 8001

# TCP Socket Server (127.0.0.1:5000)
python -m server.server

# Interactive TCP CLI Client (in a separate terminal while server.server is running)
python -m client.client
```

Open **http://127.0.0.1:8000** (or **http://127.0.0.1:8001**) in your browser to access the web dashboard.

---

## 5. Demo Credentials & RBAC Matrix

| Username | Password | Role | READ | WRITE | CREATE | DELETE |
|---|---|---|---|---|---|---|
| `admin` | `admin123` | `ADMIN` | ✓ | ✓ | ✓ | ✓ |
| `tanishq` | `tanishq123` | `EDITOR` | ✓ | ✓ | ✓ | ✗ |
| `pranav` | `pranav123` | `EDITOR` | ✓ | ✓ | ✓ | ✗ |
| `vaishnavi` | `vaishnavi123` | `VIEWER` | ✓ | ✗ | ✗ | ✗ |

---

## 6. Multi-Node Live Concurrency Demo

With `run_all_servers.py` or `run_multi_server.py` running, you can demonstrate mutual exclusion across two servers in one browser (`frontend/script.js` isolates tabs using `sessionStorage` and the `X-VFS-User` header):

1. **Tab 1 (`http://127.0.0.1:8000`):** Log in as `admin` / `admin123` and open **Live Locks & Deadlock** in the sidebar.
2. **Tab 2 (`http://127.0.0.1:8000`):** Log in as `pranav` / `pranav123`, open `annual_budget.txt`, and click **Edit** (acquires an exclusive write lock).
3. **Tab 3 (`http://127.0.0.1:8001`):** Log in as `tanishq` / `tanishq123`, open `annual_budget.txt`, and attempt to edit/write — mutual exclusion blocks the conflicting write and logs the collision live on the Admin dashboard.
4. From the Admin **Live Locks & Deadlock** tab, click **Test Write Collision** or **Test Deadlock Prevention** to run animated simulations of write contention and Coffman circular-wait resolution.

---

## 7. Flask REST API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/` | Serves `frontend/index.html` |
| `GET` | `/api/status` | Server status, host, port, and concurrency engine info |
| `POST` | `/api/login` | Authenticate user and initialize session |
| `GET` | `/api/session` | Return current authenticated user and role |
| `POST` | `/api/logout` | Clear session and record logout event |
| `GET` | `/api/files?directory=/documents` | List files in a virtual directory |
| `POST` | `/api/files/read` | Read a file's contents |
| `POST` | `/api/files/create` | Create a new file (`ADMIN` / `EDITOR`) |
| `POST` | `/api/files/write` | Write to a file (enforces exclusive lock ownership and releases lock on save) |
| `DELETE` | `/api/files/delete` | Delete a file (`ADMIN` only; blocked if locked by another user) |
| `GET` | `/api/locks` | List active exclusive file locks |
| `POST` | `/api/locks/acquire` | Acquire an exclusive write lock (`timeout` defaults to `20`s) |
| `POST` | `/api/locks/release` | Release an active file lock held by the user |
| `POST` | `/api/locks/force_unlock` | Admin-only lock preemption |
| `GET` | `/api/admin/audit?limit=60` | Retrieve recent SQLite audit logs |
| `GET` | `/api/admin/deadlocks` | Retrieve recent deadlock resolution events |
| `POST` | `/api/admin/simulate_collision` | Run concurrent write collision simulation (`pranav` vs `tanishq`) |
| `POST` | `/api/admin/simulate_deadlock` | Run Coffman circular-wait deadlock & timeout prevention simulation |

---

## 8. TCP Client-Server Protocol

The TCP server listens on `127.0.0.1:5000` and expects pipe-delimited commands:

- Authenticate: `LOGIN|username|password` (example: `LOGIN|tanishq|tanishq123`)
- List directory: `LIST|/documents`
- Read file: `READ|/documents/annual_budget.txt`
- Create file: `CREATE|/documents/example.txt|Hello World`
- Write file: `WRITE|/documents/example.txt|Updated content`
- Delete file: `DELETE|/documents/example.txt`
- Disconnect: `EXIT`

---

## 9. Concurrency, Security & Audit Logging

- **VFS Mutual Exclusion & Timeout (`filesystem/vfs.py`):** Critical VFS operations acquire a shared `threading.Lock()` with `LOCK_TIMEOUT = 5`. If the lock cannot be acquired in time, the VFS returns `"VFS BUSY: Could not acquire lock."` instead of hanging indefinitely.
- **File-Level Write Locks (`database/database.py`):** `acquire_file_lock` / `release_file_lock` store time-bounded exclusive write locks in SQLite (WAL mode) so concurrent editors across different Flask nodes cannot overwrite each other's changes.
- **Path Traversal Protection:** `_get_physical_path()` strips leading slashes, resolves the physical target path, and verifies `relative_to(storage_root)` so paths like `/../../outside.txt` raise `PermissionError`.
- **Audit Logging:** `utils/logger.py` writes operational and security events to `logs/vfs.log`, while `database/database.py` persists `audit_logs` and `deadlock_events` for the web UI. Passwords are never logged.

---

## 10. Testing & CLI Demonstrator

Initialize the database first (`python -m database.database`), then run the standalone CLI demonstrator or test modules:

| Verification / Test | Command | Notes |
|---|---|---|
| CLI Concurrency & Deadlock Demo | `python demonstrate_concurrency.py` | Runs write collision & circular-wait demos in terminal |
| VFS Path Security & Lock Info | `python -m filesystem.vfs` | Verifies path traversal rejection |
| RBAC + VFS Integration | `python -m tests.test_rbac_vfs` | Tests `ADMIN`, `EDITOR`, `VIEWER` rules (creates `editor_test.txt`) |
| Auth + VFS Interactive Test | `python -m tests.test_auth_vfs` | Prompts for credentials; reads/writes `editor_test.txt` |
| Thread Safety Test | `python -m tests.test_threads` | 5 threads writing concurrently to `/documents/shared.txt` |
| Deadlock Prevention Test | `python -m tests.test_deadlock` | Tests VFS lock timeout and lock-order contention |
| Logger Test | `python -m tests.test_logger` | Writes sample INFO/WARNING/ERROR lines to `logs/vfs.log` |
| Multi-Client TCP Test | `python -m tests.test_multi_client` | Requires `python -m server.server` running on port `5000` |
| Full System Integration | `python -m tests.test_full_system` | End-to-end auth, CRUD, RBAC denial, and path traversal checks |

---

## 11. Tech Stack

- **Language:** Python 3
- **Web Framework:** Flask (`>=3.0.0`), Flask-CORS (`>=5.0.0`)
- **Database:** SQLite 3 (WAL mode)
- **Networking:** Python `socket` (TCP), `threading`
- **Security:** `hashlib.pbkdf2_hmac` (SHA-256 + random salts), RBAC, Flask sessions, path canonicalization
- **Frontend:** Vanilla HTML5, CSS3, JavaScript (Fetch API)
