"""Per-scene compositor: one FFmpeg pass per scene, cached by content hash.

  background  image  - eased camera move (12 motions) with cover or blurred-fill framing
              video  - licensed footage, trimmed/looped/speed-adjusted
              color  - animated two-colour gradient (procedural)
              chart  - procedural chart on a gradient
  look        grade (warm/cool/mono/sepia/teal_orange/faded), vignette, grain, letterbox
  layers      text (Pillow-rendered cards), image overlays, animated charts;
              each with timing, position and fade/slide animation
"""
from __future__ import annotations

import os
from pathlib import Path

from .graphics import render_chart, text_card
from .util import StudioError, probe, run_ffmpeg, sha1

SCENE_VERSION = 3
ZOOM = 0.12
AUTO_MOTIONS = ["zoom_in", "pan_right", "drift_tl", "zoom_out", "push_left", "pan_up",
                "drift_br", "pan_left", "push_right", "pan_down"]
GRADE = {
    "warm": "colorbalance=rs=0.06:gs=0.01:bs=-0.06:rm=0.04:bm=-0.04,eq=saturation=1.05",
    "cool": "colorbalance=rs=-0.05:bs=0.06:rm=-0.03:bm=0.04",
    "mono": "hue=s=0,eq=contrast=1.08",
    "sepia": "colorchannelmixer=.393:.769:.189:0:.349:.686:.168:0:.272:.534:.131,eq=contrast=1.05",
    "teal_orange": "colorbalance=rs=-0.08:gs=0.02:bs=0.10:rh=0.08:gh=0.02:bh=-0.08,eq=saturation=1.1",
    "faded": "curves=all='0/0.08 0.5/0.5 1/0.94',eq=saturation=0.85",
}
POSITIONS = {   # anchor fractions (x, y) of the layer's centre
    "center": (0.5, 0.5), "title": (0.5, 0.42), "lower_third": (0.5, 0.80), "top": (0.5, 0.14),
    "upper_left": (0.27, 0.16), "upper_right": (0.73, 0.16), "bottom_left": (0.27, 0.84),
    "bottom_right": (0.73, 0.84), "left": (0.28, 0.5), "right": (0.72, 0.5),
}
STYLE_POS = {"title": "title", "kicker": "top", "caption": "lower_third", "quote": "center",
             "stat": "center", "label": "upper_left", "source": "bottom_right"}


def resolve_motions(scenes: list[dict]) -> list[str]:
    """'auto' picks a varied, deterministic camera move that differs from its neighbours."""
    out, prev = [], None
    for i, sc in enumerate(scenes):
        m = sc["background"].get("motion", "auto")
        if m == "auto":
            k = i
            m = AUTO_MOTIONS[k % len(AUTO_MOTIONS)]
            while m == prev:
                k += 1
                m = AUTO_MOTIONS[k % len(AUTO_MOTIONS)]
        out.append(m)
        prev = m
    return out


def _zoompan(motion: str, frames: int, w: int, h: int, fps: int, per_frame: bool = False) -> str:
    """Eased camera move over `frames`. per_frame=True for video input (d=1)."""
    N = max(frames - 1, 1)
    s = f"(1-cos(PI*on/{N}))/2"                        # ease-in-out progress 0..1
    z = ZOOM
    cx, cy = "iw/2-(iw/zoom/2)", "ih/2-(ih/zoom/2)"
    fx, fy = "(iw-iw/zoom)", "(ih-ih/zoom)"
    table = {
        "zoom_in":    (f"1+{z}*{s}", cx, cy),
        "zoom_out":   (f"{1 + z}-{z}*{s}", cx, cy),
        "pan_left":   (f"{1 + z}", f"{fx}*(1-{s})", cy),
        "pan_right":  (f"{1 + z}", f"{fx}*{s}", cy),
        "pan_up":     (f"{1 + z}", cx, f"{fy}*(1-{s})"),
        "pan_down":   (f"{1 + z}", cx, f"{fy}*{s}"),
        "drift_tl":   (f"{1 + z * 0.6}+{z * 0.4}*{s}", f"{fx}*(0.85-0.7*{s})", f"{fy}*(0.85-0.7*{s})"),
        "drift_br":   (f"{1 + z * 0.6}+{z * 0.4}*{s}", f"{fx}*(0.15+0.7*{s})", f"{fy}*(0.15+0.7*{s})"),
        "push_left":  (f"1+{z * 1.3}*{s}", f"{fx}*(0.7-0.4*{s})", cy),
        "push_right": (f"1+{z * 1.3}*{s}", f"{fx}*(0.3+0.4*{s})", cy),
        "static":     ("1", "0", "0"),
    }
    zz, xx, yy = table[motion]
    return f"zoompan=z='{zz}':x='{xx}':y='{yy}':d={1 if per_frame else frames}:s={w}x{h}:fps={fps}"


def _media_aspect(path: Path) -> float:
    v = next(s for s in probe(path)["streams"] if s["codec_type"] == "video")
    return v["width"] / v["height"]


def _framing(src_aspect: float, w: int, h: int, fit: str) -> str:
    if fit == "auto":
        fit = "contain_blur" if abs(src_aspect / (w / h) - 1) > 0.28 else "cover"
    return fit


def _fit_chain(label_in: str, label_out: str, W: int, H: int, fit: str) -> list[str]:
    """Scale to W x H by cover-crop, or contain over a blurred, darkened copy."""
    if fit == "cover":
        return [f"[{label_in}]scale={W}:{H}:force_original_aspect_ratio=increase:flags=lanczos,"
                f"crop={W}:{H},setsar=1[{label_out}]"]
    return [f"[{label_in}]split=2[{label_out}_a][{label_out}_b]",
            f"[{label_out}_a]scale={W // 4}:{H // 4}:force_original_aspect_ratio=increase,crop={W // 4}:{H // 4},"
            f"gblur=sigma=12,eq=brightness=-0.18:saturation=0.7,scale={W}:{H},setsar=1[{label_out}_bg]",
            f"[{label_out}_b]scale={int(W * 0.94) // 2 * 2}:{int(H * 0.94) // 2 * 2}:"
            f"force_original_aspect_ratio=decrease:flags=lanczos,setsar=1[{label_out}_fg]",
            f"[{label_out}_bg][{label_out}_fg]overlay=(W-w)/2:(H-h)/2[{label_out}]"]


def _layer_xy(layer: dict, lw: int, lh: int, w: int, h: int) -> tuple[int, int]:
    pos = layer.get("position") or STYLE_POS.get(layer.get("style", ""), "center")
    if isinstance(pos, dict):
        ax, ay = float(pos.get("x", 0.5)), float(pos.get("y", 0.5))
    elif pos in POSITIONS:
        ax, ay = POSITIONS[pos]
    else:
        raise StudioError(f"Unknown layer position {pos!r}")
    x = min(max(int(ax * w - lw / 2), int(0.03 * w)), w - lw - int(0.03 * w))
    y = min(max(int(ay * h - lh / 2), int(0.04 * h)), h - lh - int(0.04 * h))
    return x, y


def render_scene(project, sc: dict, motion: str, dur: float, w: int, h: int, fps: int,
                 out_dir: Path, log: Path, preview: bool) -> Path:
    """Render one scene to an MP4 clip (cached)."""
    bg = sc["background"]
    files = []
    if bg["type"] in ("image", "video"):
        files.append(project.path(bg["src"]))
    files += [project.path(l["src"]) for l in sc.get("layers", []) if l["type"] == "image"]
    key = sha1(SCENE_VERSION, sc["background"], sc.get("layers"), sc.get("look"), motion, round(dur, 4),
               w, h, fps, preview, *files)
    clip = out_dir / f"{sc['id']}_{key}.mp4"
    if clip.exists():
        return clip
    work = out_dir / f"_work_{sc['id']}"
    work.mkdir(parents=True, exist_ok=True)
    frames = round(dur * fps)
    inputs, graph = [], []
    W2, H2 = w * 2, h * 2                                  # oversample for smooth motion

    # -- background ----------------------------------------------------------
    if bg["type"] == "image":
        src = project.path(bg["src"])
        fit = _framing(_media_aspect(src), w, h, bg.get("fit", "auto"))
        inputs += ["-i", str(src)]
        graph += _fit_chain("0:v", "bgfit", W2, H2, fit)
        graph.append(f"[bgfit]{_zoompan(motion, frames, w, h, fps)},format=yuv420p[bg0]")
    elif bg["type"] == "video":
        src = project.path(bg["src"])
        fit = _framing(_media_aspect(src), w, h, bg.get("fit", "auto"))
        speed = float(bg.get("speed", 1.0))
        inputs += ["-ss", str(float(bg.get("start", 0))), "-stream_loop", "-1", "-i", str(src)]
        graph.append(f"[0:v]setpts=(PTS-STARTPTS)/{speed},fps={fps},trim=end_frame={frames},setpts=PTS-STARTPTS[vraw]")
        graph += _fit_chain("vraw", "bg0x", w, h, fit)
        if motion in ("zoom_in", "zoom_out", "push_left", "push_right"):
            graph.append(f"[bg0x]scale={W2}:{H2},{_zoompan(motion, frames, w, h, fps, per_frame=True)},"
                         "format=yuv420p[bg0]")
        else:
            graph.append("[bg0x]format=yuv420p[bg0]")
    else:                                                  # color / chart backgrounds
        c0 = bg.get("color", "#0d1017").lstrip("#")
        c1 = bg.get("color2", "#1f2a3a").lstrip("#")
        inputs += ["-f", "lavfi", "-i", f"gradients=s={w}x{h}:c0=0x{c0}:c1=0x{c1}:x0=0:y0=0:x1={w}:y1={h}"
                   f":speed=0.006:rate={fps}:duration={dur + 1:.3f}"]
        graph.append(f"[0:v]trim=end_frame={frames},format=yuv420p[bg0]")
        if bg["type"] == "chart":
            sc = dict(sc, layers=[{"type": "chart", "chart": bg["chart"], "box": bg.get("box"),
                                   "start": bg.get("start", 0.3), "animate": "fade"}] + list(sc.get("layers", [])))

    # -- look ----------------------------------------------------------------
    look = sc.get("look") or {}
    chain = []
    if look.get("grade") and look["grade"] != "none":
        chain.append(GRADE[look["grade"]])
    if look.get("vignette", True):
        chain.append("vignette=angle=PI/5")
    if look.get("grain"):
        chain.append(f"noise=alls={int(float(look['grain']) * 20)}:allf=t")
    if look.get("letterbox"):
        bar = int(h * 0.12)
        chain.append(f"drawbox=x=0:y=0:w=iw:h={bar}:color=black:t=fill,"
                     f"drawbox=x=0:y=ih-{bar}:w=iw:h={bar}:color=black:t=fill")
    graph.append(f"[bg0]{','.join(chain) if chain else 'null'}[base]")

    # -- layers --------------------------------------------------------------
    cur = "base"
    for i, layer in enumerate(sc.get("layers", [])):
        idx = len([a for a in inputs if a == "-i"])
        st = float(layer.get("start", 0.4))
        et = float(layer.get("end", dur - 0.25)) if layer.get("end") is not None else dur - 0.25
        if et < 0:
            et = dur + et
        et = min(et, dur)
        fd = min(0.5, max(0.05, (et - st) / 4))
        anim = layer.get("animate", "fade")
        if layer["type"] in ("text", "image"):
            png = work / f"layer{i}.png"
            if layer["type"] == "text":
                lw, lh = text_card(layer["text"], layer.get("style", "caption"), w, h, png, panel=layer.get("panel"))
            else:
                from PIL import Image
                with Image.open(project.path(layer["src"])) as im:
                    tw = int(w * float(layer.get("width", 0.35)))
                    im = im.convert("RGBA")
                    im = im.resize((tw, max(2, int(im.height * tw / im.width))), Image.LANCZOS)
                    im.save(png)
                    lw, lh = im.size
            inputs += ["-loop", "1", "-framerate", str(fps), "-t", f"{dur:.3f}", "-i", png.name]
            prep = f"[{idx}:v]format=rgba"
        else:                                              # chart
            box = layer.get("box") or {"x": 0.08, "y": 0.1, "w": 0.84, "h": 0.8}
            lw, lh = int(w * box["w"]) // 2 * 2, int(h * box["h"]) // 2 * 2
            mov = work / f"layer{i}.mov"
            anim_d = float(layer.get("chart", {}).get("duration", 2.4))
            render_chart(layer["chart"], lw, lh, fps, anim_d, mov)
            inputs += ["-i", mov.name]
            hold = max(0.0, dur - st - anim_d + 0.5)
            prep = f"[{idx}:v]format=rgba,tpad=stop_mode=clone:stop_duration={hold:.3f}"
            layer = dict(layer, position={"x": box["x"] + box["w"] / 2, "y": box["y"] + box["h"] / 2})
        x, y = _layer_xy(layer, lw, lh, w, h)
        if anim != "none":
            if layer["type"] == "chart":
                prep += f",fade=t=in:st=0:d={fd:.3f}:alpha=1,fade=t=out:st={et - st - fd:.3f}:d={fd:.3f}:alpha=1"
            else:
                prep += f",fade=t=in:st={st:.3f}:d={fd:.3f}:alpha=1,fade=t=out:st={et - fd:.3f}:d={fd:.3f}:alpha=1"
        if layer["type"] == "chart":
            prep += f",setpts=PTS+{st:.3f}/TB"
        graph.append(f"{prep}[l{i}]")
        p = f"pow(1-clip((t-{st:.3f})/0.7,0,1),3)"
        xe = f"{x}-{int(0.06 * w)}*{p}" if anim == "slide_left" else str(x)
        ye = f"{y}+{int(0.05 * h)}*{p}" if anim == "slide_up" else str(y)
        graph.append(f"[{cur}][l{i}]overlay=x='{xe}':y='{ye}':eval=frame:eof_action=pass:"
                     f"enable='between(t,{st:.3f},{et:.3f})'[c{i}]")
        cur = f"c{i}"
    graph.append(f"[{cur}]format=yuv420p,trim=end_frame={frames}[vout]")

    tmp = clip.with_name("_tmp_" + clip.name)
    run_ffmpeg([*inputs, "-filter_complex", ";".join(graph), "-map", "[vout]", "-frames:v", str(frames),
                "-an", "-c:v", "libx264", "-preset", "ultrafast" if preview else "veryfast", "-crf", "16",
                "-r", str(fps), str(tmp)], cwd=work, log=log)
    os.replace(tmp, clip)
    for f in work.iterdir():
        f.unlink()
    work.rmdir()
    return clip
