"""Shared helpers: paths, FFmpeg invocation, hashing."""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
from pathlib import Path

ROOT = Path(os.environ.get("STUDIO_ROOT", Path(__file__).resolve().parent.parent))
PROJECTS_DIR = ROOT / "projects"
DB_PATH = ROOT / "studio.db"


class StudioError(Exception):
    """A user-facing pipeline error (bad input, missing approval, failed tool)."""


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


def run_ffmpeg(args: list[str], cwd: Path | None = None, log: Path | None = None) -> None:
    """Run FFmpeg quietly; on failure raise with the tail of stderr."""
    cmd = [ffmpeg_bin(), "-hide_banner", "-loglevel", "error", "-y", *args]
    proc = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)
    if log is not None:
        with open(log, "a", encoding="utf-8") as fh:
            fh.write("$ " + " ".join(cmd) + "\n" + proc.stderr + "\n")
    if proc.returncode != 0:
        tail = "\n".join(proc.stderr.strip().splitlines()[-15:])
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


def sha1(*parts) -> str:
    h = hashlib.sha1()
    for p in parts:
        if isinstance(p, Path):
            h.update(p.read_bytes())
        else:
            h.update(json.dumps(p, sort_keys=True).encode())
        h.update(b"\0")
    return h.hexdigest()[:16]


def read_json(path: Path) -> dict:
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def write_json(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(data, fh, indent=2, ensure_ascii=False)
    os.replace(tmp, path)
