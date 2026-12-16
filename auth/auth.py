##RUN WITH python -m auth.auth

from database.database import (
    get_connection,
    verify_password
)

from auth.rbac import check_permission


def authenticate(username, password):
    """
    Authenticate a user using username and password.
    Returns the user's role if authentication succeeds.
    """

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute(
        """
        SELECT password, role
        FROM users
        WHERE username = ?
        """,
        (username,)
    )

    result = cursor.fetchone()

    conn.close()

    if result is None:
        return None

    stored_password = result[0]
    role = result[1]

    try:

        salt_hex, hash_hex = stored_password.split(":")

    except ValueError:

        return None

    if verify_password(
        password,
        salt_hex,
        hash_hex
    ):

        return role

    return None


def authorize(role, permission):
    """
    Check whether the authenticated user's role
    has the requested permission.
    """

    return check_permission(
        role,
        permission
    )


if __name__ == "__main__":

    username = input("Username: ")
    password = input("Password: ")

    role = authenticate(
        username,
        password
    )

    if role:

        print("\nLogin successful!")
        print(f"Role: {role}")

        permission = input(
            "Enter permission to test "
            "(READ/WRITE/CREATE/DELETE): "
        ).upper()

        if authorize(
            role,
            permission
        ):

            print("✅ ACCESS GRANTED")

        else:

            print("❌ ACCESS DENIED")

    else:

        print("\n❌ Invalid username or password")