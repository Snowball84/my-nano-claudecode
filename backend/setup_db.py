#!/usr/bin/env python3
"""Initialize the Task Tracker database.

Creates backend/task_tracker.db (if missing) and applies all pending
migrations from backend/migrations/.

Usage:
    python setup_db.py            # create/upgrade the database
    python setup_db.py --reset    # drop and recreate the database
"""

from __future__ import annotations

import argparse
import os
import sqlite3
import sys

import db


def reset(db_path=db.DB_PATH):
    """Drop the existing database file so it can be rebuilt from scratch."""
    if db_path.exists():
        db_path.unlink()
        print(f"Removed existing database: {db_path}")
    else:
        print(f"No existing database at {db_path}.")


def main() -> int:
    parser = argparse.ArgumentParser(description="Setup the Task Tracker database")
    parser.add_argument(
        "--reset",
        action="store_true",
        help="drop the existing database file before running migrations",
    )
    args = parser.parse_args()

    if args.reset:
        reset()

    try:
        applied = db.init_db()
    except sqlite3.Error as exc:
        print(f"Database setup failed: {exc}", file=sys.stderr)
        return 1

    if applied:
        print(f"Applied migrations: {', '.join(applied)}")
    else:
        print("Database already up to date.")

    # Show a quick sanity summary of the resulting schema.
    conn = db.get_connection()
    try:
        tables = [r["name"] for r in conn.execute(
            "SELECT name FROM sqlite_master "
            "WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name"
        )]
        print(f"Tables: {', '.join(tables)}")
    finally:
        conn.close()

    print(f"Database file: {db.DB_PATH}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
