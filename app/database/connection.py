"""SQLite connection and query helpers."""

from __future__ import annotations

from collections.abc import Sequence
from contextlib import contextmanager
from typing import Any
import sqlite3
from sqlite3 import Connection, Cursor, Row

from app.config import DATABASE_DIR, DATABASE_PATH

QueryParams = Sequence[Any] | dict[str, Any] | None


def get_connection() -> Connection:
    """Create a SQLite connection with project defaults enabled."""
    DATABASE_DIR.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(DATABASE_PATH)
    connection.row_factory = Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


@contextmanager
def database_connection() -> Connection:
    """Open a connection and close it after the caller finishes."""
    connection = get_connection()
    try:
        yield connection
    finally:
        connection.close()


def execute_query(
    query: str,
    params: QueryParams = None,
    *,
    commit: bool = True,
) -> Cursor:
    """Run INSERT/UPDATE/DELETE or DDL SQL and optionally commit it."""
    with database_connection() as connection:
        try:
            cursor = connection.execute(query, _normalize_params(params))
            if commit:
                connection.commit()
            return cursor
        except sqlite3.DatabaseError:
            connection.rollback()
            raise


def fetch_one(query: str, params: QueryParams = None) -> Row | None:
    """Run SELECT and return one row as sqlite3.Row."""
    with database_connection() as connection:
        return connection.execute(query, _normalize_params(params)).fetchone()


def fetch_all(query: str, params: QueryParams = None) -> list[Row]:
    """Run SELECT and return all rows as sqlite3.Row objects."""
    with database_connection() as connection:
        return list(connection.execute(query, _normalize_params(params)).fetchall())


def _normalize_params(params: QueryParams) -> Sequence[Any] | dict[str, Any]:
    if params is None:
        return ()
    return params
