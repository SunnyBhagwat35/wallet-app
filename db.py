import os
import sqlite3
from contextlib import closing
from pathlib import Path


SCHEMA_PATH = Path(__file__).with_name("schema.sql")
DEFAULT_DB_PATH = Path("/tmp/wallet-app.sqlite3")


def connect() -> sqlite3.Connection:
    """Open a new SQLite connection for the current request or operation."""
    database_path = os.environ.get("WALLET_DB_PATH", str(DEFAULT_DB_PATH))
    connection = sqlite3.connect(database_path, isolation_level=None)
    connection.row_factory = sqlite3.Row
    return connection


def init_schema() -> None:
    schema = SCHEMA_PATH.read_text(encoding="utf-8")
    with closing(connect()) as connection:
        connection.executescript(schema)
