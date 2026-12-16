import socket
import threading

from auth.auth import authenticate
from filesystem.vfs import VirtualFileSystem
from utils.logger import (
    log_info,
    log_warning,
    log_error
)


HOST = "127.0.0.1"
PORT = 5000

vfs = VirtualFileSystem()

server_running = True
server_socket = None


def handle_client(client_socket, client_address):

    username = "unknown"

    try:

        log_info(
            f"CLIENT CONNECTED | "
            f"Address={client_address}"
        )

        # =============================
        # LOGIN
        # =============================

        login_data = client_socket.recv(
            4096
        ).decode().strip()

        if not login_data.startswith(
            "LOGIN|"
        ):

            client_socket.send(
                b"LOGIN FAILED|Invalid login request"
            )

            return

        parts = login_data.split("|", 2)

        if len(parts) != 3:

            client_socket.send(
                b"LOGIN FAILED|Invalid login format"
            )

            return

        username = parts[1]
        password = parts[2]

        role = authenticate(
            username,
            password
        )

        if role is None:

            log_warning(
                f"LOGIN FAILED | "
                f"Username={username} | "
                f"Address={client_address}"
            )

            client_socket.send(
                b"LOGIN FAILED|Invalid credentials"
            )

            return

        log_info(
            f"LOGIN SUCCESS | "
            f"Username={username} | "
            f"Role={role} | "
            f"Address={client_address}"
        )

        client_socket.send(
            f"LOGIN SUCCESS|{role}".encode()
        )

        # =============================
        # COMMAND LOOP
        # =============================

        while True:

            data = client_socket.recv(
                4096
            )

            if not data:

                break

            command = data.decode().strip()

            if not command:

                continue

            # =============================
            # EXIT
            # =============================

            if command == "EXIT":

                client_socket.send(
                    b"GOODBYE"
                )

                break

            # =============================
            # LIST
            # =============================

            elif command.startswith("LIST|"):

                parts = command.split("|", 1)

                directory = parts[1]

                success, result = (
                    vfs.list_files(
                        role,
                        directory,
                        username=username
                    )
                )

                if success:

                    response = (
                        "LIST SUCCESS|"
                        + ",".join(result)
                    )

                else:

                    response = (
                        "LIST FAILED|"
                        + result
                    )

                client_socket.send(
                    response.encode()
                )

            # =============================
            # READ
            # =============================

            elif command.startswith("READ|"):

                parts = command.split("|", 1)

                path = parts[1]

                success, result = (
                    vfs.read_file(
                        role,
                        path,
                        username=username
                    )
                )

                if success:

                    response = (
                        "READ SUCCESS|"
                        + result
                    )

                else:

                    response = (
                        "READ FAILED|"
                        + result
                    )

                client_socket.send(
                    response.encode()
                )

            # =============================
            # CREATE
            # =============================

            elif command.startswith("CREATE|"):

                parts = command.split("|", 2)

                if len(parts) != 3:

                    client_socket.send(
                        b"CREATE FAILED|Invalid format"
                    )

                    continue

                path = parts[1]
                content = parts[2]

                success, result = (
                    vfs.create_file(
                        role,
                        path,
                        content,
                        username=username
                    )
                )

                if success:

                    response = (
                        "CREATE SUCCESS|"
                        + result
                    )

                else:

                    response = (
                        "CREATE FAILED|"
                        + result
                    )

                client_socket.send(
                    response.encode()
                )

            # =============================
            # WRITE
            # =============================

            elif command.startswith("WRITE|"):

                parts = command.split("|", 2)

                if len(parts) != 3:

                    client_socket.send(
                        b"WRITE FAILED|Invalid format"
                    )

                    continue

                path = parts[1]
                content = parts[2]

                success, result = (
                    vfs.write_file(
                        role,
                        path,
                        content,
                        username=username
                    )
                )

                if success:

                    response = (
                        "WRITE SUCCESS|"
                        + result
                    )

                else:

                    response = (
                        "WRITE FAILED|"
                        + result
                    )

                client_socket.send(
                    response.encode()
                )

            # =============================
            # DELETE
            # =============================

            elif command.startswith("DELETE|"):

                parts = command.split("|", 1)

                path = parts[1]

                success, result = (
                    vfs.delete_file(
                        role,
                        path,
                        username=username
                    )
                )

                if success:

                    response = (
                        "DELETE SUCCESS|"
                        + result
                    )

                else:

                    response = (
                        "DELETE FAILED|"
                        + result
                    )

                client_socket.send(
                    response.encode()
                )

            # =============================
            # UNKNOWN COMMAND
            # =============================

            else:

                log_warning(
                    f"UNKNOWN COMMAND | "
                    f"Username={username} | "
                    f"Command={command}"
                )

                client_socket.send(
                    b"UNKNOWN COMMAND"
                )

    except ConnectionResetError:

        log_warning(
            f"CLIENT CONNECTION RESET | "
            f"Username={username} | "
            f"Address={client_address}"
        )

    except Exception as e:

        log_error(
            f"CLIENT ERROR | "
            f"Username={username} | "
            f"Error={e}"
        )

    finally:

        try:

            client_socket.shutdown(
                socket.SHUT_RDWR
            )

        except Exception:
            pass

        try:

            client_socket.close()

        except Exception:
            pass

        log_info(
            f"CLIENT DISCONNECTED | "
            f"Username={username} | "
            f"Address={client_address}"
        )


def start_server():

    global server_socket
    global server_running

    server_socket = socket.socket(
        socket.AF_INET,
        socket.SOCK_STREAM
    )

    server_socket.setsockopt(
        socket.SOL_SOCKET,
        socket.SO_REUSEADDR,
        1
    )

    server_socket.bind(
        (HOST, PORT)
    )

    server_socket.listen(5)

    server_socket.settimeout(1.0)

    server_running = True

    print("=" * 60)
    print("       THREAD-SAFE P2P VFS SERVER")
    print("=" * 60)

    print(
        f"\nServer running on "
        f"{HOST}:{PORT}"
    )

    print(
        "Press CTRL+C to stop the server."
    )

    log_info(
        f"SERVER STARTED | "
        f"Address={HOST}:{PORT}"
    )

    try:

        while server_running:

            try:

                client_socket, client_address = (
                    server_socket.accept()
                )

            except socket.timeout:

                continue

            client_thread = threading.Thread(
                target=handle_client,
                args=(
                    client_socket,
                    client_address
                ),
                daemon=True
            )

            client_thread.start()

    except KeyboardInterrupt:

        print(
            "\n\nShutdown signal received."
        )

        log_info(
            "SERVER SHUTDOWN REQUESTED"
        )

    finally:

        server_running = False

        if server_socket is not None:

            try:

                server_socket.close()

            except Exception:
                pass

        log_info(
            "SERVER STOPPED"
        )

        print(
            "Server stopped cleanly."
        )


if __name__ == "__main__":

    start_server()