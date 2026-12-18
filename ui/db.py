"""Access to the two databases the application uses.

reference: db/orange_micro.db - generated from data/*.csv by db/build_db.py.
           Read only here. If it is missing (a fresh clone, or a hosting
           platform that does not keep the file) it is built on first use,
           because the CSV files are the source of truth and the database is
           only their compiled form.

work:      work/orange_work.db - what happened at the bench. Written here.
"""

from __future__ import annotations

import os
import sqlite3
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REF_DB = os.path.join(ROOT, "db", "orange_micro.db")
WORK_DIR = os.path.join(ROOT, "work")
WORK_DB = os.path.join(WORK_DIR, "orange_work.db")
WORK_SCHEMA = os.path.join(ROOT, "db", "work_schema.sql")


def ensure_reference() -> str:
    if not os.path.exists(REF_DB):
        subprocess.run([sys.executable, os.path.join(ROOT, "db", "build_db.py")],
                       cwd=ROOT, check=True, capture_output=True)
    return REF_DB


def reference() -> sqlite3.Connection:
    con = sqlite3.connect(ensure_reference(), check_same_thread=False)
    con.row_factory = sqlite3.Row
    return con


def work() -> sqlite3.Connection:
    os.makedirs(WORK_DIR, exist_ok=True)
    con = sqlite3.connect(WORK_DB, check_same_thread=False)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys = ON")
    with open(WORK_SCHEMA, encoding="utf-8") as fh:
        con.executescript(fh.read())
    _migrate(con)
    con.commit()
    return con


# Columns added after a bench database was already in use. CREATE TABLE IF NOT
# EXISTS does not add them, and a bench database holds patient records, so it is
# migrated rather than rebuilt.
ADDED_COLUMNS = {
    "work_plate": [("lot_number", "TEXT NOT NULL DEFAULT ''"),
                   ("lot_expiry", "TEXT NOT NULL DEFAULT ''")],
    "work_ast": [("lot_number", "TEXT NOT NULL DEFAULT ''"),
                 ("superseded_at", "TEXT NOT NULL DEFAULT ''"),
                 ("superseded_by", "TEXT NOT NULL DEFAULT ''")],
    "work_id_step": [("withdrawn_at", "TEXT NOT NULL DEFAULT ''"),
                     ("withdrawn_by", "TEXT NOT NULL DEFAULT ''"),
                     ("withdrawn_why", "TEXT NOT NULL DEFAULT ''")],
    "work_report": [("generated_body", "TEXT NOT NULL DEFAULT ''")],
}


def _migrate(con) -> None:
    for table, columns in ADDED_COLUMNS.items():
        have = {r[1] for r in con.execute(f"PRAGMA table_info({table})")}
        for name, decl in columns:
            if name not in have:
                con.execute(f"ALTER TABLE {table} ADD COLUMN {name} {decl}")


def rows(con, sql, params=()) -> list:
    return [dict(r) for r in con.execute(sql, params)]


def one(con, sql, params=()):
    r = con.execute(sql, params).fetchone()
    return dict(r) if r else None


def scalar(con, sql, params=()):
    r = con.execute(sql, params).fetchone()
    return r[0] if r else None
