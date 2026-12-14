"""Original procedural graphics drawn with Pillow (owned outright):
text cards (PNG with alpha) and animated charts (RGBA frames -> QuickTime RLE).

Everything is drawn at the output resolution, so it stays sharp and cheap.
"""
from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

from .util import font_path, run_ffmpeg

PALETTE = {
    "text": (243, 235, 221), "muted": (170, 172, 180), "accent": (232, 162, 58),
    "accent2": (79, 179, 169), "panel": (12, 14, 20), "grid": (255, 255, 255),
}


def _font(size: int, weight: str = "semibold") -> ImageFont.FreeTypeFont:
    name = {"bold": "Inter-Bold.otf", "display": "InterDisplay-Bold.otf"}.get(weight, "Inter-SemiBold.otf")
    return ImageFont.truetype(str(font_path(name)), max(6, int(size)))


def _wrap(draw, text: str, font, max_w: int) -> list[str]:
    lines = []
    for para in str(text).split("\n"):
        line = ""
        for word in para.split():
            cand = f"{line} {word}".strip()
            if line and draw.textlength(cand, font=font) > max_w:
                lines.append(line)
                line = word
            else:
                line = cand
        lines.append(line)
    return lines


def ease(x: float) -> float:
    x = max(0.0, min(1.0, x))
    return 1 - (1 - x) ** 3


# ------------------------------------------------------------- text cards ----
TEXT_STYLES = {
    # size as fraction of frame height, max width fraction, weight, colour, panel
    "title":   (0.085, 0.80, "display", "text", False),
    "kicker":  (0.030, 0.70, "bold", "accent", False),
    "caption": (0.036, 0.70, "semibold", "text", True),
    "quote":   (0.048, 0.70, "semibold", "text", True),
    "stat":    (0.120, 0.80, "display", "accent", False),
    "label":   (0.026, 0.40, "bold", "text", True),
    "source":  (0.020, 0.60, "semibold", "muted", False),
}


def text_card(text: str, style: str, frame_w: int, frame_h: int, out: Path,
              panel: bool | None = None) -> tuple[int, int]:
    size_f, width_f, weight, colour, style_panel = TEXT_STYLES.get(style, TEXT_STYLES["caption"])
    panel = style_panel if panel is None else panel     # a layer may force a backing panel on/off
    font = _font(max(12, int(frame_h * size_f)), weight)
    probe = ImageDraw.Draw(Image.new("RGBA", (8, 8)))
    if style == "quote":
        text = f"“{text}”"
    if style in ("kicker", "label"):
        text = text.upper()
    lines = _wrap(probe, text, font, int(frame_w * width_f))
    asc, desc = font.getmetrics()
    lh = int((asc + desc) * 1.18)
    tw = max(int(probe.textlength(l, font=font)) for l in lines)
    pad = int(lh * 0.45) if panel else int(lh * 0.25)
    w, h = tw + 2 * pad, lh * len(lines) + 2 * pad
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    if panel:
        d.rounded_rectangle([0, 0, w - 1, h - 1], radius=int(lh * 0.25), fill=(*PALETTE["panel"], 175))
        d.rectangle([0, int(lh * 0.3), max(4, lh // 10), h - int(lh * 0.3)], fill=(*PALETTE["accent"], 255))
    else:                                           # soft shadow for legibility over images
        shadow = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        sd = ImageDraw.Draw(shadow)
        for i, line in enumerate(lines):
            lw = probe.textlength(line, font=font)
            sd.text(((w - lw) / 2 + 2, pad + i * lh + 3), line, font=font, fill=(0, 0, 0, 200))
        img = Image.alpha_composite(img, shadow.filter(ImageFilter.GaussianBlur(max(2, lh // 12))))
        d = ImageDraw.Draw(img)
    for i, line in enumerate(lines):
        lw = probe.textlength(line, font=font)
        x = pad + (lh // 6 if panel else 0) if panel else (w - lw) / 2
        d.text((x, pad + i * lh), line, font=font, fill=(*PALETTE[colour], 255))
    img.save(out)
    return w, h


# ----------------------------------------------------------------- charts ----
def _hex(c):
    if isinstance(c, (tuple, list)):
        return tuple(c)
    c = c.lstrip("#")
    return tuple(int(c[i:i + 2], 16) for i in (0, 2, 4))


class Chart:
    """Draws frame(progress 0..1) as an RGBA image of size w x h."""

    def __init__(self, spec: dict, w: int, h: int):
        self.s, self.w, self.h = spec, w, h
        self.u = h / 1080                       # scale unit
        self.f_title = _font(int(46 * self.u), "bold")
        self.f_label = _font(int(30 * self.u), "semibold")
        self.f_value = _font(int(34 * self.u), "bold")
        self.f_note = _font(int(22 * self.u), "semibold")

    def base(self):
        img = Image.new("RGBA", (self.w, self.h), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        if self.s.get("panel", True):
            d.rounded_rectangle([0, 0, self.w - 1, self.h - 1], radius=int(24 * self.u),
                                fill=(*PALETTE["panel"], 200))
        y = int(36 * self.u)
        if self.s.get("title"):
            for line in _wrap(d, self.s["title"], self.f_title, self.w - int(80 * self.u)):
                d.text((int(40 * self.u), y), line, font=self.f_title, fill=PALETTE["text"])
                y += int(58 * self.u)
        if self.s.get("note"):
            d.text((int(40 * self.u), self.h - int(48 * self.u)), self.s["note"], font=self.f_note,
                   fill=PALETTE["muted"])
        return img, d, y + int(20 * self.u)

    def frame(self, p: float) -> Image.Image:
        return getattr(self, "draw_" + self.s["kind"])(p)

    def _color(self, i, highlight):
        return PALETTE["accent"] if i == highlight else PALETTE["accent2"]

    def draw_bar(self, p):
        img, d, top = self.base()
        labels, values = self.s["labels"], [float(v) for v in self.s["values"]]
        vmax = float(self.s.get("max", max(values) * 1.15 or 1))
        n = len(values)
        left, right = int(60 * self.u), self.w - int(60 * self.u)
        bottom = self.h - int(120 * self.u)
        slot = (right - left) / n
        bw = slot * 0.58
        d.line([(left, bottom), (right, bottom)], fill=(*PALETTE["grid"], 90), width=max(1, int(2 * self.u)))
        for i, (lab, v) in enumerate(zip(labels, values)):
            local = ease((p - i * 0.12) / 0.6)
            bh = (bottom - top - int(50 * self.u)) * (v / vmax) * local
            x0 = left + i * slot + (slot - bw) / 2
            d.rounded_rectangle([x0, bottom - bh, x0 + bw, bottom], radius=int(6 * self.u),
                                fill=self._color(i, self.s.get("highlight")))
            val = f"{self.s.get('prefix', '')}{v * local:.{self.s.get('decimals', 0)}f}{self.s.get('unit', '')}"
            if local > 0.05:
                tw = d.textlength(val, font=self.f_value)
                d.text((x0 + bw / 2 - tw / 2, bottom - bh - int(44 * self.u)), val, font=self.f_value,
                       fill=PALETTE["text"])
            for k, line in enumerate(_wrap(d, lab, self.f_label, int(slot * 0.95))):
                tw = d.textlength(line, font=self.f_label)
                d.text((x0 + bw / 2 - tw / 2, bottom + int((12 + 34 * k) * self.u)), line,
                       font=self.f_label, fill=PALETTE["muted"])
        return img

    def draw_line(self, p):
        img, d, top = self.base()
        xs, ys = self.s["labels"], [float(v) for v in self.s["values"]]
        vmin, vmax = float(self.s.get("min", 0)), float(self.s.get("max", max(ys) * 1.1 or 1))
        left, right = int(90 * self.u), self.w - int(60 * self.u)
        bottom = self.h - int(110 * self.u)
        pts = [(left + (right - left) * i / max(1, len(ys) - 1),
                bottom - (bottom - top) * (v - vmin) / (vmax - vmin)) for i, v in enumerate(ys)]
        d.line([(left, bottom), (right, bottom)], fill=(*PALETTE["grid"], 90), width=max(1, int(2 * self.u)))
        upto = ease(p) * (len(pts) - 1)
        k = int(upto)
        drawn = pts[:k + 1]
        if k + 1 < len(pts):
            f = upto - k
            drawn.append((pts[k][0] + (pts[k + 1][0] - pts[k][0]) * f, pts[k][1] + (pts[k + 1][1] - pts[k][1]) * f))
        if len(drawn) > 1:
            d.line(drawn, fill=PALETTE["accent"], width=max(2, int(7 * self.u)), joint="curve")
        r = int(9 * self.u)
        for i, (x, y) in enumerate(pts):
            if i <= upto + 1e-6:
                d.ellipse([x - r, y - r, x + r, y + r], fill=PALETTE["accent"])
            tw = d.textlength(str(xs[i]), font=self.f_label)
            d.text((x - tw / 2, bottom + int(14 * self.u)), str(xs[i]), font=self.f_label, fill=PALETTE["muted"])
        return img

    def draw_fraction(self, p):
        """One unit (e.g. one year) as a share of a whole (a lifetime), per item."""
        img, d, top = self.base()
        items = self.s["items"]
        n = len(items)
        cell = self.w / n
        radius = min(cell * 0.36, (self.h - top - int(140 * self.u)) / 2)
        cy = top + (self.h - top - int(90 * self.u)) / 2
        for i, it in enumerate(items):
            local = ease((p - i * 0.25) / 0.55)
            cx = cell * (i + 0.5)
            box = [cx - radius, cy - radius, cx + radius, cy + radius]
            d.ellipse(box, fill=(*PALETTE["grid"], 28), outline=(*PALETTE["grid"], 80), width=max(1, int(2 * self.u)))
            ang = 360 * float(it["fraction"]) * local
            if ang > 0.2:
                d.pieslice(box, -90, -90 + ang, fill=self._color(i, 0))
            lab = it.get("label", "")
            tw = d.textlength(lab, font=self.f_value)
            d.text((cx - tw / 2, cy + radius + int(18 * self.u)), lab, font=self.f_value, fill=PALETTE["text"])
            sub = it.get("caption", "")
            if sub:
                tw = d.textlength(sub, font=self.f_label)
                d.text((cx - tw / 2, cy + radius + int(62 * self.u)), sub, font=self.f_label, fill=PALETTE["muted"])
        return img

    def draw_timeline(self, p):
        img, d, top = self.base()
        ev = self.s["events"]
        left, right = int(80 * self.u), self.w - int(80 * self.u)
        y = top + (self.h - top) * 0.45
        span = ease(p)
        d.line([(left, y), (left + (right - left) * span, y)], fill=(*PALETTE["grid"], 140), width=max(2, int(4 * self.u)))
        years = [float(e["year"]) for e in ev]
        y0, y1 = min(years), max(years)
        for i, e in enumerate(ev):
            pos = (float(e["year"]) - y0) / ((y1 - y0) or 1)
            if pos > span + 1e-6:
                continue
            x = left + (right - left) * pos
            r = int(12 * self.u)
            d.ellipse([x - r, y - r, x + r, y + r], fill=self._color(i, self.s.get("highlight")))
            yr = str(e["year"])
            tw = d.textlength(yr, font=self.f_value)
            d.text((x - tw / 2, y - int(70 * self.u)), yr, font=self.f_value, fill=PALETTE["text"])
            for k, line in enumerate(_wrap(d, e.get("label", ""), self.f_label, int(260 * self.u))):
                tw = d.textlength(line, font=self.f_label)
                d.text((x - tw / 2, y + int((28 + 36 * k) * self.u)), line, font=self.f_label, fill=PALETTE["muted"])
        return img

    def draw_counter(self, p):
        img, d, top = self.base()
        v0, v1 = float(self.s.get("from", 0)), float(self.s["to"])
        val = v0 + (v1 - v0) * ease(p)
        txt = f"{self.s.get('prefix', '')}{val:,.{self.s.get('decimals', 0)}f}{self.s.get('suffix', '')}"
        big = _font(int(self.h * 0.32), "display")
        tw = d.textlength(txt, font=big)
        cy = top + (self.h - top) * 0.32
        d.text(((self.w - tw) / 2, cy), txt, font=big, fill=PALETTE["accent"])
        lab = self.s.get("label", "")
        f_lab = _font(max(12, int(self.h * 0.085)), "semibold")
        for k, line in enumerate(_wrap(d, lab, f_lab, int(self.w * 0.85))):
            tw = d.textlength(line, font=f_lab)
            d.text(((self.w - tw) / 2, cy + self.h * 0.36 + k * self.h * 0.1), line, font=f_lab,
                   fill=PALETTE["text"])
        return img


    def draw_dots(self, p):
        """A grid of `total` dots (one per person) appearing in a fixed random order, with a counter.

        Optional `highlight`: how many dots end up in the accent colour (e.g. a sub-group)."""
        import math
        import random
        img, d, top = self.base()
        total = int(self.s["total"])
        hi = int(self.s.get("highlight", 0))
        pad = int(40 * self.u)
        head = int(self.h * 0.16)                        # room for the counter line
        x0, y0, x1, y1 = pad, top + head, self.w - pad, self.h - int(70 * self.u)
        aw, ah = max(1, x1 - x0), max(1, y1 - y0)
        cols = max(1, math.ceil(math.sqrt(total * aw / ah)))
        rows = math.ceil(total / cols)
        step = min(aw / cols, ah / rows)
        r = max(1.0, step * 0.36)
        ox = x0 + (aw - step * cols) / 2
        if not hasattr(self, "_order"):
            self._order = list(range(total))
            random.Random(int(self.s.get("seed", 7))).shuffle(self._order)
        shown = int(round(total * ease(p)))
        lit = set(self._order[:shown])
        last_row = (rows - 1) * cols
        tail_off = (cols - (total - last_row)) * step / 2       # centre an incomplete last row
        for i in range(total):
            cx = ox + (i % cols + 0.5) * step + (tail_off if i >= last_row else 0)
            cy = y0 + (i // cols + 0.5) * step
            if i in lit:
                col = PALETTE["accent"] if i < hi else PALETTE["accent2"]
            else:
                col = (*PALETTE["text"], 28)
            d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=col)
        txt = f"{shown:,}"
        big = _font(int(head * 0.78), "display")
        d.text((pad, top - int(6 * self.u)), txt, font=big, fill=PALETTE["accent"])
        lab = self.s.get("label", "")
        if lab:
            tx = pad + d.textlength(txt, font=big) + int(18 * self.u)
            d.text((tx, top + head * 0.38), lab, font=self.f_label, fill=PALETTE["text"])
        return img


def render_chart(spec: dict, w: int, h: int, fps: int, anim: float, out: Path) -> None:
    """Animate for `anim` seconds; the compositor holds the final frame."""
    w, h = w // 2 * 2, h // 2 * 2
    chart = Chart(spec, w, h)
    n = max(2, int(anim * fps))
    raw = bytearray()
    for i in range(n):
        raw += chart.frame(i / (n - 1)).tobytes()
    run_ffmpeg(["-f", "rawvideo", "-pix_fmt", "rgba", "-s", f"{w}x{h}", "-r", str(fps), "-i", "-",
                "-c:v", "qtrle", "-pix_fmt", "argb", str(out)], stdin_bytes=bytes(raw))


__all__ = ["text_card", "render_chart", "Chart", "ease"]
