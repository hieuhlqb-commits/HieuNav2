#!/usr/bin/env python3
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DB = ROOT / "database" / "hie unav_review.db"
SCHEMA = ROOT / "database" / "schema.sql"

# Normalize filename to avoid accidental duplicate databases.
DB = ROOT / "database" / "hieunav_review.db"

def main():
    DB.parent.mkdir(parents=True, exist_ok=True)

    with sqlite3.connect(DB) as conn:
        conn.execute("PRAGMA foreign_keys = ON")
        conn.executescript(SCHEMA.read_text(encoding="utf-8"))

        tables = conn.execute("""
            SELECT name FROM sqlite_master
            WHERE type = 'table'
            ORDER BY name
        """).fetchall()

    print("HIEUNAV REVIEW DATABASE")
    print("Database:", DB)
    print("Tables:")
    for (name,) in tables:
        print(" -", name)
    print("Initialization successful.")

if __name__ == "__main__":
    main()
