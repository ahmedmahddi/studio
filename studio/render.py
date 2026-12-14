"""Render a project to MP4.

Pipeline (each step cached / resumable, sized for a modest laptop):
  1. timeline   - scene durations from measured narration + transition overlaps
  2. clips      - one Ken Burns clip per scene (cached by content hash)
  3. narration  - per-scene WAVs placed at their scene offsets -> one track
  4. compose    - xfade chain + burned subtitles + music ducked under voice,
                  loudness-normalised to YouTube's ~-14 LUFS
"""
from __future__ import annotations

import os
import platform
import subprocess
from pathlib import Path

from .subtitles import cues_for, write_srt
from .util import StudioError, ffmpeg_bin, media_duration, run_ffmpeg, sha1, write_json

LEAD_FIRST = 0.8      # silence before the first line
LEAD = 0.3            # after a transition finishes, before narration
TAIL = 0.45           # after narration, before the next transition starts
OUTRO = 2.0           # extra hold on the last scene for music to resolve
MOTION_ZOOM = 0.12    # Ken Burns strength


def build_timeline(script: dict, narr: dict[str, float]) -> dict:
    fps = script["format"]["fps"]
    default = script.get("transition", {"type": "fade", "duration": 0.7})
    scenes, start = [], 0.0
    n = len(script["scenes"])
    for i, sc in enumerate(script["scenes"]):
        t_type = sc.get("transition", default.get("type", "fade")) if i else None
        t_in = 0.0 if i == 0 else (1.0 / fps if t_type == "cut" else float(default.get("duration", 0.7)))
        nxt = script["scenes"][i + 1] if i + 1 < n else None
        t_out = 0.0
        if nxt is not None:
            t_out = 1.0 / fps if nxt.get("transition", default.get("type")) == "cut" \
                else float(default.get("duration", 0.7))
        speech = narr.get(sc["id"], 0.0)
        lead = LEAD_FIRST if i == 0 else t_in + LEAD
        tail = TAIL + t_out + (OUTRO if nxt is None else 0.0)
        dur = max(float(sc.get("min_duration", 0)), lead + speech + tail)
        dur = round(dur * fps) / fps              # frame-align everything
        if i:
            start = round((start - t_in) * fps) / fps
        scenes.append({"id": sc["id"], "start": start, "duration": dur,
                       "transition_in": "fade" if t_type == "cut" else t_type,
                       "transition_in_duration": t_in,
                       "speech_start": start + lead, "speech_duration": speech})
        start += dur
    return {"scenes": scenes, "total": start}


def _zoompan(motion: str, frames: int, w: int, h: int, fps: int) -> str:
    z, N = MOTION_ZOOM, max(frames - 1, 1)
    cx, cy = "iw/2-(iw/zoom/2)", "ih/2-(ih/zoom/2)"
    expr = {
        "zoom_in":   (f"1+{z}*on/{N}", cx, cy),
        "zoom_out":  (f"{1 + z}-{z}*on/{N}", cx, cy),
        "pan_left":  (f"{1 + z}", f"(iw-iw/zoom)*(1-on/{N})", cy),
        "pan_right": (f"{1 + z}", f"(iw-iw/zoom)*on/{N}", cy),
        "static":    ("1", "0", "0"),
    }[motion]
    return f"zoompan=z='{expr[0]}':x='{expr[1]}':y='{expr[2]}':d={frames}:s={w}x{h}:fps={fps}"


def render_clip(img: Path, motion: str, dur: float, w: int, h: int, fps: int,
                out: Path, preview: bool, log: Path) -> None:
    frames = round(dur * fps)
    # Oversample 2x before zoompan to reduce sub-pixel jitter.
    vf = (f"scale={w * 2}:{h * 2}:force_original_aspect_ratio=increase:flags=lanczos,"
          f"crop={w * 2}:{h * 2},setsar=1,{_zoompan(motion, frames, w, h, fps)},format=yuv420p")
    run_ffmpeg(["-i", str(img), "-vf", vf, "-frames:v", str(frames), "-an",
                "-c:v", "libx264", "-preset", "ultrafast" if preview else "veryfast",
                "-crf", "16", "-r", str(fps), str(out)], log=log)


def build_narration_track(project, timeline: dict, out: Path, log: Path) -> bool:
    inputs, filters, labels = [], [], []
    for sc in timeline["scenes"]:
        wav = project.narration_dir / f"{sc['id']}.wav"
        if sc["speech_duration"] <= 0 or not wav.exists():
            continue
        idx = len(inputs) // 2
        inputs += ["-i", str(wav)]
        ms = int(round(sc["speech_start"] * 1000))
        filters.append(f"[{idx}:a]aresample=48000,adelay={ms}:all=1[n{idx}]")
        labels.append(f"[n{idx}]")
    if not labels:
        return False
    total = timeline["total"]
    graph = ";".join(filters) + ";" + "".join(labels) + \
        f"amix=inputs={len(labels)}:normalize=0:dropout_transition=0,apad,atrim=0:{total:.3f}[out]"
    run_ffmpeg([*inputs, "-filter_complex", graph, "-map", "[out]", "-ac", "1", "-ar", "48000",
                str(out)], log=log)
    return True


def _subtitle_style(script: dict, w: int, h: int) -> str:
    sub = script.get("subtitles") or {}
    font = sub.get("font", "Arial")
    vertical = h > w
    size = sub.get("size", 10 if vertical else 15)
    margin = sub.get("margin_v", 70 if vertical else 20)
    return (f"FontName={font},Fontsize={size},Bold=1,PrimaryColour=&H00FFFFFF,"
            f"OutlineColour=&H00000000,BackColour=&H80000000,BorderStyle=1,Outline=1.3,"
            f"Shadow=0.6,MarginV={margin},Alignment=2")


def render(project, script: dict, narr: dict[str, float], preview: bool = False) -> dict:
    fmt = script["format"]
    w, h, fps = fmt["width"], fmt["height"], fmt["fps"]
    if preview:                                   # fast low-res check render
        w, h = (w // 3) // 2 * 2, (h // 3) // 2 * 2
    build = project.build_dir
    (build / "scenes").mkdir(parents=True, exist_ok=True)
    project.output_dir.mkdir(parents=True, exist_ok=True)
    log = build / "ffmpeg.log"
    log.write_text("", encoding="utf-8")

    timeline = build_timeline(script, narr)
    total = timeline["total"]

    # 1-2. per-scene clips (cached)
    clips = []
    for sc_def, sc in zip(script["scenes"], timeline["scenes"]):
        img = project.dir / sc_def["visual"]
        motion = sc_def.get("motion", "zoom_in")
        key = sha1(img, motion, sc["duration"], w, h, fps, preview, MOTION_ZOOM)
        clip = build / "scenes" / f"{sc['id']}_{key}.mp4"
        if not clip.exists():
            print(f"  clip {sc['id']} ({sc['duration']:.2f}s, {motion})")
            tmp = clip.with_name("_tmp_" + clip.name)
            render_clip(img, motion, sc["duration"], w, h, fps, tmp, preview, log)
            os.replace(tmp, clip)
        clips.append(clip)

    # 3. narration track + subtitles
    narr_track = build / "narration_track.wav"
    has_voice = build_narration_track(project, timeline, narr_track, log)
    cues = []
    for sc_def, sc in zip(script["scenes"], timeline["scenes"]):
        if sc["speech_duration"] > 0:
            cues += cues_for(sc_def["narration"], sc["speech_start"], sc["speech_duration"])
    srt = build / "subs.srt"
    write_srt(cues, srt)

    # 4. compose
    inputs = []
    for c in clips:
        inputs += ["-i", str(c)]
    graph, prev = [], "0:v"
    for i, sc in enumerate(timeline["scenes"][1:], 1):
        graph.append(f"[{prev}][{i}:v]xfade=transition={sc['transition_in']}:"
                     f"duration={sc['transition_in_duration']:.4f}:offset={sc['start']:.4f}[x{i}]")
        prev = f"x{i}"
    vchain = f"[{prev}]"
    burn = (script.get("subtitles") or {}).get("burn", True) and cues
    if burn:
        # Relative filename + cwd=build sidesteps Windows drive-letter escaping.
        style = _subtitle_style(script, w, h)
        vchain += f"subtitles=subs.srt:force_style='{style}',"
    graph.append(vchain + "format=yuv420p[vout]")

    a_idx = len(clips)
    music = script.get("music")
    if has_voice:
        inputs += ["-i", str(narr_track)]
    if music:
        inputs += ["-stream_loop", "-1", "-i", str(project.dir / music["file"])]
    m_idx = a_idx + (1 if has_voice else 0)
    fade_out = max(total - 3.0, 0)
    if music:
        vol = float(music.get("volume", 0.25))
        graph.append(f"[{m_idx}:a]aresample=48000,aformat=channel_layouts=stereo,"
                     f"atrim=0:{total:.3f},volume={vol},afade=t=in:d=1.5,"
                     f"afade=t=out:st={fade_out:.3f}:d=3[mus]")
    if has_voice:
        graph.append(f"[{a_idx}:a]aformat=channel_layouts=stereo[voice]")
    if has_voice and music:
        graph.append("[voice]asplit=2[v1][vkey]")
        graph.append("[mus][vkey]sidechaincompress=threshold=0.02:ratio=6:attack=30:release=600[duck]")
        graph.append("[v1][duck]amix=inputs=2:normalize=0[mix]")
        amix = "[mix]"
    else:
        amix = "[voice]" if has_voice else ("[mus]" if music else None)
    if amix:
        graph.append(f"{amix}loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000[aout]")

    out = project.output_dir / (f"{project.id}_preview.mp4" if preview else f"{project.id}.mp4")
    tmp_out = out.with_name("_tmp_" + out.name)
    args = [*inputs, "-filter_complex", ";".join(graph), "-map", "[vout]"]
    if amix:
        args += ["-map", "[aout]", "-c:a", "aac", "-b:a", "192k", "-ar", "48000"]
    args += ["-c:v", "libx264", "-preset", "ultrafast" if preview else "medium",
             "-crf", "28" if preview else "20", "-pix_fmt", "yuv420p", "-r", str(fps),
             "-t", f"{total:.3f}", "-movflags", "+faststart", str(tmp_out)]
    print(f"  composing {len(clips)} scenes, {total:.1f}s -> {out.name}")
    run_ffmpeg(args, cwd=build, log=log)
    os.replace(tmp_out, out)

    if not preview:
        (project.output_dir / f"{project.id}.srt").write_text(srt.read_text(encoding="utf-8"),
                                                             encoding="utf-8")
    meta = {
        "project": project.id, "mode": "preview" if preview else "final",
        "output": out.name, "width": w, "height": h, "fps": fps,
        "duration": total, "timeline": timeline,
        "music": music, "voice": script.get("voice"),
        "ffmpeg": subprocess.run([ffmpeg_bin(), "-version"], capture_output=True,
                                 text=True).stdout.splitlines()[0],
        "host": platform.platform(),
    }
    write_json(project.output_dir / ("render_preview.json" if preview else "render.json"), meta)
    return meta


def acquire_lock(project) -> Path:
    project.build_dir.mkdir(parents=True, exist_ok=True)
    lock = project.build_dir / ".render.lock"
    try:
        fd = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        os.write(fd, str(os.getpid()).encode())
        os.close(fd)
    except FileExistsError:
        raise StudioError(f"{project.id} is already rendering (delete {lock} if that's stale).")
    return lock


__all__ = ["render", "build_timeline", "acquire_lock", "media_duration"]
