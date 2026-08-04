"""Database layer for the Task Tracker API.

Responsibilities:
  * Own the connection factory (SQLite 3 with foreign keys enforced).
  * Provide a tiny, file-based migration runner.
  * Expose helper functions used by the REST API (backend/api.py).

Layout:
  backend/db.py                this module
  backend/migrations/*.sql     ordered migration scripts (001_initial.sql, ...)
  backend/task_tracker.db      the SQLite database file (created automatically)

Usage:
    from db import get_connection, run_migrations

    run_migrations()                 # apply any pending migrations
    con = get_connection()           # ready-to-use sqlite3.Connection
"""

from __future__ import annotations

import sqlite3
from pathlib import Path

# backend/task_tracker.db ¡ª next to this module.
BACKEND_DIR = Path(__file__).resolve().parent
DB_PATH = BACKEND_DIR / "task_tracker.db"
MIGRATIONS_DIR = BACKEND_DIR / "migrations"

# The migration tracking table is created by the runner itself (not by a
# migration file) so that every run is able to record what it applied.
MIGRATIONS_TABLE = """
CREATE TABLE IF NOT EXISTS schema_migrations (
    filename   TEXT PRIMARY KEY,
    applied_at TEXT NOT NULL DEFAULT (datetime('now'))
);
"""


def get_connection(db_path: str | Path = DB_PATH) -> sqlite3.Connection:
    """Return a sqlite3.Connection with sensible defaults.

    Foreign keys are enforced per-connection and rows are returned as
    sqlite3.Row objects (accessible by column name).
    """
    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def applied_migrations(conn: sqlite3.Connection) -> set[str]:
    """Return the set of migration filenames already applied."""
    conn.executescript(MIGRATIONS_TABLE)
    rows = conn.execute("SELECT filename FROM schema_migrations").fetchall()
    return {row["filename"] for row in rows}


def run_migrations(
    conn: sqlite3.Connection | None = None,
    migrations_dir: str | Path = MIGRATIONS_DIR,
) -> list[str]:
    """Apply any pending migration files, in filename order.

    Each *.sql file in ``migrations_dir`` is executed inside a transaction
    and recorded in ``schema_migrations``. Returns the list of filenames
    that were applied in this call.
    """
    conn = conn or get_connection()
    migrations_dir = Path(migrations_dir)

    done = applied_migrations(conn)
    applied: list[str] = []

    files = sorted(migrations_dir.glob("*.sql"))
    if not files:
        raise FileNotFoundError(
            f"No migration files found in {migrations_dir}"
        )

    for path in files:
        if path.name in done:
            continue
        script = path.read_text(encoding="utf-8")
        with conn:  # transactional: commit on success, rollback on error
            conn.executescript(script)
            conn.execute(
                "INSERT INTO schema_migrations (filename) VALUES (?)",
                (path.name,),
            )
        applied.append(path.name)

    return applied


def init_db(db_path: str | Path = DB_PATH) -> list[str]:
    """Create/open the database and apply all pending migrations.

    Safe to call multiple times (idempotent). Returns the migrations
    applied during this call.
    """
    conn = get_connection(db_path)
    try:
        return run_migrations(conn)
    finally:
        conn.close()


if __name__ == "__main__":  # pragma: no cover - convenience CLI
    applied = init_db()
    if applied:
        print(f"Applied migrations: {', '.join(applied)}")
    else:
        print("Database already up to date.")
    print(f"Database file: {DB_PATH}")
