"""Shared helpers: paths, validation, FFmpeg invocation, hashing, resources."""
from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import time
from pathlib import Path, PurePosixPath, PureWindowsPath

ROOT = Path(os.environ.get("STUDIO_ROOT", Path(__file__).resolve().parent.parent))
PROJECTS_DIR = ROOT / "projects"
DB_PATH = ROOT / "studio.db"
FONTS_DIR = Path(__file__).resolve().parent / "fonts"
USER_AGENT = "doc-studio/0.2 (automated documentary pipeline; python-urllib)"

PROJECT_ID_RE = re.compile(r"^[a-z0-9][a-z0-9-]{0,62}$")
SCENE_ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_-]{0,31}$")


class StudioError(Exception):
    """A user-facing pipeline error (bad input, failed tool)."""


class NoRetryError(StudioError):
    """Retrying cannot help (credit safeguard, rejected credentials). Jobs fail at once (exit 4)."""


class GateError(StudioError):
    """A required human approval is missing or stale. Jobs wait; they don't retry."""


# --------------------------------------------------------------- validation --
def check_project_id(pid: str) -> str:
    if not isinstance(pid, str) or not PROJECT_ID_RE.match(pid):
        raise StudioError(f"Invalid project id {pid!r}: use lowercase letters, digits and '-', max 63.")
    return pid


def check_scene_id(sid: str) -> str:
    if not isinstance(sid, str) or not SCENE_ID_RE.match(sid):
        raise StudioError(f"Invalid scene id {sid!r}: letters, digits, '_' or '-', max 32.")
    return sid


def safe_path(base: Path, rel: str) -> Path:
    """Resolve a project-relative path, refusing absolute paths, drive letters,
    '..' components, and anything (e.g. a symlink) that escapes `base`."""
    if not isinstance(rel, str) or not rel.strip():
        raise StudioError(f"Empty or invalid path {rel!r}")
    if "\0" in rel:
        raise StudioError(f"Invalid path {rel!r}")
    for flavour in (PurePosixPath(rel), PureWindowsPath(rel)):
        if flavour.is_absolute() or flavour.drive or flavour.anchor or ".." in flavour.parts:
            raise StudioError(f"Path {rel!r} must be relative and stay inside the project")
    base_r = base.resolve()
    full = (base_r / rel).resolve()
    if full != base_r and base_r not in full.parents:
        raise StudioError(f"Path {rel!r} escapes the project folder")
    return full


# ------------------------------------------------------------------ ffmpeg --
def ffmpeg_bin() -> str:
    exe = os.environ.get("FFMPEG", "ffmpeg")
    if not shutil.which(exe):
        raise StudioError("FFmpeg not found. Install it and put it on PATH, or set FFMPEG.")
    return exe


def ffprobe_bin() -> str:
    exe = os.environ.get("FFPROBE", "ffprobe")
    if not shutil.which(exe):
        raise StudioError("ffprobe not found. It ships with FFmpeg; put it on PATH or set FFPROBE.")
    return exe


def run_ffmpeg(args: list[str], cwd: Path | None = None, log: Path | None = None,
               stdin_bytes: bytes | None = None) -> None:
    """Run FFmpeg quietly; on failure raise with the tail of stderr."""
    cmd = [ffmpeg_bin(), "-hide_banner", "-loglevel", "error", "-y",
           *(["-nostdin"] if stdin_bytes is None else []), *args]
    proc = subprocess.run(cmd, cwd=cwd, capture_output=True, input=stdin_bytes)
    err = proc.stderr.decode("utf-8", "replace")
    if log is not None:
        with open(log, "a", encoding="utf-8") as fh:
            fh.write("$ " + " ".join(cmd) + "\n" + err + "\n")
    if proc.returncode != 0:
        tail = "\n".join(err.strip().splitlines()[-15:])
        raise StudioError(f"FFmpeg failed (exit {proc.returncode}):\n{tail}")


def probe(path: Path) -> dict:
    cmd = [ffprobe_bin(), "-v", "error", "-print_format", "json",
           "-show_format", "-show_streams", str(path)]
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode != 0:
        raise StudioError(f"ffprobe failed on {path}: {proc.stderr.strip()}")
    return json.loads(proc.stdout)


def media_duration(path: Path) -> float:
    return float(probe(path)["format"]["duration"])


# ------------------------------------------------------------------ hashing --
def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for block in iter(lambda: fh.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def sha1(*parts) -> str:
    """Short content key for caches (not a security boundary)."""
    h = hashlib.sha256()
    for p in parts:
        if isinstance(p, Path):
            h.update(sha256_file(p).encode())
        else:
            h.update(json.dumps(p, sort_keys=True, default=str).encode())
        h.update(b"\0")
    return h.hexdigest()[:16]


def digest(obj) -> str:
    return hashlib.sha256(json.dumps(obj, sort_keys=True).encode()).hexdigest()


def now_iso() -> str:
    from datetime import datetime, timezone
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def read_json(path: Path) -> dict:
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def write_json(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + f".{os.getpid()}.tmp")
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(data, fh, indent=2, ensure_ascii=False)
    os.replace(tmp, path)


# ------------------------------------------------------- processes & locks --
def pid_alive(pid: int) -> bool:
    if pid <= 0:
        return False
    if sys.platform == "win32":
        import ctypes
        k32 = ctypes.windll.kernel32
        handle = k32.OpenProcess(0x1000, False, pid)        # PROCESS_QUERY_LIMITED_INFORMATION
        if not handle:
            return False
        code = ctypes.c_ulong()
        ok = k32.GetExitCodeProcess(handle, ctypes.byref(code))
        k32.CloseHandle(handle)
        return bool(ok) and code.value == 259                 # STILL_ACTIVE
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    return True


class FileLock:
    """Exclusive lock file holding {pid, host, time}. A lock whose process is
    dead (same host) or older than `max_age` seconds is treated as stale and
    taken over, so a crashed render never blocks a project forever."""

    def __init__(self, path: Path, max_age: float = 6 * 3600):
        self.path, self.max_age = path, max_age

    def _stale(self) -> str | None:
        try:
            info = json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return "unreadable lock"
        if info.get("host") == socket.gethostname() and not pid_alive(int(info.get("pid", -1))):
            return f"process {info.get('pid')} is no longer running"
        if time.time() - float(info.get("time", 0)) > self.max_age:
            return "lock older than max age"
        return None

    def acquire(self) -> "FileLock":
        self.path.parent.mkdir(parents=True, exist_ok=True)
        payload = json.dumps({"pid": os.getpid(), "host": socket.gethostname(), "time": time.time()})
        for _ in range(2):
            try:
                fd = os.open(self.path, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
                os.write(fd, payload.encode())
                os.close(fd)
                return self
            except FileExistsError:
                reason = self._stale()
                if not reason:
                    raise StudioError(f"Locked by a running process: {self.path}")
                print(f"  recovering stale lock ({reason})")
                self.path.unlink(missing_ok=True)
        raise StudioError(f"Could not acquire {self.path}")

    def release(self) -> None:
        self.path.unlink(missing_ok=True)

    def __enter__(self):
        return self.acquire()

    def __exit__(self, *exc):
        self.release()


# ---------------------------------------------------------------- resources --
def free_disk_gb(path: Path) -> float:
    path.mkdir(parents=True, exist_ok=True)
    return shutil.disk_usage(path).free / 1e9


def cpu_percent(interval: float = 0.5) -> float:
    """System-wide CPU busy % sampled over `interval` (Linux /proc, Windows
    GetSystemTimes, else load average)."""
    if sys.platform == "win32":
        import ctypes
        from ctypes import wintypes

        def times():
            idle, kern, user = wintypes.FILETIME(), wintypes.FILETIME(), wintypes.FILETIME()
            ctypes.windll.kernel32.GetSystemTimes(ctypes.byref(idle), ctypes.byref(kern), ctypes.byref(user))
            v = lambda ft: (ft.dwHighDateTime << 32) | ft.dwLowDateTime  # noqa: E731
            return v(idle), v(kern) + v(user)                 # kernel time includes idle
        i1, t1 = times(); time.sleep(interval); i2, t2 = times()
        return 100.0 * (1 - (i2 - i1) / max(t2 - t1, 1))
    if os.path.exists("/proc/stat"):
        def times():
            vals = [int(x) for x in open("/proc/stat").readline().split()[1:]]
            return vals[3] + vals[4], sum(vals)
        i1, t1 = times(); time.sleep(interval); i2, t2 = times()
        return 100.0 * (1 - (i2 - i1) / max(t2 - t1, 1))
    return min(100.0, 100.0 * os.getloadavg()[0] / (os.cpu_count() or 1))


def font_path(name: str = "Inter-SemiBold.otf") -> Path:
    p = FONTS_DIR / name
    if not p.exists():
        raise StudioError(f"Bundled font missing: {p}")
    return p
