"""Assign existing transactions to a default owner.

The active owner is the first admin user. If no admin exists, the
first user is used instead.
"""

import json
from datetime import date, datetime
from pathlib import Path

from sqlalchemy import create_engine, inspect, text
from dotenv import load_dotenv
import os


load_dotenv()
DB_URL = os.getenv("DB_URL")

if not DB_URL:
    raise RuntimeError("DB_URL is not set")

engine = create_engine(DB_URL)


def serialize(value):
    if isinstance(value, (date, datetime)):
        return value.isoformat()
    return value


def create_backup():
    backup_dir = Path(__file__).resolve().parent.parent / "backups"
    backup_dir.mkdir(exist_ok=True)

    timestamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    backup_file = backup_dir / f"transaction_owner_backup_{timestamp}.json"

    with engine.connect() as connection:
        transactions = connection.execute(text("""
            SELECT id, amount, type, category, description, date
            FROM transactions
            ORDER BY id
        """)).mappings().all()

        users = connection.execute(text("""
            SELECT id, username, role
            FROM users
            ORDER BY id
        """)).mappings().all()

    payload = {
        "transactions": [
            {key: serialize(value) for key, value in row.items()}
            for row in transactions
        ],
        "users": [
            {key: serialize(value) for key, value in row.items()}
            for row in users
        ],
    }

    backup_file.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(f"Backup created: {backup_file}")


def migrate_postgresql():
    inspector = inspect(engine)
    transaction_columns = {
        column["name"] for column in inspector.get_columns("transactions")
    }

    with engine.begin() as connection:
        admin = connection.execute(text("""
            SELECT id
            FROM users
            WHERE role = 'admin'
            ORDER BY id
            LIMIT 1
        """)).scalar()

        if admin is None:
            admin = connection.execute(text("""
                SELECT id
                FROM users
                ORDER BY id
                LIMIT 1
            """)).scalar()

        if admin is None:
            raise RuntimeError("Cannot migrate transactions: no users exist")

        if "user_id" not in transaction_columns:
            connection.execute(text(
                "ALTER TABLE transactions ADD COLUMN user_id INTEGER"
            ))

        connection.execute(
            text("UPDATE transactions SET user_id = :owner WHERE user_id IS NULL"),
            {"owner": admin},
        )

        connection.execute(text(
            "ALTER TABLE transactions ALTER COLUMN user_id SET NOT NULL"
        ))

        foreign_key_exists = connection.execute(text("""
            SELECT EXISTS (
                SELECT 1
                FROM pg_constraint
                WHERE conrelid = 'transactions'::regclass
                  AND conname = 'fk_transactions_user_id'
            )
        """)).scalar()

        if not foreign_key_exists:
            connection.execute(text("""
                ALTER TABLE transactions
                ADD CONSTRAINT fk_transactions_user_id
                FOREIGN KEY (user_id)
                REFERENCES users(id)
                ON DELETE CASCADE
            """))

        index_exists = connection.execute(text("""
            SELECT EXISTS (
                SELECT 1
                FROM pg_indexes
                WHERE tablename = 'transactions'
                  AND indexname = 'ix_transactions_user_id'
            )
        """)).scalar()

        if not index_exists:
            connection.execute(text(
                "CREATE INDEX ix_transactions_user_id ON transactions(user_id)"
            ))

        unassigned = connection.execute(text("""
            SELECT COUNT(*) FROM transactions WHERE user_id IS NULL
        """)).scalar()

        print(f"Existing transactions assigned to user ID: {admin}")
        print(f"Unassigned transactions: {unassigned}")


def migrate():
    if engine.url.get_backend_name() != "postgresql":
        raise RuntimeError(
            "This script currently migrates PostgreSQL. "
            "SQLite requires a table rebuild."
        )

    create_backup()
    migrate_postgresql()


if __name__ == "__main__":
    migrate()
