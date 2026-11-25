import getpass
import sys

from app.auth import hash_password
from app.database import get_db_connection, initialize_database


def main():
    initialize_database()

    username = input("Enter administrator username: ").strip()

    if not username:
        print("Username cannot be empty.")
        sys.exit(1)

    password = getpass.getpass("Enter administrator password: ")

    if len(password) < 12:
        print("Password must contain at least 12 characters.")
        sys.exit(1)

    confirm_password = getpass.getpass("Confirm administrator password: ")

    if password != confirm_password:
        print("Passwords do not match.")
        sys.exit(1)

    connection = get_db_connection()

    try:
        existing_admin = connection.execute(
            "SELECT id FROM users WHERE role = 'admin' LIMIT 1"
        ).fetchone()

        if existing_admin:
            print("An administrator account already exists.")
            sys.exit(1)

        connection.execute(
            """
            INSERT INTO users (username, password_hash, role)
            VALUES (?, ?, 'admin')
            """,
            (username, hash_password(password)),
        )

        connection.commit()
        print(f"Administrator account '{username}' created successfully.")

    except Exception as error:
        connection.rollback()

        if "UNIQUE constraint failed" in str(error):
            print("That username already exists. Choose another username.")
        else:
            raise

    finally:
        connection.close()


if __name__ == "__main__":
    main()
