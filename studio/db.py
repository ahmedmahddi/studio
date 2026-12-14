"""SQLite registry: series, projects, approvals, renders, jobs.

Project *content* lives on disk under projects/<id>/; the database tracks
state only. WAL mode + short transactions let several worker processes share it.
"""
from __future__ import annotations

import sqlite3
from contextlib import contextmanager

from .util import DB_PATH, StudioError, check_project_id, now_iso

STAGES = ["script", "sources", "assets", "narration", "final"]

SCHEMA = """
CREATE TABLE IF NOT EXISTS series (
    id TEXT PRIMARY KEY, name TEXT NOT NULL, created_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS projects (
    id TEXT PRIMARY KEY, series_id TEXT REFERENCES series(id), title TEXT NOT NULL,
    kind TEXT NOT NULL DEFAULT 'long', status TEXT NOT NULL DEFAULT 'draft',
    created_at TEXT NOT NULL, updated_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS approvals (
    project_id TEXT NOT NULL REFERENCES projects(id), stage TEXT NOT NULL,
    approved_by TEXT NOT NULL, note TEXT, content_hash TEXT, approved_at TEXT NOT NULL,
    PRIMARY KEY (project_id, stage));
CREATE TABLE IF NOT EXISTS renders (
    id INTEGER PRIMARY KEY AUTOINCREMENT, project_id TEXT NOT NULL REFERENCES projects(id),
    mode TEXT NOT NULL, status TEXT NOT NULL, output TEXT, duration REAL, error TEXT,
    pid INTEGER, started_at TEXT NOT NULL, finished_at TEXT);
CREATE TABLE IF NOT EXISTS jobs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    project_id TEXT NOT NULL REFERENCES projects(id),
    kind TEXT NOT NULL,                 -- acquire | narrate | render | qc | ...
    args TEXT NOT NULL DEFAULT '[]',    -- JSON list of extra CLI args
    status TEXT NOT NULL DEFAULT 'queued',  -- queued|running|done|failed|waiting|cancelled
    depends_on TEXT NOT NULL DEFAULT '[]',  -- JSON list of job ids
    heavy INTEGER NOT NULL DEFAULT 0,   -- CPU-heavy (renders) -> resource-gated
    attempts INTEGER NOT NULL DEFAULT 0,
    max_attempts INTEGER NOT NULL DEFAULT 3,
    backoff_s REAL NOT NULL DEFAULT 30,
    next_run_at TEXT NOT NULL,
    lease_owner TEXT, lease_expires_at TEXT, pid INTEGER,
    checkpoint TEXT, error TEXT, log TEXT,
    created_at TEXT NOT NULL, updated_at TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS jobs_status ON jobs(status, next_run_at);
CREATE TABLE IF NOT EXISTS usage (            -- metered free-credit consumption (see credits.py)
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    at TEXT NOT NULL, day TEXT NOT NULL, provider TEXT NOT NULL, kind TEXT NOT NULL, model TEXT,
    project_id TEXT NOT NULL, units REAL NOT NULL, usd REAL NOT NULL DEFAULT 0,
    neurons REAL NOT NULL DEFAULT 0, note TEXT);
CREATE INDEX IF NOT EXISTS usage_provider ON usage(provider, day);
CREATE TABLE IF NOT EXISTS credit_halts (provider TEXT PRIMARY KEY, reason TEXT NOT NULL, at TEXT NOT NULL);
"""


def now() -> str:
    return now_iso()


@contextmanager
def connect():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH, timeout=30, isolation_level=None)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    conn.execute("PRAGMA busy_timeout=30000")
    conn.executescript(SCHEMA)
    _migrate(conn)
    conn.execute("BEGIN")
    try:
        yield conn
        conn.execute("COMMIT")
    except BaseException:
        conn.execute("ROLLBACK")
        raise
    finally:
        conn.close()


def _migrate(conn) -> None:
    cols = {r["name"] for r in conn.execute("PRAGMA table_info(renders)")}
    if "pid" not in cols:
        conn.execute("ALTER TABLE renders ADD COLUMN pid INTEGER")


def ensure_series(conn, series_id: str, name: str | None = None) -> None:
    conn.execute("INSERT OR IGNORE INTO series(id, name, created_at) VALUES (?,?,?)",
                 (series_id, name or series_id, now()))


def create_project(conn, pid: str, title: str, series_id: str, kind: str) -> None:
    check_project_id(pid)
    ensure_series(conn, series_id)
    if conn.execute("SELECT 1 FROM projects WHERE id=?", (pid,)).fetchone():
        raise StudioError(f"Project '{pid}' already exists.")
    conn.execute("INSERT INTO projects(id, series_id, title, kind, created_at, updated_at) VALUES (?,?,?,?,?,?)",
                 (pid, series_id, title, kind, now(), now()))


def get_project(conn, pid: str):
    row = conn.execute("SELECT * FROM projects WHERE id=?", (check_project_id(pid),)).fetchone()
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


def start_render(conn, pid: str, mode: str, process_id: int) -> int:
    cur = conn.execute("INSERT INTO renders(project_id, mode, status, pid, started_at) VALUES (?,?,?,?,?)",
                       (pid, mode, "running", process_id, now()))
    return cur.lastrowid


def finish_render(conn, rid: int, status: str, output=None, duration=None, error=None) -> None:
    conn.execute("UPDATE renders SET status=?, output=?, duration=?, error=?, finished_at=? WHERE id=?",
                 (status, output, duration, error, now(), rid))


def recover_renders(conn) -> int:
    """Mark renders whose process died (crash, power loss) as failed."""
    from .util import pid_alive
    n = 0
    for r in conn.execute("SELECT id, pid FROM renders WHERE status='running'").fetchall():
        if not r["pid"] or not pid_alive(r["pid"]):
            finish_render(conn, r["id"], "failed", error="interrupted (process no longer running)")
            n += 1
    return n
