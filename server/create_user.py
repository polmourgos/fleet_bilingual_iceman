"""Create an application user interactively; passwords are never stored in plaintext."""
import getpass
from .db import connect
from .security import hash_password


def main():
    username = input("Username: ").strip()
    if not username:
        raise SystemExit("Username cannot be empty")
    password = getpass.getpass("Password (minimum 12 characters): ")
    confirmation = getpass.getpass("Repeat password: ")
    if password != confirmation:
        raise SystemExit("Passwords do not match")
    role = input("Role [admin/operator/viewer] (default operator): ").strip().lower() or "operator"
    if role not in {"admin", "operator", "viewer"}:
        raise SystemExit("Invalid role")
    with connect() as conn:
        conn.execute(
            "INSERT INTO app_users(username, password_hash, role) VALUES (%s, %s, %s)",
            (username, hash_password(password), role),
        )
    print(f"User {username!r} created.")


if __name__ == "__main__":
    main()
