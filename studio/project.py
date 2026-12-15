"""Project folder layout, script schema/validation, claim evidence, fingerprints.

projects/<id>/
  script.json        scenes: narration, claim ids, background + layers + look
  sources.json       sources + claims, each claim with quoted evidence per source
  assets.json        licence/provenance register for every external file used
  assets/visuals/    images and footage (acquired or supplied)
  assets/provenance/ raw archive metadata captured at download time
  assets/music/      music beds
  narration/         production narration: <scene>.wav + <scene>.json (timings)
  narration/preview/ preview-only narration (Flite) - never used for final renders
  build/             cacheable intermediates (safe to delete)
  output/            MP4, SRT, render.json, qc.json, reports
"""
from __future__ import annotations

from pathlib import Path

from .util import (PROJECTS_DIR, StudioError, check_project_id, check_scene_id, digest,
                   read_json, safe_path, sha256_file, write_json)

SUBDIRS = ["assets/visuals", "assets/music", "assets/provenance", "narration", "build", "output"]
MOTIONS = {"zoom_in", "zoom_out", "pan_left", "pan_right", "pan_up", "pan_down",
           "drift_tl", "drift_br", "push_left", "push_right", "static", "auto"}
TRANSITIONS = {"fade", "fadeblack", "fadewhite", "dissolve", "wipeleft", "wiperight", "slideleft",
               "smoothleft", "smoothup", "circleopen", "circleclose", "radial", "hblur", "cut"}
BACKGROUNDS = {"image", "video", "color", "chart"}
LAYERS = {"text", "image", "chart"}
CHARTS = {"bar", "line", "fraction", "timeline", "counter", "dots"}
TEXT_ANIM = {"fade", "slide_up", "slide_left", "none"}
GRADES = {None, "none", "warm", "cool", "mono", "sepia", "teal_orange", "faded"}

FORMATS = {
    "long": {"width": 1920, "height": 1080, "fps": 30},
    "short": {"width": 1080, "height": 1920, "fps": 30},
}


class Project:
    def __init__(self, pid: str):
        self.id = check_project_id(pid)
        self.dir = PROJECTS_DIR / pid

    script_path = property(lambda self: self.dir / "script.json")
    sources_path = property(lambda self: self.dir / "sources.json")
    assets_path = property(lambda self: self.dir / "assets.json")
    narration_dir = property(lambda self: self.dir / "narration")
    preview_narration_dir = property(lambda self: self.dir / "narration" / "preview")
    build_dir = property(lambda self: self.dir / "build")
    output_dir = property(lambda self: self.dir / "output")
    output_mp4 = property(lambda self: self.dir / "output" / f"{self.id}.mp4")

    @staticmethod
    def final_kind(script: dict) -> str:
        """The publishable render a project is approved on: the vertical one for a Short."""
        return "shorts" if script.get("kind") == "short" else "final"

    def final_mp4(self, script: dict) -> Path:
        name = f"{self.id}_shorts.mp4" if self.final_kind(script) == "shorts" else f"{self.id}.mp4"
        return self.output_dir / name

    def path(self, rel: str) -> Path:
        return safe_path(self.dir, rel)

    def exists(self) -> bool:
        return self.script_path.exists()

    def scaffold(self, title: str, kind: str) -> None:
        for d in SUBDIRS:
            (self.dir / d).mkdir(parents=True, exist_ok=True)
        if not self.script_path.exists():
            write_json(self.script_path, {
                "id": self.id, "title": title, "kind": kind, "format": FORMATS[kind],
                "voice": {"provider": "azure", "voice": "en-US-AndrewMultilingualNeural",
                          "preview_provider": "flite"},
                "music": None,
                "transition": {"type": "fade", "duration": 0.7},
                "subtitles": {"burn": True},
                "scenes": [{"id": "s01", "narration": "Replace with narration.", "claims": [],
                            "background": {"type": "color", "color": "#101018", "color2": "#2a2040"},
                            "layers": [{"type": "text", "text": title, "style": "title"}]}],
            })
        if not self.sources_path.exists():
            write_json(self.sources_path, {"sources": [], "claims": []})
        if not self.assets_path.exists():
            write_json(self.assets_path, {"assets": []})

    def load_script(self) -> dict:
        if not self.exists():
            raise StudioError(f"No script at {self.script_path}")
        script = normalise(read_json(self.script_path))
        validate_script(script, self)
        return script

    def sources(self) -> dict:
        return read_json(self.sources_path) if self.sources_path.exists() else {"sources": [], "claims": []}

    # -- fingerprints ---------------------------------------------------------
    def asset_files(self, script: dict) -> list[str]:
        """Every external file the render reads (backgrounds, image layers, music)."""
        files = []
        for sc in script["scenes"]:
            bg = sc["background"]
            if bg["type"] in ("image", "video") and bg.get("src"):
                files.append(bg["src"])
            files += [l["src"] for l in sc.get("layers", []) if l["type"] == "image"]
        if script.get("music"):
            files.append(script["music"]["file"])
        return list(dict.fromkeys(files))

    def narration_files(self, script: dict) -> list[Path]:
        out = []
        for sc in script["scenes"]:
            if sc.get("narration", "").strip():
                out += [self.narration_dir / f"{sc['id']}.wav", self.narration_dir / f"{sc['id']}.json"]
        return out

    def stage_hash(self, stage: str, script: dict | None = None) -> str:
        """SHA-256 fingerprint of exactly what a reviewer approves at each
        checkpoint; any later change to that content invalidates the approval."""
        script = script or normalise(read_json(self.script_path))
        if stage == "script":
            return digest({"title": script["title"],
                           "scenes": [(s["id"], s.get("narration", ""), s.get("claims", []),
                                       [l.get("text") for l in s.get("layers", []) if l["type"] == "text"])
                                      for s in script["scenes"]]})
        if stage == "sources":
            return sha256_file(self.sources_path)
        if stage == "assets":
            files = {f: (sha256_file(self.path(f)) if self.path(f).exists() else None)
                     for f in self.asset_files(script)}
            visual_spec = [(s["id"], s["background"], s.get("layers", []), s.get("look"), s.get("transition"))
                           for s in script["scenes"]]
            return digest({"register": sha256_file(self.assets_path), "files": files,
                           "visual_spec": visual_spec, "music": script.get("music")})
        if stage == "narration":
            files = self.narration_files(script)
            return digest({p.name: (sha256_file(p) if p.exists() else None) for p in files}
                          | {"voice": script.get("voice")})
        if stage == "final":
            qc = self.output_dir / "qc.json"
            out = self.final_mp4(script)
            return digest({"output": sha256_file(out) if out.exists() else None,
                           "qc": sha256_file(qc) if qc.exists() else None})
        raise StudioError(f"Unknown stage {stage}")

    def input_manifest(self, script: dict, extra: list[str] | tuple = ()) -> dict:
        """SHA-256 of every input that determines the rendered output.

        `extra`: further project-relative inputs of the engine that rendered (e.g. the Remotion
        edit plan and the images it uses); recorded in the render metadata as `extra_inputs`.
        """
        files = {"script.json": self.script_path, "sources.json": self.sources_path,
                 "assets.json": self.assets_path}
        for rel in extra:
            files[rel] = self.path(rel)
        for rel in self.asset_files(script):
            files[rel] = self.path(rel)
        for p in self.narration_files(script):
            files[str(p.relative_to(self.dir)).replace("\\", "/")] = p
        manifest = {k: (sha256_file(v) if v.exists() else None) for k, v in sorted(files.items())}
        return {"files": manifest, "digest": digest(manifest)}


# --------------------------------------------------------------- script ------
def normalise(s: dict) -> dict:
    """Accept the Milestone-1 'visual'/'motion' shorthand as an image background."""
    for sc in s.get("scenes", []):
        if "background" not in sc and "visual" in sc:
            sc["background"] = {"type": "image", "src": sc.pop("visual"),
                                "motion": sc.pop("motion", "zoom_in")}
        sc.setdefault("layers", [])
    return s


def validate_script(s: dict, project: Project) -> None:
    errors = []
    for key in ("id", "title", "format", "scenes"):
        if key not in s:
            errors.append(f"missing '{key}'")
    if s.get("id") != project.id:
        errors.append(f"script id {s.get('id')!r} does not match project {project.id!r}")
    fmt = s.get("format", {})
    for key in ("width", "height", "fps"):
        if not isinstance(fmt.get(key), int) or fmt.get(key, 0) <= 0:
            errors.append(f"format.{key} must be a positive integer")
    if fmt.get("width", 1) % 2 or fmt.get("height", 1) % 2:
        errors.append("format width/height must be even")

    def check_src(tag, rel, must_exist=True):
        try:
            p = project.path(rel)
        except StudioError as exc:
            errors.append(f"{tag}: {exc}")
            return
        if must_exist and not p.is_file():
            errors.append(f"{tag}: file not found: {rel}")

    claim_ids = {c.get("id") for c in project.sources().get("claims", [])}
    seen = set()
    for i, sc in enumerate(s.get("scenes", [])):
        tag = f"scene[{i}] ({sc.get('id', '?')})"
        try:
            check_scene_id(sc.get("id"))
        except StudioError as exc:
            errors.append(f"{tag}: {exc}")
        if sc.get("id") in seen:
            errors.append(f"{tag}: duplicate id")
        seen.add(sc.get("id"))
        if not sc.get("narration", "").strip() and not sc.get("min_duration"):
            errors.append(f"{tag}: needs narration or min_duration")
        if "claims" not in sc:
            errors.append(f"{tag}: list the claim ids it states ('claims': [] if none)")
        for cid in sc.get("claims", []):
            if cid not in claim_ids:
                errors.append(f"{tag}: claim {cid!r} not defined in sources.json")
        bg = sc.get("background", {})
        if bg.get("type") not in BACKGROUNDS:
            errors.append(f"{tag}: background.type must be one of {sorted(BACKGROUNDS)}")
        elif bg["type"] in ("image", "video"):
            if bg.get("src"):
                check_src(tag, bg["src"])
            elif not bg.get("acquire"):
                errors.append(f"{tag}: background needs 'src' or an 'acquire' query")
            else:
                errors.append(f"{tag}: background not acquired yet (run: python -m studio acquire {project.id})")
        elif bg["type"] == "chart" and bg.get("chart", {}).get("kind") not in CHARTS:
            errors.append(f"{tag}: chart.kind must be one of {sorted(CHARTS)}")
        if bg.get("motion", "auto") not in MOTIONS:
            errors.append(f"{tag}: motion must be one of {sorted(MOTIONS)}")
        if sc.get("transition", "fade") not in TRANSITIONS:
            errors.append(f"{tag}: transition must be one of {sorted(TRANSITIONS)}")
        if (sc.get("look") or {}).get("grade") not in GRADES:
            errors.append(f"{tag}: look.grade must be one of {sorted(g for g in GRADES if g)}")
        for j, layer in enumerate(sc.get("layers", [])):
            ltag = f"{tag} layer[{j}]"
            if layer.get("type") not in LAYERS:
                errors.append(f"{ltag}: type must be one of {sorted(LAYERS)}")
            elif layer["type"] == "text" and not str(layer.get("text", "")).strip():
                errors.append(f"{ltag}: empty text")
            elif layer["type"] == "image":
                if layer.get("src"):
                    check_src(ltag, layer["src"])
                else:
                    errors.append(f"{ltag}: image layer needs 'src'" + (" (run acquire)" if layer.get("acquire") else ""))
            elif layer["type"] == "chart" and layer.get("chart", {}).get("kind") not in CHARTS:
                errors.append(f"{ltag}: chart.kind must be one of {sorted(CHARTS)}")
            if layer.get("animate", "fade") not in TEXT_ANIM:
                errors.append(f"{ltag}: animate must be one of {sorted(TEXT_ANIM)}")
    if not s.get("scenes"):
        errors.append("script has no scenes")
    music = s.get("music")
    if music:
        check_src("music", music.get("file", ""))
    if errors:
        raise StudioError("Script invalid:\n  - " + "\n  - ".join(errors))


# --------------------------------------------------------- licences/claims --
def licence_problems(project: Project, script: dict) -> list[str]:
    """Every external file must be registered with provenance and a licence that
    allows commercial use. Anything uncertain blocks the final render."""
    from .licensing import check_entry
    register = {a["path"]: a for a in read_json(project.assets_path).get("assets", [])}
    problems = []
    for rel in project.asset_files(script):
        entry = register.get(rel)
        if not entry:
            problems.append(f"{rel}: not in assets.json register")
            continue
        problems += [f"{rel}: {p}" for p in check_entry(entry)]
        p = project.path(rel)
        if not entry.get("sha256"):
            problems.append(f"{rel}: no sha256 recorded at registration")
        elif p.exists() and sha256_file(p) != entry["sha256"]:
            problems.append(f"{rel}: file changed since it was registered (sha256 mismatch)")
    return problems


def claim_problems(project: Project, script: dict) -> list[str]:
    """Each claim needs >=1 evidence item quoting a defined source, and must be
    verified; every claim must be used by a scene and vice versa."""
    data = project.sources()
    sources = {s.get("id"): s for s in data.get("sources", [])}
    problems = []
    for sid, src in sources.items():
        if not src.get("url") and not src.get("doi"):
            problems.append(f"source {sid}: needs url or doi")
    used = {cid for sc in script["scenes"] for cid in sc.get("claims", [])}
    for c in data.get("claims", []):
        cid = c.get("id", "?")
        if not c.get("evidence"):
            problems.append(f"claim {cid}: no evidence")
        for ev in c.get("evidence", []):
            if ev.get("source") not in sources:
                problems.append(f"claim {cid}: evidence cites unknown source {ev.get('source')!r}")
            if not str(ev.get("quote", "")).strip():
                problems.append(f"claim {cid}: evidence from {ev.get('source')} has no supporting quote")
        if c.get("status") != "verified":
            problems.append(f"claim {cid}: status is {c.get('status')!r}, not 'verified'")
        if cid not in used:
            problems.append(f"claim {cid}: not referenced by any scene")
    return problems
