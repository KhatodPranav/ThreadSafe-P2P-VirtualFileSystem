from auth.rbac import check_permission
from threading import Lock
from pathlib import Path

from utils.logger import (
    log_info,
    log_warning,
    log_error
)


class VirtualFileSystem:

    LOCK_TIMEOUT = 5

    def __init__(self):

        self.base_path = (
            Path(__file__).resolve().parent.parent
        )

        self.storage_path = (
            self.base_path / "storage" / "files"
        )

        self.storage_path.mkdir(
            parents=True,
            exist_ok=True
        )

        self.lock = Lock()

    # =============================
    # LOCK MANAGEMENT
    # =============================

    def _acquire_lock(self):

        acquired = self.lock.acquire(
            timeout=self.LOCK_TIMEOUT
        )

        if not acquired:

            log_error(
                "LOCK TIMEOUT | "
                "VFS lock could not be acquired "
                f"within {self.LOCK_TIMEOUT} seconds"
            )

            return False

        return True

    def _release_lock(self):

        self.lock.release()

    # =============================
    # =============================
    # RBAC
    # =============================

    def _authorize(
        self,
        role,
        permission,
        username="unknown",
        path=""
    ):

        if not check_permission(
            role,
            permission
        ):

            log_warning(
                f"ACCESS DENIED | "
                f"Role={role} | "
                f"Permission={permission}"
            )

            try:
                from database.database import record_audit_log
                record_audit_log(
                    username,
                    role,
                    f"{permission}_DENIED",
                    path,
                    "DENIED",
                    f"Role '{role}' does not have '{permission}' permission."
                )
            except Exception:
                pass

            return False, (
                f"ACCESS DENIED: Role '{role}' "
                f"does not have '{permission}' "
                f"permission."
            )

        return True, "Permission granted."

    # =============================
    # PATH SECURITY
    # =============================

    def _get_physical_path(
        self,
        virtual_path
    ):

        virtual_path = (
            virtual_path.lstrip("/")
        )

        physical_path = (
            self.storage_path /
            virtual_path
        ).resolve()

        storage_root = (
            self.storage_path.resolve()
        )

        try:

            physical_path.relative_to(
                storage_root
            )

        except ValueError:

            log_warning(
                f"PATH SECURITY VIOLATION | "
                f"Path={virtual_path}"
            )

            raise PermissionError(
                "ACCESS DENIED: Invalid file path."
            )

        return physical_path

    # =============================
    # CREATE
    # =============================

    def create_file(
        self,
        role,
        virtual_path,
        content="",
        username="unknown"
    ):

        allowed, message = self._authorize(
            role,
            "CREATE",
            username,
            virtual_path
        )

        if not allowed:

            return False, message

        if not self._acquire_lock():

            return False, (
                "VFS BUSY: "
                "Could not acquire lock."
            )

        try:

            try:

                physical_path = (
                    self._get_physical_path(
                        virtual_path
                    )
                )

            except PermissionError as e:

                return False, str(e)

            physical_path.parent.mkdir(
                parents=True,
                exist_ok=True
            )

            if physical_path.exists():

                log_warning(
                    f"CREATE FAILED | "
                    f"Role={role} | "
                    f"Path={virtual_path} | "
                    f"Reason=File already exists"
                )

                return False, (
                    "File already exists."
                )

            physical_path.write_text(
                content
            )

            log_info(
                f"CREATE | "
                f"Role={role} | "
                f"Path={virtual_path}"
            )

            try:
                from database.database import record_audit_log
                record_audit_log(
                    username,
                    role,
                    "CREATE",
                    virtual_path,
                    "SUCCESS",
                    f"File created ({len(content)} bytes)"
                )
            except Exception:
                pass

            return True, (
                "File created successfully."
            )

        finally:

            self._release_lock()

    # =============================
    # READ
    # =============================

    def read_file(
        self,
        role,
        virtual_path,
        username="unknown"
    ):

        allowed, message = self._authorize(
            role,
            "READ",
            username,
            virtual_path
        )

        if not allowed:

            return False, message

        if not self._acquire_lock():

            return False, (
                "VFS BUSY: "
                "Could not acquire lock."
            )

        try:

            try:

                physical_path = (
                    self._get_physical_path(
                        virtual_path
                    )
                )

            except PermissionError as e:

                return False, str(e)

            if not physical_path.exists():

                log_warning(
                    f"READ FAILED | "
                    f"Role={role} | "
                    f"Path={virtual_path} | "
                    f"Reason=File does not exist"
                )

                return False, (
                    "File does not exist."
                )

            if not physical_path.is_file():

                return False, (
                    "Path is not a file."
                )

            content = physical_path.read_text()

            log_info(
                f"READ | "
                f"Role={role} | "
                f"Path={virtual_path}"
            )

            try:
                from database.database import record_audit_log
                record_audit_log(
                    username,
                    role,
                    "READ",
                    virtual_path,
                    "SUCCESS",
                    f"Read file ({len(content)} bytes)"
                )
            except Exception:
                pass

            return True, content

        finally:

            self._release_lock()

    # =============================
    # WRITE
    # =============================

    def write_file(
        self,
        role,
        virtual_path,
        content,
        username="unknown"
    ):

        allowed, message = self._authorize(
            role,
            "WRITE",
            username,
            virtual_path
        )

        if not allowed:

            return False, message

        # Check if file has an active lock held by another user
        if username != "unknown":
            try:
                import time
                from database.database import get_connection, record_audit_log
                conn = get_connection()
                cursor = conn.cursor()
                cursor.execute(
                    "SELECT locked_by, expires_at FROM file_locks WHERE file_path = ?",
                    (virtual_path,)
                )
                row = cursor.fetchone()
                conn.close()

                if row:
                    locked_by, expires_at = row
                    if locked_by != username and expires_at > time.time():
                        remaining = max(0, round(expires_at - time.time(), 1))
                        log_warning(
                            f"WRITE BLOCKED | User={username} | Path={virtual_path} | LockedBy={locked_by}"
                        )
                        record_audit_log(
                            username,
                            role,
                            "WRITE_BLOCKED",
                            virtual_path,
                            "CONFLICT",
                            f"File locked by {locked_by} (expires in {remaining}s). Mutual exclusion enforced."
                        )
                        return False, (
                            f"LOCK CONFLICT: File '{virtual_path}' is currently locked by '{locked_by}'. "
                            f"Mutual exclusion active to prevent data race."
                        )
            except Exception:
                pass

        if not self._acquire_lock():

            return False, (
                "VFS BUSY: "
                "Could not acquire lock."
            )

        try:

            try:

                physical_path = (
                    self._get_physical_path(
                        virtual_path
                    )
                )

            except PermissionError as e:

                return False, str(e)

            if not physical_path.exists():

                log_warning(
                    f"WRITE FAILED | "
                    f"Role={role} | "
                    f"Path={virtual_path} | "
                    f"Reason=File does not exist"
                )

                return False, (
                    "File does not exist."
                )

            if not physical_path.is_file():

                return False, (
                    "Path is not a file."
                )

            physical_path.write_text(
                content
            )

            log_info(
                f"WRITE | "
                f"Role={role} | "
                f"Path={virtual_path}"
            )

            try:
                from database.database import record_audit_log
                record_audit_log(
                    username,
                    role,
                    "WRITE",
                    virtual_path,
                    "SUCCESS",
                    f"File updated ({len(content)} bytes)"
                )
            except Exception:
                pass

            return True, (
                "File written successfully."
            )

        finally:

            self._release_lock()

    # =============================
    # DELETE
    # =============================

    def delete_file(
        self,
        role,
        virtual_path,
        username="unknown"
    ):

        allowed, message = self._authorize(
            role,
            "DELETE",
            username,
            virtual_path
        )

        if not allowed:

            return False, message

        # Check if file has an active lock held by another user
        if username != "unknown":
            try:
                import time
                from database.database import get_connection, record_audit_log
                conn = get_connection()
                cursor = conn.cursor()
                cursor.execute(
                    "SELECT locked_by, expires_at FROM file_locks WHERE file_path = ?",
                    (virtual_path,)
                )
                row = cursor.fetchone()
                conn.close()

                if row:
                    locked_by, expires_at = row
                    if locked_by != username and expires_at > time.time():
                        return False, (
                            f"DELETE CONFLICT: File '{virtual_path}' is currently locked by '{locked_by}'."
                        )
            except Exception:
                pass

        if not self._acquire_lock():

            return False, (
                "VFS BUSY: "
                "Could not acquire lock."
            )

        try:

            try:

                physical_path = (
                    self._get_physical_path(
                        virtual_path
                    )
                )

            except PermissionError as e:

                return False, str(e)

            if not physical_path.exists():

                log_warning(
                    f"DELETE FAILED | "
                    f"Role={role} | "
                    f"Path={virtual_path} | "
                    f"Reason=File does not exist"
                )

                return False, (
                    "File does not exist."
                )

            if not physical_path.is_file():

                return False, (
                    "Path is not a file."
                )

            physical_path.unlink()

            log_info(
                f"DELETE | "
                f"Role={role} | "
                f"Path={virtual_path}"
            )

            try:
                from database.database import record_audit_log, release_file_lock
                release_file_lock(virtual_path)
                record_audit_log(
                    username,
                    role,
                    "DELETE",
                    virtual_path,
                    "SUCCESS",
                    "File deleted"
                )
            except Exception:
                pass

            return True, (
                "File deleted successfully."
            )

        finally:

            self._release_lock()

    # =============================
    # LIST
    # =============================

    def list_files(
        self,
        role,
        virtual_directory="/",
        username="unknown"
    ):

        allowed, message = self._authorize(
            role,
            "READ",
            username=username,
            path=virtual_directory
        )

        if not allowed:

            return False, message

        if not self._acquire_lock():

            return False, (
                "VFS BUSY: "
                "Could not acquire lock."
            )

        try:

            try:

                directory_path = (
                    self._get_physical_path(
                        virtual_directory
                    )
                )

            except PermissionError as e:

                return False, str(e)

            if not directory_path.exists():

                return False, (
                    "Directory does not exist."
                )

            if not directory_path.is_dir():

                return False, (
                    "Path is not a directory."
                )

            items = []

            for item in directory_path.iterdir():

                items.append(
                    item.name
                )

            log_info(
                f"LIST | "
                f"Role={role} | "
                f"Path={virtual_directory}"
            )

            return True, items

        finally:

            self._release_lock()


# =============================
# DIRECT TEST
# =============================

if __name__ == "__main__":

    vfs = VirtualFileSystem()

    print(
        "=== PATH SECURITY TEST ==="
    )

    success, message = vfs.read_file(
        "ADMIN",
        "/documents/test.txt"
    )

    print(
        "Normal path:",
        message
    )

    success, message = vfs.read_file(
        "ADMIN",
        "/../../outside.txt"
    )

    print(
        "Traversal path:",
        message
    )

    print(
        "\n=== LOCK TEST ==="
    )

    print(
        "Lock timeout:",
        VirtualFileSystem.LOCK_TIMEOUT,
        "seconds"
    )

    print(
        "Deadlock prevention: ENABLED"
    )