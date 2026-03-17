content = '''import os
import sqlite3

import mysql.connector


def is_mysql_enabled() -> bool:
    """Return True when MySQL environment variables are fully configured."""

    return bool(
        os.environ.get('MYSQL_HOST')
        and os.environ.get('MYSQL_USER')
        and os.environ.get('MYSQL_PASSWORD')
        and os.environ.get('MYSQL_DATABASE')
    )


def format_query(query: str) -> str:
    """Convert MySQL %s placeholders to sqlite3 ? placeholders when needed."""

    if is_mysql_enabled():
        return query

    return query.replace('%s', '?')


def get_connection():
    """Return a database connection.

    Uses MySQL if all required env vars are set (for Render). Otherwise falls back
    to a local sqlite database file, so the app can run without an external DB.
    """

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
        )

    # Fallback to sqlite
    db_path = os.path.join(os.path.dirname(__file__), 'aadhaar.db')
    conn = sqlite3.connect(db_path, check_same_thread=False)
    conn.row_factory = sqlite3.Row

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
'''

with open('db_config.py', 'w', encoding='utf-8') as f:
    f.write(content)
