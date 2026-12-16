import threading
import time

from filesystem.vfs import VirtualFileSystem


def test_vfs_lock_timeout():

    print("=" * 60)
    print("VFS LOCK TIMEOUT TEST")
    print("=" * 60)

    vfs = VirtualFileSystem()

    # Make the test fast
    vfs.LOCK_TIMEOUT = 1

    # Intentionally occupy the VFS lock
    vfs.lock.acquire()

    result = {}

    def blocked_operation():

        success, message = vfs.read_file(
            "ADMIN",
            "/documents/test.txt"
        )

        result["success"] = success
        result["message"] = message

    thread = threading.Thread(
        target=blocked_operation
    )

    print("\nMain thread acquired VFS lock.")
    print("Worker thread attempting READ...")

    thread.start()
    thread.join()

    # Always release the lock
    vfs.lock.release()

    print("\nWorker result:")
    print(
        "Success:",
        result.get("success")
    )

    print(
        "Message:",
        result.get("message")
    )

    if (
        result.get("success") is False
        and
        result.get("message") ==
        "VFS BUSY: Could not acquire lock."
    ):

        print(
            "\n✅ LOCK TIMEOUT TEST PASSED"
        )

    else:

        print(
            "\n❌ LOCK TIMEOUT TEST FAILED"
        )


def test_deadlock_prevention():

    print("\n" + "=" * 60)
    print("DEADLOCK PREVENTION TEST")
    print("=" * 60)

    lock_a = threading.Lock()
    lock_b = threading.Lock()

    results = []

    def worker_1():

        acquired_a = lock_a.acquire(
            timeout=2
        )

        if not acquired_a:
            results.append(
                "Worker 1 failed to acquire Lock A"
            )
            return

        try:

            print(
                "Worker 1 acquired Lock A"
            )

            time.sleep(0.2)

            acquired_b = lock_b.acquire(
                timeout=1
            )

            if not acquired_b:

                results.append(
                    "Worker 1 timed out on Lock B"
                )

                return

            try:

                print(
                    "Worker 1 acquired Lock B"
                )

            finally:

                lock_b.release()

        finally:

            lock_a.release()

    def worker_2():

        acquired_b = lock_b.acquire(
            timeout=2
        )

        if not acquired_b:
            results.append(
                "Worker 2 failed to acquire Lock B"
            )
            return

        try:

            print(
                "Worker 2 acquired Lock B"
            )

            time.sleep(0.2)

            acquired_a = lock_a.acquire(
                timeout=1
            )

            if not acquired_a:

                results.append(
                    "Worker 2 timed out on Lock A"
                )

                return

            try:

                print(
                    "Worker 2 acquired Lock A"
                )

            finally:

                lock_a.release()

        finally:

            lock_b.release()

    thread_1 = threading.Thread(
        target=worker_1
    )

    thread_2 = threading.Thread(
        target=worker_2
    )

    thread_1.start()
    thread_2.start()

    thread_1.join()
    thread_2.join()

    print("\nResults:")

    for result in results:
        print("-", result)

    if results:

        print(
            "\n✅ DEADLOCK PREVENTION TEST PASSED"
        )

        print(
            "Timeout prevented indefinite blocking."
        )

    else:

        print(
            "\n⚠️ No contention occurred."
        )


if __name__ == "__main__":

    test_vfs_lock_timeout()

    test_deadlock_prevention()

    print("\n" + "=" * 60)
    print("DEADLOCK TESTING COMPLETED")
    print("=" * 60)