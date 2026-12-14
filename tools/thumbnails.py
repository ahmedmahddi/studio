"""Compose YouTube thumbnails (1280x720 JPEG, < 2 MB) from the imported WL-T1/WL-T2 plates.

    python tools/thumbnails.py <project>

Writes output/thumbnail_A.jpg and output/thumbnail_B.jpg. The text sits in the space that
image_manifest.json reserved for it.
"""
from __future__ import annotations

import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageOps

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from studio.graphics import _font  # noqa: E402
from studio.project import Project  # noqa: E402

AMBER, PARCH, INK = "#E8A33D", "#F2E6CF", (14, 17, 22)


def _text(im, lines, x, y, size, anchor_right=False):
    w, h = im.size
    d = ImageDraw.Draw(im)
    f = _font(size, "display")
    shadow = Image.new("L", im.size, 0)
    sd = ImageDraw.Draw(shadow)
    yy = y
    boxes = []
    for text, colour in lines:
        tw = d.textlength(text, font=f)
        xx = x - tw if anchor_right else x
        boxes.append((xx, yy, text, colour))
        sd.text((xx, yy), text, font=f, fill=255)
        yy += int(size * 1.05)
    shadow = shadow.filter(ImageFilter.GaussianBlur(size * 0.18))
    im.paste(Image.new("RGB", im.size, INK), (0, 0), shadow.point(lambda v: int(v * 0.85)))
    for xx, yy, text, colour in boxes:
        d.text((xx, yy), text, font=f, fill=colour)


def main(pid: str) -> None:
    p = Project(pid)
    gen = p.dir / "assets" / "generated"
    out = p.output_dir
    out.mkdir(parents=True, exist_ok=True)
    a = ImageOps.fit(Image.open(gen / "wlt1_thumbnail_ages.jpg").convert("RGB"), (1280, 720), centering=(0.5, 0.45))
    _text(a, [("WHERE DID", PARCH), ("THE YEARS GO?", AMBER)], 1240, 28, 68, anchor_right=True)
    a.save(out / "thumbnail_A.jpg", quality=90)
    b = ImageOps.fit(Image.open(gen / "wlt2_thumbnail_calendar_sand.jpg").convert("RGB"), (1280, 720), centering=(0.6, 0.5))
    _text(b, [("WHY LIFE", PARCH), ("SPEEDS UP", AMBER)], 48, 36, 88)
    b.save(out / "thumbnail_B.jpg", quality=90)
    print(out / "thumbnail_A.jpg", out / "thumbnail_B.jpg")


if __name__ == "__main__":
    main(sys.argv[1])
