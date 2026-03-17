import os
import sqlite3

import mysql.connector
from mysql.connector.cursor import MySQLCursorDict


def is_postgres_enabled() -> bool:
    """Return True when PostgreSQL DATABASE_URL is configured."""
    if not os.environ.get('DATABASE_URL'):
        return False
    
    try:
        import psycopg2
        import psycopg2.extras
        return True
    except ImportError:
        return False


def is_mysql_enabled() -> bool:
    """Return True when MySQL environment variables are fully configured."""
    return bool(
        os.environ.get('MYSQL_HOST')
        and os.environ.get('MYSQL_USER')
        and os.environ.get('MYSQL_PASSWORD')
        and os.environ.get('MYSQL_DATABASE')
    )


def format_query(query: str) -> str:
    """Convert %s placeholders to ? for SQLite when needed."""
    if not is_postgres_enabled() and not is_mysql_enabled():
        return query.replace('%s', '?')
    return query


def get_connection():
    """Return a database connection.

    Uses PostgreSQL if DATABASE_URL is set (Render).
    Uses MySQL if MYSQL_* env vars are set.
    Otherwise falls back to local SQLite (development).
    """
    if is_postgres_enabled():
        try:
            import psycopg2
            import psycopg2.extras
            return psycopg2.connect(os.environ.get('DATABASE_URL'), cursor_factory=psycopg2.extras.RealDictCursor)
        except ImportError:
            pass  # Fall back to next option

    if is_mysql_enabled():
        host = os.environ.get('MYSQL_HOST')
        user = os.environ.get('MYSQL_USER')
        password = os.environ.get('MYSQL_PASSWORD')
        database = os.environ.get('MYSQL_DATABASE')

        return mysql.connector.connect(
            host=host,
            user=user,
            password=password,
            database=database,
            cursorclass=MySQLCursorDict
        )

    # Fallback to SQLite
    db_path = os.path.join(os.path.dirname(__file__), 'aadhaar.db')
    conn = sqlite3.connect(db_path, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def get_db_type():
    if is_postgres_enabled():
        return 'postgres'
    if is_mysql_enabled():
        return 'mysql'
    return 'sqlite'

    # Ensure schema exists
    with conn:
        conn.execute(
            """CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT,
            dob TEXT,
            gender TEXT,
            address TEXT,
            phone TEXT,
            aadhaar_number TEXT UNIQUE,
            photo_path TEXT,
            fingerprint_path TEXT
        )"""
        )

    return conn
