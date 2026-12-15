"""Optional Remotion composition backend.

Python stays in charge. This module:
  1. reads a cinematic edit plan (projects/<id>/<plan>.json) whose shots are anchored to
     narration sentences, not to fixed seconds, so the cut re-times itself when the natural
     voice replaces the preview voice;
  2. turns it into Remotion props, using the SAME timeline, narration timings and subtitle cues
     as the FFmpeg compositor (render.build_timeline, subtitles.cues_for_scene);
  3. stages only the files the plan uses into a private public dir;
  4. runs the pinned Remotion CLI headless to render a silent picture track;
  5. mixes narration + music with FFmpeg exactly as render.py does, and muxes.

The FFmpeg compositor (render.py) remains the default and the fallback.
Licence note: Remotion is free for individuals and companies of up to 3 people; see
docs/REMOTION.md before using it for a company of 4 or more.
"""
from __future__ import annotations

import glob
import os
import shutil
import subprocess
import sys
from pathlib import Path

from .imagebrief import load as load_manifest
from .render import build_narration_track, build_timeline
from .subtitles import cues_for_scene, polish, write_srt
from .util import ROOT, FONTS_DIR, StudioError, read_json, run_ffmpeg, sha256_file, write_json

REMOTION_DIR = ROOT / "remotion"


def _camera_move(keys: list[dict] | None) -> str:
    """Name a shot's camera move (push-in, pull-out, pan-left ... or locked) for variety QC."""
    if not keys or len(keys) < 2:
        return "locked"
    a, b = keys[0], keys[-1]
    ds, dx, dy = b.get("scale", 1) - a.get("scale", 1), b.get("x", 0) - a.get("x", 0), b.get("y", 0) - a.get("y", 0)
    parts = []
    if abs(ds) >= 0.015:
        parts.append("push-in" if ds > 0 else "pull-out")
    if abs(dx) >= 0.5:
        parts.append("pan-left" if dx < 0 else "pan-right")
    if abs(dy) >= 0.5:
        parts.append("tilt-up" if dy < 0 else "tilt-down")
    return "+".join(parts) or "locked"


def find_browser() -> str | None:
    """A Chrome Headless Shell to reuse, so Remotion does not download one. None = let Remotion manage it."""
    env = os.environ.get("STUDIO_CHROME")
    if env:
        return env
    hits = sorted(glob.glob("/opt/pw-browsers/chromium_headless_shell-*/chrome-headless-shell-linux64/chrome-headless-shell"))
    return hits[-1] if hits else None


def _npx() -> str:
    return "npx.cmd" if sys.platform == "win32" else "npx"


# ------------------------------------------------------------------ timing --
def _timings(project, voice_mode: str) -> dict[str, dict]:
    d = project.narration_dir if voice_mode == "production" else project.preview_narration_dir
    out = {}
    for f in sorted(d.glob("*.json")):
        out[f.stem] = read_json(f)
    if not out:
        raise StudioError(f"No {voice_mode} narration yet (run narrate{' --preview-voice' if voice_mode != 'production' else ''})")
    return out


def _cue_time(cue: dict, timeline: dict, timings: dict) -> float:
    """{"scene": "s1", "sentence": 2, "offset": -0.3} or {"scene": "s1", "at": "start"|"end"} -> seconds."""
    sc = next((s for s in timeline["scenes"] if s["id"] == cue["scene"]), None)
    if sc is None:
        raise StudioError(f"Unknown scene in cue: {cue}")
    off = float(cue.get("offset", 0.0))
    if cue.get("at") == "start":
        return sc["start"] + off
    if cue.get("at") == "end":
        return sc["start"] + sc["duration"] + off
    if "word" in cue:          # {"scene": "s3", "word": 4} -> the start of that spoken word
        words = (timings.get(cue["scene"]) or {}).get("words") or []
        j = int(cue["word"])
        if j >= len(words):
            raise StudioError(f"Cue word {j} beyond the narration of {cue['scene']} ({len(words)} words)")
        w = words[j]
        return sc["speech_start"] + (w["end"] if cue.get("edge") == "end" else w["start"]) + off
    sents = (timings.get(cue["scene"]) or {}).get("sentences") or []
    i = int(cue.get("sentence", 0))
    base = sc["speech_start"] + (sents[i]["start"] if i < len(sents) else 0.0)
    if cue.get("edge") == "end" and i < len(sents):
        base = sc["speech_start"] + sents[i]["end"]
    return base + off


def _resolve_src(project, ref: str | None, manifest: dict | None) -> str | None:
    """A manifest shot code (WL-03) -> its imported file; otherwise a project-relative path."""
    if not ref:
        return None
    if manifest and ref.upper().startswith(manifest["shots"][0]["code"].split("-")[0] + "-"):
        shot = next((s for s in manifest["shots"] if s["code"] == ref.upper()), None)
        if shot is None:
            raise StudioError(f"No shot {ref} in image_manifest.json")
        stem = Path(shot["file"]).stem
        for ext in (".jpg", ".png"):
            p = project.dir / "assets" / "generated" / f"{stem}{ext}"
            if p.exists():
                return p.relative_to(project.dir).as_posix()
        raise StudioError(f"{ref} has not been imported yet (run import-images)")
    if not project.path(ref).exists():
        raise StudioError(f"Missing asset: {ref}")
    return ref


FORMATS = ("landscape", "vertical")


def _image_aspect(project, rel: str) -> float:
    from PIL import Image
    with Image.open(project.path(rel)) as im:
        return round(im.width / im.height, 5)


def build_props(project, plan: dict, voice_mode: str, until: float | None, watermark: str | None,
                frame: str = "landscape") -> tuple[dict, dict, dict]:
    """`frame`: "landscape" (the script's format) or "vertical" (9:16 Shorts adaptation of the
    same plan: per-shot `vfocus`/`vcamera` and per-text `v` overrides apply)."""
    if frame not in FORMATS:
        raise StudioError(f"frame must be one of {FORMATS}")
    vertical = frame == "vertical"
    script = project.load_script()
    timings = _timings(project, voice_mode)
    timeline = build_timeline(script, {k: v["duration"] for k, v in timings.items()},
                              lead_first=plan.get("lead_in"), outro_extra=float(plan.get("outro_extra", 0.0)))
    fmt = dict(script["format"])
    if vertical:
        fmt["width"], fmt["height"] = 1080, 1920
    total = timeline["total"] if until is None else min(until, timeline["total"])
    try:
        manifest = load_manifest(project)
    except StudioError:
        manifest = None

    starts = [0.0 if i == 0 else _cue_time(s["start"], timeline, timings) for i, s in enumerate(plan["shots"])]
    shots = []
    for i, spec in enumerate(plan["shots"]):
        t0 = starts[i]
        if t0 >= total:
            break
        nxt = plan["shots"][i + 1] if i + 1 < len(plan["shots"]) else None
        overlap = float((nxt or {}).get("transition", {}).get("duration", 0.0)) if nxt and nxt.get("transition", {}).get("kind", "cut") != "cut" else 0.0
        t1 = min(starts[i + 1] + overlap, total) if nxt is not None and starts[i + 1] < total else total
        shot = {"id": spec["id"], "scene": spec["scene"], "duration": round(t1 - t0, 3),
                "kind": spec.get("kind", "plate")}
        for k in ("camera", "grade", "tint", "blur", "dim", "colors", "atmosphere", "diagram"):
            if k in spec:
                shot[k] = spec[k]
        if vertical and "vcamera" in spec:
            shot["camera"] = spec["vcamera"]
        focus = spec.get("vfocus" if vertical else "focus") or spec.get("focus")
        if focus:
            shot["focus"] = focus           # point of the image (0..1) kept as central as the crop allows
        if spec.get("src"):
            shot["src"] = _resolve_src(project, spec["src"], manifest)
            shot["aspect"] = _image_aspect(project, shot["src"])
        if spec.get("layers"):
            shot["layers"] = [dict(l, src=_resolve_src(project, l["src"], manifest)) for l in spec["layers"]]
            for l in shot["layers"]:
                l["aspect"] = _image_aspect(project, l["src"])
        if spec.get("transition") and i:
            shot["transitionIn"] = spec["transition"]
        texts = []
        for tx in spec.get("texts", []):
            if vertical and tx.get("v") is False:
                continue            # a text the vertical cut leaves out
            item = {k: v for k, v in tx.items() if k not in ("cue", "until_cue", "v")}
            if vertical and isinstance(tx.get("v"), dict):
                item.update(tx["v"])
            item["at"] = round(_cue_time(tx["cue"], timeline, timings) - t0, 3) if "cue" in tx else tx.get("at", 0.0)
            if "until_cue" in tx:
                item["until"] = round(_cue_time(tx["until_cue"], timeline, timings) - t0, 3)
            texts.append(item)
        if texts:
            shot["texts"] = texts
        if shot.get("diagram"):
            d = dict(shot["diagram"])
            if d["type"] == "ribbon":
                d["steps"] = [dict(s, at=round(_cue_time(s["cue"], timeline, timings) - t0, 3)) if "cue" in s else s
                              for s in d["steps"]]
                for s in d["steps"]:
                    s.pop("cue", None)
            elif "cue" in d:
                d["at"] = round(_cue_time(d.pop("cue"), timeline, timings) - t0, 3)
            shot["diagram"] = d
        shots.append(shot)

    subs = []
    for sc_def, sc in zip(script["scenes"], timeline["scenes"]):
        t = timings.get(sc["id"])
        if t:
            subs += cues_for_scene(sc_def["narration"], t, sc["speech_start"])
    subs = [{"start": round(a, 3), "end": round(min(b, total), 3), "text": txt} for a, b, txt in polish(subs) if a < total]
    cues = []
    for sc in timeline["scenes"]:
        for j, s in enumerate((timings.get(sc["id"]) or {}).get("sentences") or []):
            t = sc["speech_start"] + s["start"]
            if t < total:
                cues.append({"t": round(t, 3), "kind": "sentence", "label": f"{sc['id']}.{j}"})
    for h in plan.get("hits", []):
        t = _cue_time(h, timeline, timings)
        if t < total:
            cues.append({"t": round(t, 3), "kind": "hit", "label": h.get("label", "")})
    props = {"fps": fmt["fps"], "width": fmt["width"], "height": fmt["height"], "duration": round(total, 3),
             "shots": shots, "subtitles": subs, "cues": sorted(cues, key=lambda c: c["t"]),
             "fadeOutSeconds": plan.get("fade_out", 0.0), "frame": frame}
    if watermark:
        props["watermark"] = watermark
    return props, timeline, timings


# ----------------------------------------------------------------- staging --
def _grain_tile(path: Path) -> None:
    if path.exists():
        return
    import random
    from PIL import Image
    rnd = random.Random(7)                         # deterministic, generated in-house
    im = Image.new("L", (512, 512))
    im.putdata([max(0, min(255, int(rnd.gauss(128, 38)))) for _ in range(512 * 512)])
    path.parent.mkdir(parents=True, exist_ok=True)
    im.convert("RGB").save(path, optimize=True)


def stage_public(project, props: dict, public: Path) -> None:
    if public.exists():
        shutil.rmtree(public)
    (public / "fonts").mkdir(parents=True)
    for f in FONTS_DIR.glob("*.otf"):
        shutil.copy(f, public / "fonts" / f.name)
    _grain_tile(public / "fx" / "grain.png")
    # Static blur is baked once with Pillow instead of a CSS blur on every frame (much cheaper).
    for shot in props["shots"]:
        if shot.get("src") and shot.get("blur"):
            from PIL import Image, ImageFilter
            src = project.path(shot["src"])
            rel = f"fx/blur{int(shot['blur'])}_{Path(shot['src']).stem}.jpg"
            if not (public / rel).exists():
                im = Image.open(src).convert("RGB")
                # CSS blur radius is in output pixels; scale it to the source image's width.
                r = shot["blur"] * im.width / props["width"]
                im.filter(ImageFilter.GaussianBlur(r)).save(public / rel, quality=90)
            shot["src"], shot["blur"] = rel, 0
            shot["_staged"] = True
    used = {s["src"] for s in props["shots"] if s.get("src") and not s.get("_staged")}
    used |= {l["src"] for s in props["shots"] for l in s.get("layers", [])}
    for rel in used:
        dst = public / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        try:
            os.link(project.path(rel), dst)        # no copy when on the same disk
        except OSError:
            shutil.copy(project.path(rel), dst)


# ------------------------------------------------------------------ render --
def _check_sfx_register(project, plan: dict) -> None:
    """Every sound effect the plan places must be registered in assets.json with an accepted
    licence and an unchanged file, like every other asset."""
    from .licensing import check_entry
    register = {a["path"]: a for a in read_json(project.assets_path).get("assets", [])}
    problems = []
    for rel in dict.fromkeys(fx["file"] for fx in plan.get("sfx", [])):
        entry = register.get(rel)
        if not entry:
            problems.append(f"{rel}: not in assets.json register")
            continue
        problems += [f"{rel}: {p}" for p in check_entry(entry)]
        path = project.path(rel)
        if not path.exists() or sha256_file(path) != entry.get("sha256"):
            problems.append(f"{rel}: missing, or changed since it was registered")
    if problems:
        raise StudioError("Sound effects not cleared for use:\n  " + "\n  ".join(problems))


def mix_audio(project, script: dict, timeline: dict, timings: dict, voice_mode: str, total: float,
              out: Path, log: Path, scoring: dict | None = None, sfx: list | None = None) -> bool:
    """Narration + ducked music + loudness normalisation: the same chain as render.py.

    `scoring` (the plan's "music" block) only shapes how the approved music bed is used:
    `start_offset` (s into the bed, e.g. to land a chord resolution on the last word),
    `fade_in`/`fade_out` (s), and `swell` {"cue": ..., "db": +dB, "ramp": s} for the ending.
    `sfx` (the plan's sound effects) is a list of {"file", "cue", "offset"?, "db"?}: each registered
    clip is placed on its cue, after the ducking (effects are not ducked) and before loudness
    normalisation.
    """
    scoring = scoring or {}
    d = project.narration_dir if voice_mode == "production" else project.preview_narration_dir
    narr = out.with_name("narration_track.wav")
    has_voice = build_narration_track({sid: d / f"{sid}.wav" for sid in timings}, timeline, narr, log)
    music = script.get("music")
    inputs, graph = [], []
    if has_voice:
        inputs += ["-i", str(narr)]
        graph.append(f"[0:a]aformat=channel_layouts=stereo,atrim=0:{total:.3f}[voice]")
    if music:
        inputs += ["-stream_loop", "-1", "-i", str(project.path(music["file"]))]
        mi = 1 if has_voice else 0
        off = float(scoring.get("start_offset", 0.0))
        fin, fout = float(scoring.get("fade_in", 1.5)), float(scoring.get("fade_out", 3.0))
        swell = ""
        if scoring.get("swell"):
            sw = scoring["swell"]
            t0 = _cue_time(sw["cue"], timeline, timings)
            g = 10 ** (float(sw.get("db", 3.0)) / 20)
            ramp = max(0.1, float(sw.get("ramp", 1.5)))
            swell = f"volume='1+{g - 1:.4f}*clip((t-{t0:.3f})/{ramp:.3f},0,1)':eval=frame,"
        vol = float(music.get("volume", 0.25))
        base = "aresample=48000,aformat=channel_layouts=stereo"
        rs = scoring.get("resolve")
        if rs:
            # Crossfade into a passage of the same bed (e.g. F -> C) placed so that its chord change
            # (`chord_at`, seconds into the bed) lands on the cue: a cadence on the last line.
            t_land = _cue_time(rs["cue"], timeline, timings)
            lead, xf, chord_at = float(rs.get("lead", 6.0)), float(rs.get("xfade", 2.0)), float(rs["chord_at"])
            p = max(0.0, t_land - lead)
            seg_from = chord_at - lead
            inputs += ["-i", str(project.path(music["file"]))]
            ms = mi + 1
            graph.append(f"[{mi}:a]{base},atrim={off:.3f}:{off + total:.3f},asetpts=PTS-STARTPTS,"
                         f"afade=t=out:st={p:.3f}:d={xf:.3f}[m1]")
            graph.append(f"[{ms}:a]{base},atrim={seg_from:.3f}:{seg_from + max(0.1, total - p):.3f},"
                         f"asetpts=PTS-STARTPTS,afade=t=in:d={xf:.3f},"
                         f"adelay={int(p * 1000)}|{int(p * 1000)}[m2]")
            graph.append("[m1][m2]amix=inputs=2:normalize=0:duration=longest[mb]")
            src = "[mb]"
        else:
            graph.append(f"[{mi}:a]{base},atrim={off:.3f}:{off + total:.3f},asetpts=PTS-STARTPTS[mb]")
            src = "[mb]"
        graph.append(f"{src}atrim=0:{total:.3f},volume={vol},{swell}afade=t=in:d={fin:.3f},"
                     f"afade=t=out:st={max(total - fout, 0):.3f}:d={fout:.3f}[mus]")
    if not inputs:
        return False
    if has_voice and music:
        graph += ["[voice]asplit=2[v1][vkey]",
                  "[mus][vkey]sidechaincompress=threshold=0.02:ratio=6:attack=30:release=600[duck]",
                  "[v1][duck]amix=inputs=2:normalize=0[mix]"]
        last = "[mix]"
    else:
        last = "[voice]" if has_voice else "[mus]"
    placed = []
    for fx in sfx or []:
        t = _cue_time(fx["cue"], timeline, timings) + float(fx.get("offset", 0.0))
        if 0 <= t < total:
            placed.append((t, project.path(fx["file"]), float(fx.get("db", 0.0))))
    if placed:
        first = len([a for a in inputs if a == "-i"])
        names = []
        for k, (t, path, db) in enumerate(placed):
            inputs += ["-i", str(path)]
            ms = int(round(t * 1000))
            graph.append(f"[{first + k}:a]aresample=48000,aformat=channel_layouts=stereo,volume={db:.2f}dB,"
                         f"adelay={ms}|{ms}[fx{k}]")
            names.append(f"[fx{k}]")
        graph.append(f"{last}{''.join(names)}amix=inputs={len(names) + 1}:normalize=0:duration=first[withfx]")
        last = "[withfx]"
    # TP=-3.0, not -1.5: the AAC 192k encode adds ~1 dB of true peak, and QC wants <= -1 dBTP.
    graph.append(f"{last}loudnorm=I=-14:TP=-3.0:LRA=11,aresample=48000[aout]")
    run_ffmpeg([*inputs, "-filter_complex", ";".join(graph), "-map", "[aout]", "-t", f"{total:.3f}",
                "-c:a", "pcm_s16le", str(out)], log=log)
    return True


def render(project, plan_name: str, voice_mode: str = "preview", until: float | None = None,
           out_name: str | None = None, concurrency: int | None = None, crf: int = 20,
           scale: float = 1.0, review: bool = False, frame: str = "landscape") -> dict:
    if not (REMOTION_DIR / "node_modules" / "@remotion" / "cli").exists():
        raise StudioError("Remotion is not installed: run `npm ci` in remotion/ (see docs/REMOTION.md)")
    plan_path = project.dir / plan_name
    plan = read_json(plan_path)
    _check_sfx_register(project, plan)
    script = project.load_script()
    if review:      # natural voice, before its approval: watermarked, never the publishable file
        label = "REVIEW COPY - NARRATION NOT YET APPROVED"
    else:
        label = None if voice_mode == "production" else "DRAFT VOICE - NOT FOR PUBLISHING"
    props, timeline, timings = build_props(project, plan, voice_mode, until, label, frame=frame)
    vertical = frame == "vertical"
    publishable = voice_mode == "production" and not review and until is None and out_name is None
    # Every file this render reads beyond the script's own inputs (before staging renames them).
    extra = [plan_name] + (["image_manifest.json"] if (project.dir / "image_manifest.json").exists() else [])
    for shot in props["shots"]:
        extra += [shot["src"]] if shot.get("src") else []
        extra += [l["src"] for l in shot.get("layers", [])]
    extra = list(dict.fromkeys(extra))
    build = project.build_dir / ("remotion_vertical" if vertical else "remotion")
    build.mkdir(parents=True, exist_ok=True)
    log = build / "render.log"
    log.write_text("", encoding="utf-8")
    public = build / "public"
    stage_public(project, props, public)
    props_path = build / "props.json"
    write_json(props_path, props)

    silent = build / "picture.mp4"
    cmd = [_npx(), "remotion", "render", "src/index.ts", "Documentary", str(silent),
           f"--props={props_path}", f"--public-dir={public}", "--codec=h264", f"--crf={crf}",
           "--image-format=jpeg", "--jpeg-quality=92", "--color-space=bt709",  # TV-range BT.709 (yuv420p), not full-range JPEG colour
           "--log=warn", "--muted"]
    if scale != 1.0:
        cmd.append(f"--scale={scale}")
    if concurrency:
        cmd.append(f"--concurrency={concurrency}")
    chrome = find_browser()
    if chrome:
        cmd.append(f"--browser-executable={chrome}")
    env = dict(os.environ, REMOTION_DISABLE_TELEMETRY="1")   # no licence key is passed: no usage calls
    print(f"  remotion: {len(props['shots'])} shots, {props['duration']:.1f}s")
    with open(log, "a", encoding="utf-8") as fh:
        proc = subprocess.run(cmd, cwd=REMOTION_DIR, stdout=fh, stderr=subprocess.STDOUT, env=env)
    if proc.returncode != 0:
        raise StudioError(f"Remotion render failed (see {log})")

    audio = build / "mix.wav"
    has_audio = mix_audio(project, script, timeline, timings, voice_mode, props["duration"], audio, log,
                          scoring=plan.get("music"), sfx=plan.get("sfx"))
    if publishable and vertical:    # the Shorts adaptation: its own file, metadata and QC (`qc --shorts`)
        out = project.output_dir / f"{project.id}_shorts.mp4"
    elif publishable:   # the same file name and metadata as the FFmpeg final, so QC and approval apply unchanged
        from .render import output_name
        out = project.output_dir / output_name(project.id, "final")
    else:
        tag = ("review" if review else "draft") + ("_shorts" if vertical else "")
        out = project.output_dir / (out_name or f"{project.id}_remotion_{tag}.mp4")
    project.output_dir.mkdir(parents=True, exist_ok=True)
    args = ["-i", str(silent)] + (["-i", str(audio)] if has_audio else []) + ["-map", "0:v"]
    if has_audio:
        args += ["-map", "1:a", "-c:a", "aac", "-b:a", "192k", "-ar", "48000"]
    args += ["-c:v", "copy", "-movflags", "+faststart", "-t", f"{props['duration']:.3f}", str(out)]
    run_ffmpeg(args, log=log)
    srt = out.with_suffix(".srt")
    write_srt([(c["start"], c["end"], c["text"]) for c in props["subtitles"]], srt)
    meta = {"engine": "remotion", "remotion": read_json(REMOTION_DIR / "package.json")["dependencies"]["remotion"],
            "kind": ("shorts" if vertical else "final") if publishable else ("review" if review else "draft"),
            "frame": frame,
            "plan": plan_name, "plan_sha256": sha256_file(plan_path), "voice_mode": voice_mode,
            "review": review, "watermark": label, "voice": script.get("voice"),
            "output": out.name, "output_sha256": sha256_file(out),
            "srt": srt.name, "srt_sha256": sha256_file(srt),
            "subtitle_timing": sorted({"words" if t.get("words") else "sentences" for t in timings.values()}) or ["none"],
            "extra_inputs": extra,
            "inputs": project.input_manifest(script, extra) if voice_mode == "production" else None,
            "width": props["width"], "height": props["height"], "fps": props["fps"],
            "duration": props["duration"], "timeline": timeline,
            "shots": [{"id": s["id"], "kind": s["kind"], "transition": (s.get("transitionIn") or {}).get("kind", "cut"),
                       "camera": _camera_move(s.get("camera"))} for s in props["shots"]],
            "props": props, "browser": chrome or "remotion-managed"}
    meta_name = ("render_shorts.json" if vertical else "render_final.json") if publishable else None
    write_json(project.output_dir / meta_name if meta_name else out.with_suffix(".json"), meta)
    return meta
