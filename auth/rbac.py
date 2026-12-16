# Role-Based Access Control (RBAC)

ROLE_PERMISSIONS = {
    "ADMIN": {
        "READ",
        "WRITE",
        "CREATE",
        "DELETE"
    },

    "EDITOR": {
        "READ",
        "WRITE",
        "CREATE"
    },

    "VIEWER": {
        "READ"
    }
}


def check_permission(role, permission):
    """
    Check whether a role has a specific permission.
    """

    if role not in ROLE_PERMISSIONS:
        return False

    return permission in ROLE_PERMISSIONS[role]


def get_permissions(role):
    """
    Return all permissions associated with a role.
    """

    return ROLE_PERMISSIONS.get(role, set())


if __name__ == "__main__":

    print("=== RBAC TEST ===")

    roles = ["ADMIN", "EDITOR", "VIEWER"]

    for role in roles:
        print(f"\n{role}")
        print("Permissions:", get_permissions(role))

    print("\n=== Permission Tests ===")

    print(
        "ADMIN DELETE:",
        check_permission("ADMIN", "DELETE")
    )

    print(
        "EDITOR WRITE:",
        check_permission("EDITOR", "WRITE")
    )

    print(
        "EDITOR DELETE:",
        check_permission("EDITOR", "DELETE")
    )

    print(
        "VIEWER READ:",
        check_permission("VIEWER", "READ")
    )

    print(
        "VIEWER WRITE:",
        check_permission("VIEWER", "WRITE")
    )