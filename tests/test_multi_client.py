import socket
import threading
import time


HOST = "127.0.0.1"
PORT = 5000


def client_worker(client_id):

    try:

        # =============================
        # CONNECT
        # =============================

        client_socket = socket.socket(
            socket.AF_INET,
            socket.SOCK_STREAM
        )

        client_socket.connect(
            (HOST, PORT)
        )

        print(
            f"[CLIENT {client_id}] Connected"
        )

        # =============================
        # LOGIN
        # =============================

        login_message = (
            "LOGIN|tanishq|tanishq123"
        )

        client_socket.send(
            login_message.encode()
        )

        response = client_socket.recv(
            4096
        ).decode()

        print(
            f"[CLIENT {client_id}] "
            f"Login: {response}"
        )

        if not response.startswith(
            "LOGIN SUCCESS"
        ):

            print(
                f"[CLIENT {client_id}] "
                f"Login failed"
            )

            client_socket.close()

            return

        # Small delay so multiple clients
        # overlap during execution

        time.sleep(0.2)

        # =============================
        # CREATE
        # =============================

        file_path = (
            f"/documents/thread_{client_id}.txt"
        )

        create_message = (
            f"CREATE|{file_path}|"
            f"Created by client {client_id}"
        )

        client_socket.send(
            create_message.encode()
        )

        response = client_socket.recv(
            4096
        ).decode()

        print(
            f"[CLIENT {client_id}] "
            f"CREATE: {response}"
        )

        # =============================
        # WRITE
        # =============================

        write_message = (
            f"WRITE|{file_path}|"
            f"Updated by client {client_id}"
        )

        client_socket.send(
            write_message.encode()
        )

        response = client_socket.recv(
            4096
        ).decode()

        print(
            f"[CLIENT {client_id}] "
            f"WRITE: {response}"
        )

        # =============================
        # READ
        # =============================

        read_message = (
            f"READ|{file_path}"
        )

        client_socket.send(
            read_message.encode()
        )

        response = client_socket.recv(
            4096
        ).decode()

        print(
            f"[CLIENT {client_id}] "
            f"READ: {response}"
        )

        # =============================
        # DISCONNECT
        # =============================

        client_socket.close()

        print(
            f"[CLIENT {client_id}] "
            f"Disconnected"
        )

    except Exception as e:

        print(
            f"[CLIENT {client_id}] "
            f"ERROR: {e}"
        )


def main():

    print("=" * 60)

    print(
        "       MULTI-CLIENT CONCURRENCY TEST"
    )

    print("=" * 60)

    threads = []

    # Create multiple clients

    for client_id in range(1, 6):

        thread = threading.Thread(
            target=client_worker,
            args=(client_id,)
        )

        threads.append(thread)

    print(
        "\nStarting 5 clients simultaneously...\n"
    )

    # Start all clients

    for thread in threads:

        thread.start()

    # Wait for all clients

    for thread in threads:

        thread.join()

    print(
        "\n" + "=" * 60
    )

    print(
        "All client threads completed."
    )

    print(
        "=" * 60
    )


if __name__ == "__main__":

    main()