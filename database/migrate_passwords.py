from database.database import (
    get_connection,
    hash_password
)


USERS = {
    "admin": "admin123",
    "tanishq": "tanishq123",
    "vaishnavi": "vaishnavi123"
}


def migrate_passwords():

    conn = get_connection()
    cursor = conn.cursor()

    for username, password in USERS.items():

        salt, password_hash = hash_password(
            password
        )

        stored_password = (
            salt + ":" + password_hash
        )

        cursor.execute(
            """
            UPDATE users
            SET password = ?
            WHERE username = ?
            """,
            (
                stored_password,
                username
            )
        )

        print(
            f"Password upgraded for '{username}'."
        )

    conn.commit()
    conn.close()

    print("\nPassword migration completed.")


if __name__ == "__main__":
    migrate_passwords()