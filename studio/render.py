"""Render a project to MP4.

  1. timeline   - scene durations from measured narration + transition overlaps
  2. scenes     - compositor clip per scene (studio.scene), cached by content hash
  3. narration  - per-scene WAVs placed at their scene offsets -> one track
  4. compose    - xfade chain + subtitles (from word/sentence timings) + music
                  ducked under the voice, loudness-normalised to ~-14 LUFS

Outputs are bound to their inputs: render.json records the SHA-256 of every
input file and of the MP4 itself, so QC and approvals can prove what they saw.

Render kinds:
  final    full resolution, production narration          -> <id>.mp4
  draft    full resolution, preview (robotic) narration   -> <id>_draft.mp4  (watermarked)
  preview  1/3 resolution, best available narration       -> <id>_preview.mp4 (watermarked)
"""
from __future__ import annotations

import os
import platform
import shutil
import subprocess
from pathlib import Path

from .graphics import text_card
from .scene import render_scene, resolve_motions
from .subtitles import cues_for_scene, polish, write_srt
from .util import FONTS_DIR, StudioError, ffmpeg_bin, run_ffmpeg, sha256_file, write_json

LEAD_FIRST = 0.8
LEAD = 0.3
TAIL = 0.45
OUTRO = 2.0
RENDER_VERSION = 2


def output_name(pid: str, kind: str) -> str:
    return {"final": f"{pid}.mp4", "draft": f"{pid}_draft.mp4", "preview": f"{pid}_preview.mp4",
            "shorts": f"{pid}_shorts.mp4"}[kind]


def build_timeline(script: dict, narr: dict[str, float], lead_first: float | None = None,
                   outro_extra: float = 0.0) -> dict:
    """Scene timing from narration lengths. `lead_first`: silence before the first word (hook
    edits start speaking sooner); `outro_extra`: extra hold after the last word (the ending)."""
    fps = script["format"]["fps"]
    default = script.get("transition", {"type": "fade", "duration": 0.7})
    tdur = float(default.get("duration", 0.7))
    scenes, start = [], 0.0
    n = len(script["scenes"])
    for i, sc in enumerate(script["scenes"]):
        t_type = sc.get("transition", default.get("type", "fade")) if i else None
        t_in = 0.0 if i == 0 else (1.0 / fps if t_type == "cut" else tdur)
        nxt = script["scenes"][i + 1] if i + 1 < n else None
        t_out = 0.0
        if nxt is not None:
            t_out = 1.0 / fps if nxt.get("transition", default.get("type")) == "cut" else tdur
        speech = narr.get(sc["id"], 0.0)
        lead = (LEAD_FIRST if lead_first is None else lead_first) if i == 0 else t_in + LEAD
        tail = TAIL + t_out + (OUTRO + outro_extra if nxt is None else 0.0)
        dur = max(float(sc.get("min_duration", 0)), lead + speech + tail)
        dur = round(dur * fps) / fps
        if i:
            start = round((start - t_in) * fps) / fps
        scenes.append({"id": sc["id"], "start": start, "duration": dur,
                       "transition_in": "fade" if t_type == "cut" else t_type,
                       "transition_in_duration": t_in,
                       "speech_start": start + lead, "speech_duration": speech})
        start += dur
    return {"scenes": scenes, "total": start}


def build_narration_track(wavs: dict[str, Path], timeline: dict, out: Path, log: Path) -> bool:
    inputs, filters, labels = [], [], []
    for sc in timeline["scenes"]:
        wav = wavs.get(sc["id"])
        if sc["speech_duration"] <= 0 or wav is None:
            continue
        idx = len(labels)
        inputs += ["-i", str(wav)]
        ms = int(round(sc["speech_start"] * 1000))
        filters.append(f"[{idx}:a]aresample=48000,adelay={ms}:all=1[n{idx}]")
        labels.append(f"[n{idx}]")
    if not labels:
        return False
    graph = ";".join(filters) + ";" + "".join(labels) + \
        f"amix=inputs={len(labels)}:normalize=0:dropout_transition=0,apad,atrim=0:{timeline['total']:.3f}[out]"
    run_ffmpeg([*inputs, "-filter_complex", graph, "-map", "[out]", "-ac", "1", "-ar", "48000", str(out)], log=log)
    return True


def _subtitle_style(script: dict, w: int, h: int) -> str:
    sub = script.get("subtitles") or {}
    vertical = h > w
    size = sub.get("size", 10 if vertical else 14)
    margin = sub.get("margin_v", 70 if vertical else 18)
    return (f"FontName={sub.get('font', 'Inter')},Fontsize={size},Bold=1,PrimaryColour=&H00FFFFFF,"
            f"OutlineColour=&H00000000,BackColour=&H80000000,BorderStyle=1,Outline=1.2,"
            f"Shadow=0.6,MarginV={margin},Alignment=2")


def render(project, script: dict, timings: dict[str, dict], kind: str, voice_mode: str,
           until: float | None = None, out_name: str | None = None) -> dict:
    """`until`/`out_name` render only the first N seconds to a separate file (benchmarks)."""
    if kind not in ("final", "draft", "preview"):
        raise StudioError(kind)
    if kind == "final" and voice_mode != "production":
        raise StudioError("A final render requires production narration.")
    fmt = script["format"]
    w, h, fps = fmt["width"], fmt["height"], fmt["fps"]
    if kind == "preview":
        w, h = (w // 3) // 2 * 2, (h // 3) // 2 * 2
    build = project.build_dir
    (build / "scenes").mkdir(parents=True, exist_ok=True)
    project.output_dir.mkdir(parents=True, exist_ok=True)
    log = build / "ffmpeg.log"
    log.write_text("", encoding="utf-8")
    narr_dir = project.narration_dir if voice_mode == "production" else project.preview_narration_dir

    durations = {sid: t["duration"] for sid, t in timings.items()}
    timeline = build_timeline(script, durations)
    total = timeline["total"]
    if until is not None and until < total:
        keep = [sc for sc in timeline["scenes"] if sc["start"] < until]
        for sc in keep:
            sc["duration"] = round(min(sc["duration"], until - sc["start"]) * fps) / fps
        timeline = {"scenes": keep, "total": until}
        script = dict(script, scenes=script["scenes"][:len(keep)])
        total = until
    motions = resolve_motions(script["scenes"])

    clips = []
    for sc_def, sc, motion in zip(script["scenes"], timeline["scenes"], motions):
        print(f"  scene {sc['id']} ({sc['duration']:.2f}s, {sc_def['background']['type']}"
              f"{', ' + motion if sc_def['background']['type'] in ('image', 'video') else ''})")
        clips.append(render_scene(project, sc_def, motion, sc["duration"], w, h, fps,
                                  build / "scenes", log, kind == "preview"))
        sc["motion"] = motion

    narr_track = build / "narration_track.wav"
    wavs = {sid: narr_dir / f"{sid}.wav" for sid in timings}
    has_voice = build_narration_track(wavs, timeline, narr_track, log)
    cues, timing_source = [], set()
    for sc_def, sc in zip(script["scenes"], timeline["scenes"]):
        t = timings.get(sc["id"])
        if t:
            cues += cues_for_scene(sc_def["narration"], t, sc["speech_start"])
            timing_source.add("words" if t.get("words") else "sentences")
    cues = polish(cues)
    srt = build / "subs.srt"
    write_srt(cues, srt)
    fonts = build / "fonts"
    fonts.mkdir(exist_ok=True)
    for f in FONTS_DIR.glob("*.otf"):
        shutil.copy(f, fonts / f.name)

    inputs = []
    for c in clips:
        inputs += ["-i", str(c)]
    graph, prev = [], "0:v"
    for i, sc in enumerate(timeline["scenes"][1:], 1):
        graph.append(f"[{prev}][{i}:v]xfade=transition={sc['transition_in']}:"
                     f"duration={sc['transition_in_duration']:.4f}:offset={sc['start']:.4f}[x{i}]")
        prev = f"x{i}"
    vchain = f"[{prev}]"
    if (script.get("subtitles") or {}).get("burn", True) and cues:
        vchain += f"subtitles=subs.srt:fontsdir=fonts:force_style='{_subtitle_style(script, w, h)}',"
    graph.append(vchain + "format=yuv420p[vsub]")
    vlast = "vsub"
    n_in = len(clips)
    if kind != "final":                                     # never mistakable for a publishable cut
        mark = build / "watermark.png"
        label = "DRAFT VOICE - NOT FOR PUBLISHING" if voice_mode != "production" else "PREVIEW"
        text_card(label, "label", w, h, mark)
        inputs += ["-loop", "1", "-i", str(mark)]
        graph.append(f"[{vlast}][{n_in}:v]overlay=W-w-{int(w * 0.02)}:{int(h * 0.03)}:shortest=1,"
                     f"format=yuv420p[vmark]")
        vlast, n_in = "vmark", n_in + 1

    music = script.get("music")
    a_idx = n_in
    if has_voice:
        inputs += ["-i", str(narr_track)]
    if music:
        inputs += ["-stream_loop", "-1", "-i", str(project.path(music["file"]))]
    m_idx = a_idx + (1 if has_voice else 0)
    if music:
        graph.append(f"[{m_idx}:a]aresample=48000,aformat=channel_layouts=stereo,atrim=0:{total:.3f},"
                     f"volume={float(music.get('volume', 0.25))},afade=t=in:d=1.5,"
                     f"afade=t=out:st={max(total - 3.0, 0):.3f}:d=3[mus]")
    if has_voice:
        graph.append(f"[{a_idx}:a]aformat=channel_layouts=stereo[voice]")
    if has_voice and music:
        graph += ["[voice]asplit=2[v1][vkey]",
                  "[mus][vkey]sidechaincompress=threshold=0.02:ratio=6:attack=30:release=600[duck]",
                  "[v1][duck]amix=inputs=2:normalize=0[mix]"]
        amix = "[mix]"
    else:
        amix = "[voice]" if has_voice else ("[mus]" if music else None)
    if amix:
        graph.append(f"{amix}loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000[aout]")

    out = project.output_dir / (out_name or output_name(project.id, kind))
    tmp_out = out.with_name("_tmp_" + out.name)
    args = [*inputs, "-filter_complex", ";".join(graph), "-map", f"[{vlast}]"]
    if amix:
        args += ["-map", "[aout]", "-c:a", "aac", "-b:a", "192k", "-ar", "48000"]
    args += ["-c:v", "libx264", "-preset", "ultrafast" if kind == "preview" else "medium",
             "-crf", "28" if kind == "preview" else "20", "-pix_fmt", "yuv420p", "-r", str(fps),
             "-t", f"{total:.3f}", "-movflags", "+faststart", str(tmp_out)]
    print(f"  composing {len(clips)} scenes, {total:.1f}s -> {out.name}")
    run_ffmpeg(args, cwd=build, log=log)
    os.replace(tmp_out, out)
    srt_out = out.with_suffix(".srt")
    shutil.copy(srt, srt_out)

    meta = {
        "render_version": RENDER_VERSION, "project": project.id, "kind": kind, "voice_mode": voice_mode,
        "voice": script.get("voice"), "output": out.name, "output_sha256": sha256_file(out),
        "srt": srt_out.name, "srt_sha256": sha256_file(srt_out),
        "inputs": project.input_manifest(script) if voice_mode == "production" else
        _draft_manifest(project, script),
        "width": w, "height": h, "fps": fps, "duration": total, "timeline": timeline,
        "subtitle_timing": sorted(timing_source) or ["none"], "cues": len(cues),
        "music": music,
        "ffmpeg": subprocess.run([ffmpeg_bin(), "-version"], capture_output=True, text=True).stdout.splitlines()[0],
        "host": platform.platform(),
    }
    if out_name is None:                    # partial/benchmark renders never replace the manifest
        write_json(project.output_dir / f"render_{kind}.json", meta)
    else:
        write_json(out.with_suffix(".json"), meta)
    return meta


def _draft_manifest(project, script):
    """Like input_manifest, but hashing the preview narration actually used."""
    m = project.input_manifest(script)
    files = {k: v for k, v in m["files"].items() if not k.startswith("narration/")}
    for sc in script["scenes"]:
        for ext in ("wav", "json"):
            p = project.preview_narration_dir / f"{sc['id']}.{ext}"
            if p.exists():
                files[f"narration/preview/{p.name}"] = sha256_file(p)
    from .util import digest
    return {"files": files, "digest": digest(files)}


__all__ = ["render", "build_timeline", "output_name"]
