"""One-time migration for existing plaintext user passwords.

Run from the project directory:
    python migrations/migrate_passwords.py

The script creates a backup for SQLite databases before changing the users table.
"""

import os
import shutil
import sys
from datetime import datetime

from sqlalchemy import create_engine, inspect, text

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from dotenv import load_dotenv
from passwords import hash_password

load_dotenv()
DB_URL = os.getenv("DB_URL", "sqlite:///./transactions.db")


def sqlite_database_path(url: str) -> str | None:
    if not url.startswith("sqlite:") or url == "sqlite:///:memory:":
        return None

    relative_path = url.removeprefix("sqlite:///./")
    if relative_path == url:
        relative_path = url.removeprefix("sqlite:///")

    return os.path.abspath(relative_path)


def migrate_passwords() -> None:
    engine = create_engine(DB_URL)
    inspector = inspect(engine)

    if "users" not in inspector.get_table_names():
        print("No users table found; migration skipped.")
        return

    columns = {column["name"] for column in inspector.get_columns("users")}

    if "password" not in columns:
        if "password_hash" in columns:
            print("Migration already applied; no plaintext password column found.")
            return
        raise RuntimeError("Users table has neither password nor password_hash.")

    if "password_hash" not in columns:
        backup_path = sqlite_database_path(DB_URL)
        if backup_path and os.path.exists(backup_path):
            timestamp = datetime.now().strftime("%Y%m%d-%H%M%S")
            backup_file = f"{backup_path}.bak-{timestamp}"
            shutil.copy2(backup_path, backup_file)
            print(f"SQLite backup created: {backup_file}")

        with engine.begin() as connection:
            connection.execute(text(
                "ALTER TABLE users ADD COLUMN password_hash VARCHAR"
            ))

    with engine.begin() as connection:
        rows = connection.execute(text(
            "SELECT id, password, password_hash FROM users"
        ))

        for row in rows:
            current_hash = row.password_hash
            plaintext = row.password

            if current_hash:
                continue

            if isinstance(plaintext, str) and plaintext.startswith("$argon2"):
                new_hash = plaintext
            else:
                new_hash = hash_password(plaintext)

            connection.execute(
                text("UPDATE users SET password_hash = :password_hash WHERE id = :id"),
                {"password_hash": new_hash, "id": row.id},
            )

        connection.execute(text("ALTER TABLE users DROP COLUMN password"))

    print("Password migration completed successfully.")


if __name__ == "__main__":
    migrate_passwords()
