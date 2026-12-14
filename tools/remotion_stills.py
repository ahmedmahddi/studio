"""Render review stills of a Remotion edit plan (one frame per shot, or at given times).

    python tools/remotion_stills.py <project> [--plan cinematic.json] [--at 1.5 7.2 ...] [--out DIR]

Uses the preview voice timing; writes JPEGs plus a contact sheet. For layout checks only.
"""
from __future__ import annotations

import argparse
import os
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from studio import remotion_bridge as rb  # noqa: E402
from studio.project import Project  # noqa: E402
from studio.util import read_json, write_json  # noqa: E402


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("project")
    ap.add_argument("--plan", default="cinematic.json")
    ap.add_argument("--at", type=float, nargs="*", help="seconds; default: 60%% into every shot")
    ap.add_argument("--out")
    ap.add_argument("--scale", type=float, default=0.5)
    ap.add_argument("--vertical", action="store_true", help="the 9:16 adaptation")
    ap.add_argument("--voice", choices=["preview", "production"], default="preview")
    a = ap.parse_args()
    p = Project(a.project)
    props, _, _ = rb.build_props(p, read_json(p.dir / a.plan), a.voice, None, None,
                                 frame="vertical" if a.vertical else "landscape")
    build = p.build_dir / ("remotion_vertical" if a.vertical else "remotion")
    public = build / "public"
    rb.stage_public(p, props, public)
    props_path = build / "props_stills.json"
    write_json(props_path, props)
    out = Path(a.out) if a.out else p.output_dir / "stills"
    out.mkdir(parents=True, exist_ok=True)
    fps = props["fps"]
    if a.at:
        times = [(f"t{t:05.1f}", t) for t in a.at]
    else:
        times, t0 = [], 0.0
        shots = props["shots"]
        for i, s in enumerate(shots):
            times.append((s["id"], t0 + 0.6 * s["duration"]))
            nxt = shots[i + 1].get("transitionIn") if i + 1 < len(shots) else None
            t0 += s["duration"] - (nxt["duration"] if nxt else 0)
    env = dict(os.environ, REMOTION_DISABLE_TELEMETRY="1")
    chrome = rb.find_browser()
    files = []
    for name, t in times:
        f = out / f"{name}.jpg"
        cmd = [rb._npx(), "remotion", "still", "src/index.ts", "Documentary", str(f), f"--props={props_path}",
               f"--public-dir={public}", f"--frame={int(t * fps)}", f"--scale={a.scale}", "--log=error",
               "--image-format=jpeg"] + ([f"--browser-executable={chrome}"] if chrome else [])
        subprocess.run(cmd, cwd=rb.REMOTION_DIR, check=True, env=env)
        files.append(f)
        print(f"  {name} @ {t:.2f}s -> {f}")
    from PIL import Image, ImageDraw
    ims = [Image.open(f) for f in files]
    w, h = ims[0].size
    cols = 5 if a.vertical else 3
    rows = (len(ims) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * w, rows * (h + 28)), "#0E1116")
    d = ImageDraw.Draw(sheet)
    for i, (im, (name, t)) in enumerate(zip(ims, times)):
        x, y = (i % cols) * w, (i // cols) * (h + 28)
        sheet.paste(im, (x, y))
        d.text((x + 8, y + h + 6), f"{name}  {t:.1f}s", fill="#E8A33D")
    sheet.save(out / "contact_sheet.jpg", quality=88)
    print(out / "contact_sheet.jpg")


if __name__ == "__main__":
    main()
