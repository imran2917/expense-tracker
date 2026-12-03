import sqlite3
from datetime import datetime

from sqlalchemy import text
from core.db import engine


# 1. Open the SQLite backup
sqlite_db = sqlite3.connect("expense_pre_postgres_20261203.db")
sqlite_db.row_factory = sqlite3.Row

try:
    # 2. Read users and expenses
    users = [dict(row) for row in sqlite_db.execute("SELECT * FROM users")]
    expenses = [dict(row) for row in sqlite_db.execute("SELECT * FROM expense")]

    # 3. Convert SQLite timestamp strings into Python datetime objects
    for user in users:
        user["created_at"] = datetime.fromisoformat(user["created_at"])

    for expense in expenses:
        expense["created_at"] = datetime.fromisoformat(expense["created_at"])
        if expense["updated_at"]:
            expense["updated_at"] = datetime.fromisoformat(expense["updated_at"])
        expense["show"] = bool(expense["show"])

    # 4. Insert everything into PostgreSQL
    with engine.begin() as connection:

        # Safety check: prevent duplicate records
        counts = connection.execute(text("""
            SELECT
                (SELECT COUNT(*) FROM users),
                (SELECT COUNT(*) FROM expense)
        """)).one()

        if counts[0] != 0 or counts[1] != 0:
            raise RuntimeError("PostgreSQL is not empty. Migration stopped.")

        # Insert users first because expenses depend on users
        connection.execute(text("""
            INSERT INTO users
            (id, name, username, email, hashed_password, created_at)
            VALUES
            (:id, :name, :username, :email, :hashed_password, :created_at)
        """), users)

        # Insert expenses with their original user_id
        connection.execute(text("""
            INSERT INTO expense
            (id, title, description, show, amount,
             created_at, updated_at, user_id)
            VALUES
            (:id, :title, :description, :show, :amount,
             :created_at, :updated_at, :user_id)
        """), expenses)

        # Synchronize PostgreSQL auto-increment IDs
        for table in ("users", "expense"):
            connection.execute(text(f"""
                SELECT setval(
                    pg_get_serial_sequence('{table}', 'id'),
                    COALESCE(MAX(id), 1),
                    COUNT(*) > 0
                )
                FROM {table}
            """))

    print(f"Migration successful: {len(users)} users, {len(expenses)} expenses.")

finally:
    sqlite_db.close()
