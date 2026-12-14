"""Build the 60-second proof-of-concept project: "The Golden Record".

Everything is generated here, so every asset is owned outright:
  - visuals: procedural illustrations drawn with Pillow
  - music:   procedural ambient pad synthesised with numpy
  - voice:   CMU Flite via FFmpeg (draft-quality, permissive licence)
Requires: pip install pillow numpy
"""
from __future__ import annotations

import math
import random
import wave
from pathlib import Path

from . import db
from .project import FORMATS, Project
from .util import StudioError, write_json

W, H = 2560, 1440

SCENES = [
    ("s01", "title", "zoom_in",
     "In nineteen seventy-seven, two spacecraft left Earth carrying something unusual: "
     "a message for anyone, or anything, that might one day find it."),
    ("s02", "launch", "pan_right",
     "Voyager 2 launched in August. Voyager 1 followed in September. "
     "Their mission was to explore the giant outer planets."),
    ("s03", "record", "zoom_in",
     "Fixed to each probe is a gold-plated copper record, twelve inches across, "
     "built to survive for an extraordinarily long time."),
    ("s04", "waves", "pan_left",
     "It holds spoken greetings in fifty-five languages, the sounds of our planet, "
     "music from many cultures, and more than one hundred images."),
    ("s05", "cover", "zoom_out",
     "Diagrams engraved on its cover explain how to play it, and where in the galaxy it came from."),
    ("s06", "probe", "pan_right",
     "Decades later, both spacecraft crossed into interstellar space: "
     "the first human-made objects known to do so."),
    ("s07", "dot", "zoom_in",
     "They will drift among the stars long after us. "
     "The record is a portrait of who we were, sent out into the dark."),
]

SOURCES = {
    "sources": [
        {"id": "nasa-golden-record", "citation": "NASA Science, 'Voyager Golden Record'",
         "url": "https://science.nasa.gov/mission/voyager/voyager-golden-record/"},
        {"id": "nasa-voyager", "citation": "NASA Science, 'Voyager' mission overview",
         "url": "https://science.nasa.gov/mission/voyager/"},
        {"id": "nasa-interstellar", "citation": "NASA JPL (2018), 'NASA's Voyager 2 Probe Enters Interstellar Space'",
         "url": "https://www.jpl.nasa.gov/news/nasas-voyager-2-probe-enters-interstellar-space"},
    ],
    "claims": [
        {"id": "c-launch", "text": "Voyager 2 launched in August 1977; Voyager 1 in September 1977",
         "evidence": [{"source": "nasa-voyager", "quote": "Voyager 2 launched on Aug. 20, 1977 ... Voyager 1 "
                       "launched on Sept. 5, 1977", "locator": "mission overview"}]},
        {"id": "c-record", "text": "Each probe carries a 12-inch gold-plated copper record",
         "evidence": [{"source": "nasa-golden-record", "quote": "12-inch gold-plated copper disks",
                       "locator": "page text"}]},
        {"id": "c-contents", "text": "Greetings in 55 languages, sounds, music and 115 images",
         "evidence": [{"source": "nasa-golden-record", "quote": "spoken greetings in 55 languages ... "
                       "115 images", "locator": "page text"}]},
        {"id": "c-interstellar", "text": "Both probes reached interstellar space (2012, 2018)",
         "evidence": [{"source": "nasa-interstellar", "quote": "Voyager 2 ... has exited the heliosphere",
                       "locator": "press release"}]},
    ],
    "notes": "Milestone-1 sample. Quotes are summarised; the owner must re-verify before setting status to 'verified'.",
}
SCENE_CLAIMS = {"s02": ["c-launch"], "s03": ["c-record"], "s04": ["c-contents"], "s06": ["c-interstellar"]}


# ---------------------------------------------------------------- visuals ----
def _need(mod):
    try:
        return __import__(mod)
    except ImportError:
        raise StudioError(f"The sample generator needs '{mod}'. Run: pip install pillow numpy")


def _font(size, bold=False):
    from PIL import ImageFont
    names = (["DejaVuSerif-Bold.ttf", "georgiab.ttf", "timesbd.ttf"] if bold
             else ["DejaVuSerif.ttf", "georgia.ttf", "times.ttf"])
    for n in names:
        try:
            return ImageFont.truetype(n, size)
        except OSError:
            continue
    return ImageFont.load_default(size)


def _sky(top, bottom, rng, stars=1400):
    import numpy as np
    from PIL import Image
    t = np.linspace(0, 1, H)[:, None, None]
    grad = (np.array(top)[None, None] * (1 - t) + np.array(bottom)[None, None] * t)
    img = np.repeat(grad, W, axis=1)
    # faint nebula: low-frequency noise blobs
    small = rng.random((9, 16, 3))
    neb = np.array(Image.fromarray((small * 255).astype("uint8")).resize((W, H), Image.BICUBIC)) / 255.0
    img = img + (neb - 0.5) * np.array([18, 10, 30])
    img = Image.fromarray(np.clip(img, 0, 255).astype("uint8"))
    from PIL import ImageDraw
    d = ImageDraw.Draw(img)
    for _ in range(stars):
        x, y = rng.integers(0, W), rng.integers(0, H)
        b = int(rng.integers(90, 256))
        r = 1 if rng.random() > 0.04 else 2
        d.ellipse([x - r, y - r, x + r, y + r], fill=(b, b, min(255, b + 20)))
    return img


def _glow(img, xy, radius, color, strength=1.0):
    import numpy as np
    from PIL import Image
    arr = np.asarray(img).astype("float32")
    yy, xx = np.mgrid[0:H, 0:W]
    dist = np.sqrt((xx - xy[0]) ** 2 + (yy - xy[1]) ** 2)
    g = np.exp(-(dist / radius) ** 2)[..., None] * np.array(color) * strength
    return Image.fromarray(np.clip(arr + g, 0, 255).astype("uint8"))


def _vignette(img):
    import numpy as np
    from PIL import Image
    arr = np.asarray(img).astype("float32")
    yy, xx = np.mgrid[0:H, 0:W]
    r = np.sqrt(((xx - W / 2) / (W / 2)) ** 2 + ((yy - H / 2) / (H / 2)) ** 2)
    v = np.clip(1.15 - 0.45 * r ** 2, 0.35, 1)[..., None]
    return Image.fromarray(np.clip(arr * v, 0, 255).astype("uint8"))


def _disc(d, cx, cy, r, engraved=False):
    gold = [(212, 175, 55), (184, 146, 40), (232, 197, 90), (160, 124, 30)]
    d.ellipse([cx - r - 8, cy - r - 8, cx + r + 8, cy + r + 8], fill=(60, 45, 15))
    for i, rr in enumerate(range(r, int(r * 0.2), -6)):
        d.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], outline=None,
                  fill=gold[i % 4] if not engraved else (196 - i % 3 * 12, 160 - i % 3 * 10, 50))
    d.ellipse([cx - r * 0.2, cy - r * 0.2, cx + r * 0.2, cy + r * 0.2], fill=(120, 90, 25))
    d.ellipse([cx - 14, cy - 14, cx + 14, cy + 14], fill=(15, 12, 10))


def draw(kind: str, rng):
    from PIL import ImageDraw
    if kind == "title":
        img = _sky((4, 6, 22), (14, 10, 40), rng)
        img = _glow(img, (W / 2, H * 0.42), 520, (90, 70, 30), 0.9)
        d = ImageDraw.Draw(img)
        f1, f2 = _font(170, True), _font(58)
        for text, f, y, col in [("THE GOLDEN RECORD", f1, H * 0.36, (236, 205, 120)),
                                ("A message for the stars", f2, H * 0.36 + 230, (210, 210, 225))]:
            tw = d.textlength(text, font=f)
            d.text(((W - tw) / 2, y), text, font=f, fill=col)
    elif kind == "launch":
        img = _sky((8, 12, 40), (70, 40, 60), rng, 700)
        img = _glow(img, (W * 0.55, H * 0.98), 600, (200, 120, 40), 1.1)
        d = ImageDraw.Draw(img)
        x = W * 0.55
        d.polygon([(x - 30, H * 0.30), (x, H * 0.18), (x + 30, H * 0.30)], fill=(225, 225, 230))
        d.rectangle([x - 30, H * 0.30, x + 30, H * 0.72], fill=(235, 235, 240))
        for sx in (-75, 45):
            d.rectangle([x + sx, H * 0.50, x + sx + 30, H * 0.74], fill=(210, 210, 215))
        d.polygon([(x - 50, H * 0.74), (x, H * 1.02), (x + 50, H * 0.74)], fill=(255, 200, 90))
        d.polygon([(x - 25, H * 0.74), (x, H * 0.92), (x + 25, H * 0.74)], fill=(255, 245, 210))
        d.rectangle([0, H * 0.93, W, H], fill=(10, 8, 12))
        img = _glow(img, (x, H * 0.8), 160, (255, 180, 80), 0.8)
    elif kind == "record":
        img = _sky((6, 6, 14), (16, 12, 24), rng, 500)
        img = _glow(img, (W / 2, H / 2), 700, (80, 60, 20), 0.8)
        d = ImageDraw.Draw(img)
        _disc(d, W / 2, H / 2, 560)
    elif kind == "waves":
        img = _sky((10, 8, 26), (26, 14, 40), rng, 600)
        d = ImageDraw.Draw(img)
        for k in range(7):
            pts, amp, freq = [], 60 + k * 18, 0.004 + k * 0.0011
            for x in range(0, W, 6):
                env = math.sin(math.pi * x / W)
                y = H / 2 + (k - 3) * 85 + amp * env * math.sin(x * freq + k) * math.cos(x * 0.0009 * (k + 1))
                pts.append((x, y))
            col = (200 + k * 7, 160 + k * 10, 70 + k * 15)
            d.line(pts, fill=col, width=4)
        img = _glow(img, (W / 2, H / 2), 600, (60, 45, 20), 0.7)
    elif kind == "cover":
        img = _sky((8, 8, 16), (18, 16, 24), rng, 300)
        d = ImageDraw.Draw(img)
        cx, cy, r = W / 2, H / 2, 580
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(176, 142, 52), outline=(220, 190, 100), width=10)
        line = (90, 66, 20)
        # pulsar-map style radial lines from an off-centre point
        px, py = cx + 140, cy + 160
        for i in range(14):
            ang = i * 2 * math.pi / 14 + 0.3
            length = 180 + (i * 97 % 230)
            d.line([(px, py), (px + length * math.cos(ang), py + length * math.sin(ang))], fill=line, width=5)
            ex, ey = px + length * math.cos(ang), py + length * math.sin(ang)
            for t in range(4):
                d.line([(ex - 6 * t, ey - 10), (ex - 6 * t, ey + 10)], fill=line, width=3)
        d.line([(px, py), (px + 420, py)], fill=line, width=6)
        # stylus / disc diagrams
        d.ellipse([cx - 470, cy - 430, cx - 170, cy - 130], outline=line, width=6)
        d.ellipse([cx - 330, cy - 290, cx - 310, cy - 270], fill=line)
        d.line([(cx - 450, cy - 470), (cx - 230, cy - 230)], fill=line, width=6)
        d.ellipse([cx + 180, cy - 430, cx + 230, cy - 380], outline=line, width=6)
        d.ellipse([cx + 300, cy - 430, cx + 350, cy - 380], outline=line, width=6)
        d.line([(cx + 230, cy - 405), (cx + 300, cy - 405)], fill=line, width=5)
    elif kind == "probe":
        img = _sky((2, 3, 12), (12, 6, 26), rng, 1800)
        # heliopause arc
        d = ImageDraw.Draw(img)
        for i in range(30):
            c = (60 + i, 90 + i * 2, 160 + i * 2)
            d.arc([-W * 0.6 + i * 3, -H * 0.5, W * 0.62 + i * 3, H * 1.5], 300, 60, fill=c, width=2)
        x, y = W * 0.62, H * 0.5
        d.ellipse([x - 170, y - 170, x + 170, y + 170], fill=(220, 220, 228))
        d.ellipse([x - 140, y - 140, x + 140, y + 140], fill=(190, 190, 200))
        d.rectangle([x - 60, y + 150, x + 60, y + 250], fill=(150, 130, 70))
        d.line([(x + 40, y + 200), (x + 560, y + 330)], fill=(200, 200, 210), width=8)
        d.line([(x - 40, y + 220), (x - 420, y + 480)], fill=(200, 200, 210), width=8)
        d.ellipse([x - 25, y + 175, x + 25, y + 225], fill=(212, 175, 55))
        img = _glow(img, (W * 0.1, H * 0.2), 300, (250, 230, 180), 0.5)
    elif kind == "dot":
        img = _sky((0, 0, 4), (6, 4, 12), rng, 900)
        img = _glow(img, (W * 0.2, H * 0.2), 900, (90, 70, 50), 0.6)
        d = ImageDraw.Draw(img)
        for i in range(6):
            x0 = W * (0.15 + i * 0.12)
            d.polygon([(x0, 0), (x0 + 60, 0), (x0 + 380, H), (x0 + 300, H)],
                      fill=(40 + i * 4, 32 + i * 3, 30))
        img = _glow(img, (W * 0.62, H * 0.58), 18, (120, 170, 255), 1.6)
        d = ImageDraw.Draw(img)
        d.ellipse([W * 0.62 - 5, H * 0.58 - 5, W * 0.62 + 5, H * 0.58 + 5], fill=(170, 200, 255))
    else:
        raise ValueError(kind)
    return _vignette(img)


# ------------------------------------------------------------------ music ----
def make_music(path: Path, seconds: float = 75.0, sr: int = 44100) -> None:
    import numpy as np
    rng = np.random.default_rng(7)
    n = int(seconds * sr)
    t = np.arange(n) / sr
    out = np.zeros((n, 2))
    # A minor - F - C - G, 6 s per chord, soft detuned partials
    chords = [[57, 60, 64, 69], [53, 57, 60, 65], [48, 55, 60, 64], [55, 59, 62, 67]]
    seg = 6.0
    for k in range(int(seconds / seg) + 1):
        start = int(k * seg * sr)
        length = int((seg + 3.0) * sr)              # overlap for smooth crossfades
        if start >= n:
            break
        tt = np.arange(min(length, n - start)) / sr
        env = np.minimum(1, tt / 2.2) * np.clip((seg + 3.0 - tt) / 3.0, 0, 1)
        for midi in chords[k % 4]:
            f = 440 * 2 ** ((midi - 69) / 12)
            for det, pan in [(-0.12, 0.3), (0.12, 0.7)]:
                ph = rng.random() * 6.28
                wave_ = (np.sin(2 * np.pi * (f + det) * tt + ph)
                         + 0.25 * np.sin(2 * np.pi * 2 * (f + det) * tt + ph)
                         + 0.08 * np.sin(2 * np.pi * 3 * (f + det) * tt))
                s = wave_ * env * 0.05
                out[start:start + len(tt), 0] += s * (1 - pan)
                out[start:start + len(tt), 1] += s * pan
        root = 440 * 2 ** ((chords[k % 4][0] - 12 - 69) / 12)
        out[start:start + len(tt)] += (np.sin(2 * np.pi * root * tt) * env * 0.08)[:, None]
    # slow shimmer and a simple reverb tail (exponential-noise impulse via FFT)
    out *= (0.85 + 0.15 * np.sin(2 * np.pi * 0.07 * t))[:, None]
    ir_len = int(2.5 * sr)
    for ch in range(2):
        ir = rng.standard_normal(ir_len) * np.exp(-np.arange(ir_len) / (0.6 * sr))
        ir[0] = 1.0
        m = n + ir_len
        size = 1 << (m - 1).bit_length()
        wet = np.fft.irfft(np.fft.rfft(out[:, ch], size) * np.fft.rfft(ir, size), size)[:n]
        out[:, ch] = 0.6 * out[:, ch] + 0.4 * wet / (np.abs(wet).max() + 1e-9) * np.abs(out[:, ch]).max()
    fade = int(3 * sr)
    out[:fade] *= np.linspace(0, 1, fade)[:, None]
    out[-fade:] *= np.linspace(1, 0, fade)[:, None]
    out = out / (np.abs(out).max() + 1e-9) * 0.8
    pcm = (out * 32767).astype("<i2")
    path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(sr)
        w.writeframes(pcm.tobytes())


# ----------------------------------------------------------------- driver ----
def _owned(p: Project, rel: str, kind: str) -> dict:
    from .util import now_iso, sha256_file
    return {"path": rel, "type": kind, "source": "generated", "generator": "studio/sample.py",
            "license": "Owned (generated in-house)", "commercial_use": True, "retrieved_at": now_iso(),
            "sha256": sha256_file(p.dir / rel), "attribution_required": False}


def make_sample(pid: str) -> None:
    _need("PIL"); np = _need("numpy")
    p = Project(pid)
    with db.connect() as conn:
        if not conn.execute("SELECT 1 FROM projects WHERE id=?", (pid,)).fetchone():
            db.create_project(conn, pid, "The Golden Record", "space-stories", "long")
    p.scaffold("The Golden Record", "long")
    rng = np.random.default_rng(42)
    random.seed(42)
    assets = []
    for sid, kind, motion, _ in SCENES:
        rel = f"assets/visuals/{sid}.png"
        print(f"  drawing {rel} ({kind})")
        draw(kind, rng).save(p.dir / rel, optimize=True)
        assets.append(_owned(p, rel, "image"))
    music_rel = "assets/music/ambient_pad.wav"
    print(f"  synthesising {music_rel}")
    make_music(p.dir / music_rel)
    assets.append(_owned(p, music_rel, "music"))
    write_json(p.assets_path, {"assets": assets})
    write_json(p.sources_path, SOURCES)
    for c in SOURCES["claims"]:
        c.setdefault("status", "unverified")
    write_json(p.script_path, {
        "id": pid, "title": "The Golden Record", "kind": "long", "series": "space-stories",
        "format": FORMATS["long"],
        "voice": {"provider": "deepgram", "voice": "aura-2-orion-en", "preview_provider": "flite",
                  "tempo": 0.98},
        "music": {"file": music_rel, "volume": 0.35},
        "transition": {"type": "fade", "duration": 0.8},
        "subtitles": {"burn": True},
        "scenes": [{"id": sid, "visual": f"assets/visuals/{sid}.png", "motion": motion,
                    "claims": SCENE_CLAIMS.get(sid, []),
                    "narration": text, **({"transition": "fadeblack"} if sid == "s07" else {})}
                   for sid, kind, motion, text in SCENES],
    })
    print(f"Sample project ready at {p.dir}")
