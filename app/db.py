"""Very small SQLite layer that keeps a record of every generated document."""

import sqlite3
from datetime import datetime
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent.parent / "documents.db"


def get_connection(db_path=None):
    conn = sqlite3.connect(db_path or DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def _column_exists(conn, table, column):
    """Check if a column exists in a table."""
    cursor = conn.execute(f"PRAGMA table_info({table})")
    return any(row[1] == column for row in cursor.fetchall())


def init_db(db_path=None):
    conn = get_connection(db_path)
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS documents (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            applicant_name TEXT NOT NULL,
            file_path TEXT NOT NULL,
            total_amount REAL NOT NULL,
            created_at TEXT NOT NULL,
            application_date TEXT
        )
        """
    )
    if not _column_exists(conn, "documents", "application_date"):
        conn.execute("ALTER TABLE documents ADD COLUMN application_date TEXT")
        conn.execute(
            "UPDATE documents SET application_date = SUBSTR(created_at, 1, 10) "
            "WHERE application_date IS NULL"
        )
    conn.commit()
    conn.close()


def save_document(applicant_name, file_path, total_amount, application_date=None, db_path=None):
    """Insert a record and return its new id."""
    conn = get_connection(db_path)
    cur = conn.execute(
        "INSERT INTO documents (applicant_name, file_path, total_amount, created_at, application_date) "
        "VALUES (?, ?, ?, ?, ?)",
        (applicant_name, file_path, total_amount, datetime.now().isoformat(), application_date),
    )
    conn.commit()
    new_id = cur.lastrowid
    conn.close()
    return new_id


def list_documents(db_path=None):
    """Return all document records, newest first."""
    conn = get_connection(db_path)
    rows = conn.execute("SELECT * FROM documents ORDER BY id DESC").fetchall()
    conn.close()
    return [dict(r) for r in rows]


def search_documents(name, db_path=None):
    """Return records whose applicant name contains `name` (case-insensitive)."""
    conn = get_connection(db_path)
    rows = conn.execute(
        "SELECT * FROM documents WHERE applicant_name LIKE ? ORDER BY id DESC",
        (f"%{name}%",),
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_document(doc_id, db_path=None):
    conn = get_connection(db_path)
    row = conn.execute("SELECT * FROM documents WHERE id = ?", (doc_id,)).fetchone()
    conn.close()
    return dict(row) if row else None


def monthly_report(year, db_path=None):
    """Return monthly document count and total amount for a given year, using SQL aggregation."""
    conn = get_connection(db_path)
    rows = conn.execute(
        """
        SELECT
            SUBSTR(application_date, 1, 7) AS month,
            COUNT(*) AS count,
            ROUND(SUM(total_amount), 2) AS total_amount
        FROM documents
        WHERE SUBSTR(application_date, 1, 4) = ?
        GROUP BY SUBSTR(application_date, 1, 7)
        ORDER BY month
        """,
        (str(year),),
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]
