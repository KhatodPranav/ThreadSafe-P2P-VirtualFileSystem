#python -m tests.test_threads
import threading

from filesystem.vfs import VirtualFileSystem


# Create one shared VFS instance
vfs = VirtualFileSystem()


def write_operation(thread_id):
    """
    Function executed by each thread.
    """

    print(f"Thread-{thread_id} waiting to write...")

    success, message = vfs.write_file(
        "ADMIN",
        "/documents/shared.txt",
        f"Written by Thread-{thread_id}"
    )

    print(f"Thread-{thread_id}: {message}")


def main():

    # Create the shared file before starting threads
    success, message = vfs.create_file(
        "ADMIN",
        "/documents/shared.txt",
        "Initial content"
    )

    print("File setup:", message)

    # Store our threads
    threads = []

    # Create 5 threads
    for i in range(5):

        thread = threading.Thread(
            target=write_operation,
            args=(i + 1,)
        )

        threads.append(thread)

    print("\nStarting threads...\n")

    # Start all threads
    for thread in threads:
        thread.start()

    # Wait for all threads to finish
    for thread in threads:
        thread.join()

    print("\nAll threads completed.")

    # Read the final file
    success, content = vfs.read_file(
        "ADMIN",
        "/documents/shared.txt"
    )

    print("\nFinal file content:")
    print(content)


if __name__ == "__main__":
    main()