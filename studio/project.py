"""Project folder layout, script loading/validation and licence checks.

projects/<id>/
  script.json        structured documentary script (scenes, narration, visuals)
  sources.json       research sources + fact-check notes for each claim
  assets.json        licence register for every visual / music file used
  assets/visuals/    images
  assets/music/      music beds
  narration/         generated or recorded narration, one WAV per scene
  build/             intermediate, cacheable render files (safe to delete)
  output/            finished MP4, SRT, QC report, render metadata
"""
from __future__ import annotations

from pathlib import Path

from .util import PROJECTS_DIR, StudioError, read_json, sha1, write_json

SUBDIRS = ["assets/visuals", "assets/music", "narration", "build", "output"]
MOTIONS = {"zoom_in", "zoom_out", "pan_left", "pan_right", "static"}
TRANSITIONS = {"fade", "fadeblack", "dissolve", "wipeleft", "slideleft", "smoothleft",
               "circleopen", "radial", "cut"}

FORMATS = {
    "long": {"width": 1920, "height": 1080, "fps": 30},
    "short": {"width": 1080, "height": 1920, "fps": 30},
}


class Project:
    def __init__(self, pid: str):
        self.id = pid
        self.dir = PROJECTS_DIR / pid

    # -- paths ---------------------------------------------------------------
    @property
    def script_path(self) -> Path: return self.dir / "script.json"
    @property
    def sources_path(self) -> Path: return self.dir / "sources.json"
    @property
    def assets_path(self) -> Path: return self.dir / "assets.json"
    @property
    def narration_dir(self) -> Path: return self.dir / "narration"
    @property
    def build_dir(self) -> Path: return self.dir / "build"
    @property
    def output_dir(self) -> Path: return self.dir / "output"

    def exists(self) -> bool:
        return self.script_path.exists()

    def scaffold(self, title: str, kind: str) -> None:
        for d in SUBDIRS:
            (self.dir / d).mkdir(parents=True, exist_ok=True)
        if not self.script_path.exists():
            write_json(self.script_path, {
                "id": self.id, "title": title, "kind": kind,
                "format": FORMATS[kind],
                "voice": {"provider": "flite", "voice": "slt", "tempo": 0.92},
                "music": None,
                "transition": {"type": "fade", "duration": 0.7},
                "subtitles": {"burn": True},
                "scenes": [{"id": "s01", "visual": "assets/visuals/s01.png",
                            "narration": "Replace with narration.", "motion": "zoom_in"}],
            })
        if not self.sources_path.exists():
            write_json(self.sources_path, {"sources": [], "claims": []})
        if not self.assets_path.exists():
            write_json(self.assets_path, {"assets": []})

    # -- content -------------------------------------------------------------
    def load_script(self) -> dict:
        if not self.exists():
            raise StudioError(f"No script at {self.script_path}")
        script = read_json(self.script_path)
        validate_script(script, self.dir)
        return script

    def stage_hash(self, stage: str) -> str:
        """Fingerprint of what a reviewer approves at each checkpoint, so later
        edits invalidate the approval."""
        if stage == "script":
            s = read_json(self.script_path)
            return sha1([(sc["id"], sc["narration"]) for sc in s["scenes"]], s["title"])
        if stage == "sources":
            return sha1(self.sources_path)
        if stage == "assets":
            s = read_json(self.script_path)
            files = sorted({sc["visual"] for sc in s["scenes"]}
                           | ({s["music"]["file"]} if s.get("music") else set()))
            return sha1(self.assets_path, *[self.dir / f for f in files if (self.dir / f).exists()])
        if stage == "narration":
            wavs = sorted(self.narration_dir.glob("*.wav"))
            return sha1([w.name for w in wavs], *wavs) if wavs else "none"
        if stage == "final":
            out = self.output_dir / f"{self.id}.mp4"
            return sha1(out.stat().st_size, out.stat().st_mtime) if out.exists() else "none"
        raise StudioError(stage)


def validate_script(s: dict, base: Path) -> None:
    errors = []
    for key in ("id", "title", "format", "scenes"):
        if key not in s:
            errors.append(f"missing '{key}'")
    fmt = s.get("format", {})
    for key in ("width", "height", "fps"):
        if not isinstance(fmt.get(key), int) or fmt.get(key, 0) <= 0:
            errors.append(f"format.{key} must be a positive integer")
    if fmt.get("width", 1) % 2 or fmt.get("height", 1) % 2:
        errors.append("format width/height must be even")
    seen = set()
    for i, sc in enumerate(s.get("scenes", [])):
        tag = f"scene[{i}] ({sc.get('id', '?')})"
        if not sc.get("id") or sc["id"] in seen:
            errors.append(f"{tag}: missing or duplicate id")
        seen.add(sc.get("id"))
        if not sc.get("narration", "").strip() and not sc.get("min_duration"):
            errors.append(f"{tag}: needs narration or min_duration")
        if not (base / sc.get("visual", "")).is_file():
            errors.append(f"{tag}: visual not found: {sc.get('visual')}")
        if sc.get("motion", "zoom_in") not in MOTIONS:
            errors.append(f"{tag}: motion must be one of {sorted(MOTIONS)}")
        if sc.get("transition", "fade") not in TRANSITIONS:
            errors.append(f"{tag}: transition must be one of {sorted(TRANSITIONS)}")
    if not s.get("scenes"):
        errors.append("script has no scenes")
    music = s.get("music")
    if music and not (base / music.get("file", "")).is_file():
        errors.append(f"music file not found: {music.get('file')}")
    if errors:
        raise StudioError("Script invalid:\n  - " + "\n  - ".join(errors))


def licence_problems(project: Project, script: dict) -> list[str]:
    """Every visual/music file must be registered with a licence that allows
    commercial use. Unregistered or non-commercial assets block a final render."""
    register = {a["path"]: a for a in read_json(project.assets_path).get("assets", [])}
    used = [sc["visual"] for sc in script["scenes"]]
    if script.get("music"):
        used.append(script["music"]["file"])
    problems = []
    for path in dict.fromkeys(used):
        entry = register.get(path)
        if not entry:
            problems.append(f"{path}: not in assets.json licence register")
            continue
        for field in ("source", "license"):
            if not entry.get(field):
                problems.append(f"{path}: missing '{field}'")
        if entry.get("commercial_use") is not True:
            problems.append(f"{path}: commercial_use is not confirmed true")
    return problems
