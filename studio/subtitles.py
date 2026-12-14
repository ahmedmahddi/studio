"""Subtitle cues from narration timings.

Best available timing source wins:
  1. word timestamps from the voice provider -> cues start/end on real words
  2. sentence boundaries (always known: we synthesise sentence by sentence)
     -> short cues spread proportionally *within* each sentence
  3. whole-scene proportional split (legacy fallback)
"""
from __future__ import annotations

import re

MAX_CHARS = 42
MIN_CUE = 0.8
MAX_GAP_FILL = 0.3


def _chunks(text: str, max_chars: int) -> list[str]:
    sentences = re.split(r"(?<=[.!?;:])\s+", text.strip())
    out = []
    for sent in sentences:
        line = ""
        for w in sent.split():
            if line and len(line) + 1 + len(w) > max_chars:
                out.append(line)
                line = w
            else:
                line = f"{line} {w}".strip()
        if line:
            out.append(line)
    merged = []
    for c in out:
        if merged and len(c.split()) == 1 and len(merged[-1]) + len(c) + 1 <= max_chars + 8:
            merged[-1] += " " + c
        else:
            merged.append(c)
    return merged


def _proportional(text: str, start: float, duration: float, max_chars: int):
    chunks = _chunks(text, max_chars)
    total = sum(len(c) for c in chunks) or 1
    t, cues = start, []
    for c in chunks:
        d = duration * len(c) / total
        cues.append([t, t + d, c])
        t += d
    return cues


def _from_words(words: list[dict], offset: float, max_chars: int):
    cues, cur = [], []
    for i, w in enumerate(words):
        cand = " ".join(x["w"] for x in cur + [w])
        gap = w["start"] - cur[-1]["end"] if cur else 0
        if cur and (len(cand) > max_chars or gap > 0.35):
            cues.append(cur)
            cur = []
        cur.append(w)
        if re.search(r"[.!?]$", w["w"]):
            cues.append(cur)
            cur = []
    if cur:
        cues.append(cur)
    # don't leave a single dangling word as its own cue
    fixed = []
    for c in cues:
        if fixed and len(c) == 1 and len(" ".join(x["w"] for x in fixed[-1] + c)) <= max_chars + 8 \
                and not re.search(r"[.!?]$", fixed[-1][-1]["w"]):
            fixed[-1] += c
        else:
            fixed.append(c)
    return [[offset + c[0]["start"], offset + c[-1]["end"], " ".join(x["w"] for x in c)] for c in fixed]


def cues_for_scene(text: str, timing: dict | None, offset: float, max_chars: int = MAX_CHARS):
    if timing and timing.get("words"):
        return _from_words(timing["words"], offset, max_chars)
    if timing and timing.get("sentences"):
        cues = []
        for s in timing["sentences"]:
            cues += _proportional(s["text"], offset + s["start"], s["end"] - s["start"], max_chars)
        return cues
    duration = (timing or {}).get("duration", 0)
    return _proportional(text, offset, duration, max_chars)


def polish(cues: list) -> list:
    """Make cues readable: fill short gaps, enforce a minimum display time
    without overlapping the next cue."""
    cues = sorted(cues, key=lambda c: c[0])
    for i, c in enumerate(cues):
        nxt = cues[i + 1][0] if i + 1 < len(cues) else None
        if nxt is not None and 0 < nxt - c[1] <= MAX_GAP_FILL:
            c[1] = nxt
        if c[1] - c[0] < MIN_CUE:
            c[1] = c[0] + MIN_CUE if nxt is None else min(c[0] + MIN_CUE, nxt)
    return [tuple(c) for c in cues]


# Back-compat helper used by tests.
def cues_for(text: str, start: float, duration: float, max_chars: int = MAX_CHARS):
    return [tuple(c) for c in _proportional(text, start, duration, max_chars)]


def _ts(sec: float) -> str:
    ms = int(round(sec * 1000))
    h, ms = divmod(ms, 3_600_000)
    m, ms = divmod(ms, 60_000)
    s, ms = divmod(ms, 1000)
    return f"{h:02}:{m:02}:{s:02},{ms:03}"


def write_srt(cues, path) -> None:
    lines = []
    for i, (a, b, text) in enumerate(cues, 1):
        lines += [str(i), f"{_ts(a)} --> {_ts(b)}", text, ""]
    path.write_text("\n".join(lines), encoding="utf-8")
