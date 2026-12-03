import os
import sqlite3
from contextlib import closing
from pathlib import Path


SCHEMA_PATH = Path(__file__).with_name("schema.sql")
DEFAULT_DB_PATH = Path("wallet.db")


def connect() -> sqlite3.Connection:
    """Open a new SQLite connection for the current request or operation."""
    database_path = os.environ.get("WALLET_DB", str(DEFAULT_DB_PATH))
    connection = sqlite3.connect(database_path, isolation_level=None)
    connection.row_factory = sqlite3.Row
    return connection


def init_schema() -> None:
    schema = SCHEMA_PATH.read_text(encoding="utf-8")
    with closing(connect()) as connection:
        connection.executescript(schema)
        columns = {
            row["name"]: row
            for row in connection.execute("PRAGMA table_info(transactions)").fetchall()
        }
        if "type" not in columns or columns["source_account_id"]["notnull"]:
            connection.execute("BEGIN IMMEDIATE")
            connection.execute(
                "CREATE TABLE transactions_new ("
                "id INTEGER PRIMARY KEY AUTOINCREMENT, "
                "type TEXT NOT NULL CHECK (type IN ('deposit', 'transfer')), "
                "source_account_id INTEGER REFERENCES accounts (id), "
                "destination_account_id INTEGER NOT NULL REFERENCES accounts (id), "
                "amount INTEGER NOT NULL CHECK (amount > 0), "
                "created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP"
                ")"
            )
            if "type" in columns:
                connection.execute(
                    "INSERT INTO transactions_new "
                    "(id, type, source_account_id, destination_account_id, amount, created_at) "
                    "SELECT id, type, source_account_id, destination_account_id, amount, created_at "
                    "FROM transactions"
                )
            else:
                connection.execute(
                    "INSERT INTO transactions_new "
                    "(id, type, source_account_id, destination_account_id, amount, created_at) "
                    "SELECT id, 'transfer', source_account_id, destination_account_id, amount, created_at "
                    "FROM transactions"
                )
            connection.execute("DROP TABLE transactions")
            connection.execute("ALTER TABLE transactions_new RENAME TO transactions")
            connection.commit()
