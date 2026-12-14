"""SQLite registry: series, projects, approvals, renders.

Project *content* lives on disk under projects/<id>/; the database only tracks
state, so several projects can progress independently and in parallel.
"""
from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone

from .util import DB_PATH, StudioError

# Human approval checkpoints, in production order.
STAGES = ["script", "sources", "assets", "narration", "final"]

SCHEMA = """
CREATE TABLE IF NOT EXISTS series (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS projects (
    id TEXT PRIMARY KEY,
    series_id TEXT REFERENCES series(id),
    title TEXT NOT NULL,
    kind TEXT NOT NULL DEFAULT 'long',      -- long | short
    status TEXT NOT NULL DEFAULT 'draft',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS approvals (
    project_id TEXT NOT NULL REFERENCES projects(id),
    stage TEXT NOT NULL,
    approved_by TEXT NOT NULL,
    note TEXT,
    content_hash TEXT,                       -- what exactly was approved
    approved_at TEXT NOT NULL,
    PRIMARY KEY (project_id, stage)
);
CREATE TABLE IF NOT EXISTS renders (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    project_id TEXT NOT NULL REFERENCES projects(id),
    mode TEXT NOT NULL,                      -- preview | final
    status TEXT NOT NULL,                    -- running | ok | failed
    output TEXT,
    duration REAL,
    error TEXT,
    started_at TEXT NOT NULL,
    finished_at TEXT
);
"""


def now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


@contextmanager
def connect():
    conn = sqlite3.connect(DB_PATH, timeout=30)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")      # safe for parallel workers
    conn.execute("PRAGMA foreign_keys=ON")
    conn.executescript(SCHEMA)
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def ensure_series(conn, series_id: str, name: str | None = None) -> None:
    conn.execute("INSERT OR IGNORE INTO series(id, name, created_at) VALUES (?,?,?)",
                 (series_id, name or series_id, now()))


def create_project(conn, pid: str, title: str, series_id: str, kind: str) -> None:
    ensure_series(conn, series_id)
    if conn.execute("SELECT 1 FROM projects WHERE id=?", (pid,)).fetchone():
        raise StudioError(f"Project '{pid}' already exists.")
    conn.execute("INSERT INTO projects(id, series_id, title, kind, created_at, updated_at)"
                 " VALUES (?,?,?,?,?,?)", (pid, series_id, title, kind, now(), now()))


def get_project(conn, pid: str):
    row = conn.execute("SELECT * FROM projects WHERE id=?", (pid,)).fetchone()
    if not row:
        raise StudioError(f"Unknown project '{pid}'. Run: python -m studio list")
    return row


def set_status(conn, pid: str, status: str) -> None:
    conn.execute("UPDATE projects SET status=?, updated_at=? WHERE id=?", (status, now(), pid))


def approve(conn, pid: str, stage: str, by: str, note: str | None, content_hash: str) -> None:
    if stage not in STAGES:
        raise StudioError(f"Unknown stage '{stage}'. Stages: {', '.join(STAGES)}")
    conn.execute("INSERT OR REPLACE INTO approvals VALUES (?,?,?,?,?,?)",
                 (pid, stage, by, note, content_hash, now()))


def revoke(conn, pid: str, stage: str) -> None:
    conn.execute("DELETE FROM approvals WHERE project_id=? AND stage=?", (pid, stage))


def approvals(conn, pid: str) -> dict:
    rows = conn.execute("SELECT * FROM approvals WHERE project_id=?", (pid,)).fetchall()
    return {r["stage"]: dict(r) for r in rows}


def start_render(conn, pid: str, mode: str) -> int:
    cur = conn.execute("INSERT INTO renders(project_id, mode, status, started_at)"
                       " VALUES (?,?,?,?)", (pid, mode, "running", now()))
    return cur.lastrowid


def finish_render(conn, rid: int, status: str, output=None, duration=None, error=None) -> None:
    conn.execute("UPDATE renders SET status=?, output=?, duration=?, error=?, finished_at=?"
                 " WHERE id=?", (status, output, duration, error, now(), rid))
