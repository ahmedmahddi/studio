"""Test helpers: a throwaway studio root, the CLI as a subprocess, a tiny project."""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent


class Studio:
    def __init__(self):
        self.root = Path(tempfile.mkdtemp(prefix="studio-test-"))
        (self.root / "projects").mkdir()
        self.env = dict(os.environ, STUDIO_ROOT=str(self.root), STUDIO_TEST_MODE="1",
                        PYTHONPATH=str(REPO), PYTHONUNBUFFERED="1")
        self.env.pop("STUDIO_JOB_ID", None)

    def cleanup(self):
        shutil.rmtree(self.root, ignore_errors=True)

    def cli(self, *args, check=None) -> subprocess.CompletedProcess:
        proc = subprocess.run([sys.executable, "-m", "studio", *args], cwd=self.root, env=self.env,
                              capture_output=True, text=True, timeout=600)
        if check is not None and proc.returncode != check:
            raise AssertionError(f"studio {' '.join(args)} -> {proc.returncode}, expected {check}\n"
                                 f"STDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}")
        return proc

    def py(self, code: str) -> subprocess.CompletedProcess:
        return subprocess.run([sys.executable, "-c", code], cwd=self.root, env=self.env,
                              capture_output=True, text=True, timeout=300)

    def project_dir(self, pid: str) -> Path:
        return self.root / "projects" / pid

    def make_project(self, pid: str, voice: str = "test", preview: str = "test") -> Path:
        self.cli("new", pid, "--title", f"Test {pid}", "--series", "tests", check=0)
        d = self.project_dir(pid)
        img = d / "assets" / "visuals" / "pattern.png"
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "lavfi", "-i", "testsrc2=s=480x270:d=1",
                        "-frames:v", "1", str(img)], check=True)
        sha = hashlib.sha256(img.read_bytes()).hexdigest()
        script = {
            "id": pid, "title": f"Test {pid}", "kind": "long",
            "format": {"width": 320, "height": 180, "fps": 12},
            "voice": {"provider": voice, "preview_provider": preview},
            "transition": {"type": "fade", "duration": 0.4},
            "subtitles": {"burn": True},
            "scenes": [
                {"id": "a", "narration": "Time seems to speed up. Here is why.", "claims": ["c1"],
                 "background": {"type": "image", "src": "assets/visuals/pattern.png", "motion": "zoom_in"},
                 "layers": [{"type": "text", "text": "Chapter one", "style": "kicker"}]},
                {"id": "b", "narration": "A year is a smaller share of a longer life.", "claims": [],
                 "background": {"type": "chart", "chart": {"kind": "bar", "labels": ["10", "50"],
                                                          "values": [10, 2], "unit": "%", "duration": 0.8}}},
                {"id": "c", "narration": "Novelty stretches memory.", "claims": [],
                 "background": {"type": "color", "color": "#203040", "color2": "#405060"},
                 "layers": [{"type": "text", "text": "Novelty", "style": "title", "animate": "slide_up"}]},
            ],
        }
        (d / "script.json").write_text(json.dumps(script, indent=2))
        (d / "sources.json").write_text(json.dumps({
            "sources": [{"id": "s1", "citation": "Example (2020)", "url": "https://example.org/paper"}],
            "claims": [{"id": "c1", "text": "Time seems to speed up", "status": "verified",
                        "evidence": [{"source": "s1", "quote": "time appears to pass faster", "locator": "abstract"}]}],
        }, indent=2))
        (d / "assets.json").write_text(json.dumps({"assets": [{
            "path": "assets/visuals/pattern.png", "type": "image", "source": "generated",
            "license": "Owned (generated in-house)", "commercial_use": True,
            "retrieved_at": "2026-01-01T00:00:00+00:00", "sha256": sha}]}, indent=2))
        return d

    def approve_inputs(self, pid: str):
        for stage in ("script", "sources", "assets"):
            self.cli("approve", pid, stage, "--by", "test", check=0)

    def produce_final(self, pid: str):
        self.approve_inputs(pid)
        self.cli("narrate", pid, check=0)
        self.cli("approve", pid, "narration", "--by", "test", check=0)
        self.cli("render", pid, check=0)
