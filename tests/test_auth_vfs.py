from auth.auth import authenticate
from filesystem.vfs import VirtualFileSystem


def main():

    print("=" * 50)
    print("       AUTHENTICATION + VFS TEST")
    print("=" * 50)

    username = input("\nUsername: ")
    password = input("Password: ")

    # Authenticate user
    role = authenticate(username, password)

    if role is None:
        print("\n❌ LOGIN FAILED")
        return

    print("\n✅ LOGIN SUCCESSFUL")
    print(f"Username: {username}")
    print(f"Role: {role}")

    # Create VFS
    vfs = VirtualFileSystem()

    print("\n--- FILESYSTEM ---")

    # Try reading a file
    success, result = vfs.read_file(
        role,
        "/documents/editor_test.txt"
    )

    print("READ:", result)

    # Try writing
    success, result = vfs.write_file(
        role,
        "/documents/editor_test.txt",
        f"Modified by {username}"
    )

    print("WRITE:", result)


if __name__ == "__main__":
    main()