"""Database initialization helpers."""

from pathlib import Path

from app.config import DATABASE_PATH
from app.database.connection import database_connection
from app.database.seed import seed_if_empty


SCHEMA_PATH = Path(__file__).resolve().parent / "schema.sql"


def initialize_database() -> None:
    DATABASE_PATH.parent.mkdir(parents=True, exist_ok=True)
    with database_connection() as connection:
        connection.executescript(SCHEMA_PATH.read_text(encoding="utf-8"))
        seed_if_empty(connection)
        connection.commit()
