import socket


HOST = "127.0.0.1"
PORT = 5000


def start_client():

    client_socket = socket.socket(
        socket.AF_INET,
        socket.SOCK_STREAM
    )

    client_socket.connect(
        (HOST, PORT)
    )

    print("Connected to P2P server.")

    # =============================
    # LOGIN
    # =============================

    username = input("Username: ")
    password = input("Password: ")

    login_message = (
        f"LOGIN|{username}|{password}"
    )

    client_socket.send(
        login_message.encode()
    )

    response = client_socket.recv(4096)

    response = response.decode()

    print("\nServer:", response)

    if not response.startswith("LOGIN SUCCESS"):

        print("Login failed.")

        client_socket.close()

        return

    # =============================
    # COMMAND LOOP
    # =============================

    while True:

        print("\nAvailable commands:")
        print("1. LIST")
        print("2. READ")
        print("3. CREATE")
        print("4. WRITE")
        print("5. DELETE")
        print("6. EXIT")

        choice = input(
            "\nEnter choice: "
        )

        # =============================
        # LIST
        # =============================

        if choice == "1":

            directory = input(
                "Virtual directory "
                "(example: /documents): "
            )

            message = (
                f"LIST|{directory}"
            )

            client_socket.send(
                message.encode()
            )

            response = client_socket.recv(
                4096
            )

            print(
                "\nServer:",
                response.decode()
            )

        # =============================
        # READ
        # =============================

        elif choice == "2":

            virtual_path = input(
                "Virtual file path "
                "(example: /documents/test.txt): "
            )

            message = (
                f"READ|{virtual_path}"
            )

            client_socket.send(
                message.encode()
            )

            response = client_socket.recv(
                4096
            )

            print(
                "\nServer:",
                response.decode()
            )

        # =============================
        # CREATE
        # =============================

        elif choice == "3":

            virtual_path = input(
                "New virtual file path "
                "(example: /documents/new.txt): "
            )

            content = input(
                "File content: "
            )

            message = (
                f"CREATE|{virtual_path}|{content}"
            )

            client_socket.send(
                message.encode()
            )

            response = client_socket.recv(
                4096
            )

            print(
                "\nServer:",
                response.decode()
            )

        # =============================
        # WRITE
        # =============================

        elif choice == "4":

            virtual_path = input(
                "Virtual file path to modify "
                "(example: /documents/test.txt): "
            )

            content = input(
                "New file content: "
            )

            message = (
                f"WRITE|{virtual_path}|{content}"
            )

            client_socket.send(
                message.encode()
            )

            response = client_socket.recv(
                4096
            )

            print(
                "\nServer:",
                response.decode()
            )

        # =============================
        # DELETE
        # =============================

        elif choice == "5":

            virtual_path = input(
                "Virtual file path to delete "
                "(example: /documents/test.txt): "
            )

            message = (
                f"DELETE|{virtual_path}"
            )

            client_socket.send(
                message.encode()
            )

            response = client_socket.recv(
                4096
            )

            print(
                "\nServer:",
                response.decode()
            )

        # =============================
        # EXIT
        # =============================

        elif choice == "6":

            break

        # =============================
        # INVALID
        # =============================

        else:

            print("Invalid choice.")

    client_socket.close()

    print("\nDisconnected from server.")


if __name__ == "__main__":
    start_client()