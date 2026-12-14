"""Persistent SQLite job queue + worker.

* Jobs run as separate `python -m studio <kind> <project> ...` processes, so a
  crash in one cannot take down the worker or other projects.
* Dependencies: a job runs only after every job in depends_on is 'done'; if a
  dependency fails or is cancelled, dependants are cancelled.
* Per-project serialisation: at most one running job per project; different
  projects run in parallel up to --concurrency.
* Heavy jobs (renders) are resource-gated: at most --max-heavy at once, and only
  while CPU busy % < --max-cpu and free disk >= --min-free-gb.
* Retries: exit code 1 (error) retries with exponential backoff up to
  max_attempts; exit 2 (QC failed) fails at once; exit 3 (approval missing)
  parks the job as 'waiting' and re-checks later without using an attempt.
* Leases + heartbeats: a job whose worker died is detected by its expired lease
  (or dead pid) and re-queued without penalty. Work already done is reused via
  content-hash caches (narration per scene, scene clips, downloaded assets).
"""
from __future__ import annotations

import json
import os
import socket
import subprocess
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

from . import db
from .util import PROJECTS_DIR, ROOT, cpu_percent, free_disk_gb, pid_alive

HEAVY_KINDS = {"render"}
LEASE_S = 120
WAIT_RECHECK_S = 60
EXIT_QC_FAILED, EXIT_GATE, EXIT_NO_RETRY = 2, 3, 4


def _ts(dt: datetime) -> str:
    return dt.isoformat(timespec="seconds")


def _now() -> datetime:
    return datetime.now(timezone.utc)


def enqueue(conn, project_id: str, kind: str, args: list[str] | None = None,
            depends_on: list[int] | None = None, max_attempts: int = 3, backoff_s: float = 30) -> int:
    db.get_project(conn, project_id)
    cur = conn.execute(
        "INSERT INTO jobs(project_id, kind, args, depends_on, heavy, max_attempts, backoff_s, next_run_at,"
        " created_at, updated_at) VALUES (?,?,?,?,?,?,?,?,?,?)",
        (project_id, kind, json.dumps(args or []), json.dumps(depends_on or []), int(kind in HEAVY_KINDS),
         max_attempts, backoff_s, _ts(_now()), db.now(), db.now()))
    return cur.lastrowid


def enqueue_pipeline(conn, project_id: str, voice: str = "production") -> list[int]:
    """acquire -> narrate -> render -> qc. Approvals gate narrate/render; jobs
    wait at a gate until the executive producer approves."""
    a = enqueue(conn, project_id, "acquire")
    n = enqueue(conn, project_id, "narrate", ["--preview-voice"] if voice == "preview" else [], [a])
    r = enqueue(conn, project_id, "render", ["--draft"] if voice == "preview" else [], [n])
    q = enqueue(conn, project_id, "qc", ["--draft"] if voice == "preview" else [], [r], max_attempts=1)
    return [a, n, r, q]


def checkpoint(note: str) -> None:
    """Called from inside a job process to record progress (visible in `jobs`)."""
    jid = os.environ.get("STUDIO_JOB_ID")
    if not jid:
        return
    with db.connect() as conn:
        conn.execute("UPDATE jobs SET checkpoint=?, updated_at=? WHERE id=?", (note, db.now(), int(jid)))


def recover(conn, owner_prefix: str | None = None, skip_owner: str | None = None) -> int:
    """Re-queue running jobs whose lease expired or whose process is gone.
    `owner_prefix` forces re-queue of that worker's jobs (clean shutdown);
    `skip_owner` leaves the calling worker's own live jobs alone."""
    n = 0
    host = socket.gethostname()
    for j in conn.execute("SELECT * FROM jobs WHERE status='running'").fetchall():
        if skip_owner and j["lease_owner"] == skip_owner:
            continue
        expired = j["lease_expires_at"] is None or j["lease_expires_at"] < _ts(_now())
        dead = (j["lease_owner"] or "").startswith(host + ":") and j["pid"] and not pid_alive(j["pid"])
        mine = owner_prefix and (j["lease_owner"] or "").startswith(owner_prefix)
        if expired or dead or mine:
            conn.execute("UPDATE jobs SET status='queued', attempts=MAX(attempts-1,0), lease_owner=NULL,"
                         " lease_expires_at=NULL, pid=NULL, error=?, next_run_at=?, updated_at=? WHERE id=?",
                         ("interrupted; re-queued", _ts(_now()), db.now(), j["id"]))
            n += 1
    n += db.recover_renders(conn)
    return n


def _deps_state(conn, job) -> str:
    deps = json.loads(job["depends_on"])
    if not deps:
        return "ready"
    rows = conn.execute(f"SELECT status FROM jobs WHERE id IN ({','.join('?' * len(deps))})", deps).fetchall()
    states = {r["status"] for r in rows}
    if len(rows) < len(deps) or states & {"failed", "cancelled"}:
        return "broken"
    return "ready" if states == {"done"} else "pending"


class Worker:
    def __init__(self, concurrency: int = 2, max_heavy: int = 1, max_cpu: float = 85.0,
                 min_free_gb: float = 5.0, poll: float = 2.0, verbose: bool = True):
        self.concurrency, self.max_heavy = concurrency, max_heavy
        self.max_cpu, self.min_free_gb, self.poll = max_cpu, min_free_gb, poll
        self.owner = f"{socket.gethostname()}:{os.getpid()}"
        self.running: dict[int, tuple[subprocess.Popen, object]] = {}
        self.verbose = verbose

    def log(self, msg: str) -> None:
        if self.verbose:
            print(f"[worker {time.strftime('%H:%M:%S')}] {msg}", flush=True)

    def resources_ok(self) -> tuple[bool, str]:
        disk = free_disk_gb(PROJECTS_DIR)
        if disk < self.min_free_gb:
            return False, f"free disk {disk:.1f} GB < {self.min_free_gb} GB"
        cpu = cpu_percent(0.5)
        if cpu > self.max_cpu:
            return False, f"CPU {cpu:.0f}% > {self.max_cpu:.0f}%"
        return True, f"CPU {cpu:.0f}%, disk {disk:.0f} GB free"

    def _claim(self, conn):
        busy_projects = {r["project_id"] for r in
                         conn.execute("SELECT project_id FROM jobs WHERE status='running'").fetchall()}
        heavy_running = conn.execute("SELECT COUNT(*) FROM jobs WHERE status='running' AND heavy=1").fetchone()[0]
        rows = conn.execute("SELECT * FROM jobs WHERE status IN ('queued','waiting') AND next_run_at<=?"
                            " ORDER BY id", (_ts(_now()),)).fetchall()
        res_checked, res = False, (True, "")
        for j in rows:
            state = _deps_state(conn, j)
            if state == "broken":
                conn.execute("UPDATE jobs SET status='cancelled', error='a dependency failed', updated_at=?"
                             " WHERE id=?", (db.now(), j["id"]))
                continue
            if state != "ready" or j["project_id"] in busy_projects:
                continue
            if j["heavy"]:
                if heavy_running >= self.max_heavy:
                    continue
                if not res_checked:
                    res, res_checked = self.resources_ok(), True
                if not res[0]:
                    self.log(f"holding heavy job #{j['id']}: {res[1]}")
                    continue
            cur = conn.execute(
                "UPDATE jobs SET status='running', attempts=attempts+1, lease_owner=?, lease_expires_at=?,"
                " updated_at=? WHERE id=? AND status IN ('queued','waiting')",
                (self.owner, _ts(_now() + timedelta(seconds=LEASE_S)), db.now(), j["id"]))
            if cur.rowcount == 1:
                return conn.execute("SELECT * FROM jobs WHERE id=?", (j["id"],)).fetchone()
        return None

    def _start(self, job) -> None:
        logdir = PROJECTS_DIR / job["project_id"] / "build" / "jobs"
        logdir.mkdir(parents=True, exist_ok=True)
        logf = open(logdir / f"job{job['id']}_{job['kind']}.log", "a", encoding="utf-8")
        cmd = [sys.executable, "-m", "studio", job["kind"], job["project_id"], *json.loads(job["args"])]
        env = dict(os.environ, STUDIO_JOB_ID=str(job["id"]), PYTHONUNBUFFERED="1")
        proc = subprocess.Popen(cmd, cwd=ROOT, stdout=logf, stderr=subprocess.STDOUT, env=env)
        with db.connect() as conn:
            conn.execute("UPDATE jobs SET pid=?, log=? WHERE id=?", (proc.pid, logf.name, job["id"]))
        self.running[job["id"]] = (proc, logf)
        self.log(f"started #{job['id']} {job['kind']} {job['project_id']} (attempt {job['attempts']})")

    def _finish(self, jid: int, code: int) -> None:
        proc, logf = self.running.pop(jid)
        logf.close()
        tail = ""
        try:
            tail = Path(logf.name).read_text(encoding="utf-8", errors="replace").strip().splitlines()[-1][:300]
        except (OSError, IndexError):
            pass
        with db.connect() as conn:
            j = conn.execute("SELECT * FROM jobs WHERE id=?", (jid,)).fetchone()
            base = "lease_owner=NULL, lease_expires_at=NULL, pid=NULL, updated_at=?"
            if code == 0:
                conn.execute(f"UPDATE jobs SET status='done', error=NULL, {base} WHERE id=?", (db.now(), jid))
                self.log(f"done #{jid} {j['kind']} {j['project_id']}")
            elif code == EXIT_GATE:
                conn.execute(f"UPDATE jobs SET status='waiting', attempts=MAX(attempts-1,0), error=?, next_run_at=?,"
                             f" {base} WHERE id=?", (tail, _ts(_now() + timedelta(seconds=WAIT_RECHECK_S)),
                                                     db.now(), jid))
                self.log(f"waiting #{jid}: needs approval ({tail})")
            elif code in (EXIT_QC_FAILED, EXIT_NO_RETRY) or j["attempts"] >= j["max_attempts"]:
                conn.execute(f"UPDATE jobs SET status='failed', error=?, {base} WHERE id=?", (tail, db.now(), jid))
                self.log(f"FAILED #{jid} {j['kind']} {j['project_id']}: {tail}")
            else:
                delay = j["backoff_s"] * 2 ** (j["attempts"] - 1)
                conn.execute(f"UPDATE jobs SET status='queued', error=?, next_run_at=?, {base} WHERE id=?",
                             (tail, _ts(_now() + timedelta(seconds=delay)), db.now(), jid))
                self.log(f"retry #{jid} in {delay:.0f}s (attempt {j['attempts']}/{j['max_attempts']}): {tail}")

    def _heartbeat(self) -> None:
        if not self.running:
            return
        with db.connect() as conn:
            for jid in self.running:
                conn.execute("UPDATE jobs SET lease_expires_at=? WHERE id=? AND lease_owner=?",
                             (_ts(_now() + timedelta(seconds=LEASE_S)), jid, self.owner))

    def _idle(self) -> bool:
        """Idle = nothing can progress without a human: no running job, and every
        queued job is (transitively) blocked behind a job waiting for approval."""
        with db.connect() as conn:
            jobs = {r["id"]: r for r in conn.execute("SELECT * FROM jobs").fetchall()}
        memo: dict[int, bool] = {}

        def live(jid: int) -> bool:
            if jid in memo:
                return memo[jid]
            memo[jid] = False
            j = jobs.get(jid)
            if j is None or j["status"] in ("done", "failed", "cancelled", "waiting"):
                return False
            if j["status"] == "running":
                memo[jid] = True
                return True
            deps = [jobs.get(d) for d in json.loads(j["depends_on"])]
            unfinished = [d for d in deps if d is None or d["status"] != "done"]
            memo[jid] = all(d is not None and live(d["id"]) for d in unfinished)
            return memo[jid]
        return not any(live(jid) for jid in jobs)

    def run(self, until_idle: bool = False, max_seconds: float | None = None) -> None:
        with db.connect() as conn:
            n = recover(conn)
        if n:
            self.log(f"recovered {n} interrupted job(s)/render(s)")
        started = time.monotonic()
        try:
            while True:
                for jid, (proc, _) in list(self.running.items()):
                    code = proc.poll()
                    if code is not None:
                        self._finish(jid, code)
                self._heartbeat()
                while len(self.running) < self.concurrency:
                    with db.connect() as conn:
                        recover(conn, skip_owner=self.owner)
                        job = self._claim(conn)
                    if not job:
                        break
                    self._start(job)
                if until_idle and not self.running and self._idle():
                    self.log("queue idle (only waiting/finished jobs left); exiting")
                    return
                if max_seconds and time.monotonic() - started > max_seconds:
                    self.log("time limit reached; exiting")
                    return
                time.sleep(self.poll)
        except KeyboardInterrupt:
            self.log("stopping: terminating running jobs and re-queuing them")
        finally:
            for jid, (proc, logf) in list(self.running.items()):
                proc.terminate()
                try:
                    proc.wait(timeout=20)
                except subprocess.TimeoutExpired:
                    proc.kill()
                logf.close()
            if self.running:
                with db.connect() as conn:
                    recover(conn, owner_prefix=self.owner)
