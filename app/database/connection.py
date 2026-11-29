"""Database connection and initialization module."""
import sqlite3
import os
from contextlib import contextmanager
from pathlib import Path

DB_PATH = Path(__file__).parent.parent.parent / "data" / "inventory.db"


def get_db_path() -> Path:
    DB_PATH.parent.mkdir(exist_ok=True)
    return DB_PATH


@contextmanager
def get_connection():
    """Context manager for database connections."""
    conn = sqlite3.connect(str(get_db_path()))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def execute_query(query: str, params: tuple = ()):
    """Execute a query and return results."""
    with get_connection() as conn:
        cursor = conn.execute(query, params)
        return [dict(row) for row in cursor.fetchall()]


def execute_write(query: str, params: tuple = ()):
    """Execute a write query and return lastrowid."""
    with get_connection() as conn:
        cursor = conn.execute(query, params)
        return cursor.lastrowid


def execute_many(query: str, params_list: list):
    """Execute a query with multiple parameter sets."""
    with get_connection() as conn:
        conn.executemany(query, params_list)
