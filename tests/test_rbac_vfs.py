#python -m tests.test_rbac_vfs
from filesystem.vfs import VirtualFileSystem


def print_result(operation, success, message):
    if success:
        print(f"✅ {operation}: {message}")
    else:
        print(f"❌ {operation}: {message}")


def main():

    vfs = VirtualFileSystem()

    print("=" * 50)
    print("       RBAC + VFS INTEGRATION TEST")
    print("=" * 50)

    # ==========================================
    # ADMIN
    # ==========================================

    print("\n========== ADMIN ==========")

    success, message = vfs.create_file(
        "ADMIN",
        "/documents/admin_test.txt",
        "Created by ADMIN"
    )

    print_result("CREATE", success, message)

    success, content = vfs.read_file(
        "ADMIN",
        "/documents/admin_test.txt"
    )

    print_result("READ", success, content)

    success, message = vfs.write_file(
        "ADMIN",
        "/documents/admin_test.txt",
        "Modified by ADMIN"
    )

    print_result("WRITE", success, message)

    success, message = vfs.delete_file(
        "ADMIN",
        "/documents/admin_test.txt"
    )

    print_result("DELETE", success, message)

    # ==========================================
    # EDITOR
    # ==========================================

    print("\n========== EDITOR ==========")

    success, message = vfs.create_file(
        "EDITOR",
        "/documents/editor_test.txt",
        "Created by EDITOR"
    )

    print_result("CREATE", success, message)

    success, content = vfs.read_file(
        "EDITOR",
        "/documents/editor_test.txt"
    )

    print_result("READ", success, content)

    success, message = vfs.write_file(
        "EDITOR",
        "/documents/editor_test.txt",
        "Modified by EDITOR"
    )

    print_result("WRITE", success, message)

    success, message = vfs.delete_file(
        "EDITOR",
        "/documents/editor_test.txt"
    )

    print_result("DELETE", success, message)

    # ==========================================
    # VIEWER
    # ==========================================

    print("\n========== VIEWER ==========")

    success, message = vfs.create_file(
        "VIEWER",
        "/documents/viewer_test.txt",
        "Created by VIEWER"
    )

    print_result("CREATE", success, message)

    success, content = vfs.read_file(
        "VIEWER",
        "/documents/editor_test.txt"
    )

    print_result("READ", success, content)

    success, message = vfs.write_file(
        "VIEWER",
        "/documents/editor_test.txt",
        "Modified by VIEWER"
    )

    print_result("WRITE", success, message)

    success, message = vfs.delete_file(
        "VIEWER",
        "/documents/editor_test.txt"
    )

    print_result("DELETE", success, message)


if __name__ == "__main__":
    main()