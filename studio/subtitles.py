"""Subtitle timing: split each scene's narration into short cues and spread them
over the narration's measured duration in proportion to character count.
(No forced alignment needed; good enough for synthetic and read-aloud narration.)
"""
from __future__ import annotations

import re

MAX_CHARS = 42


def _chunks(text: str, max_chars: int) -> list[str]:
    sentences = re.split(r"(?<=[.!?;:])\s+", text.strip())
    out = []
    for sent in sentences:
        words, line = sent.split(), ""
        for w in words:
            if line and len(line) + 1 + len(w) > max_chars:
                out.append(line)
                line = w
            else:
                line = f"{line} {w}".strip()
        if line:
            out.append(line)
    # Avoid a dangling one-word cue by merging it back.
    merged = []
    for c in out:
        if merged and len(c.split()) == 1 and len(merged[-1]) + len(c) + 1 <= max_chars + 8:
            merged[-1] += " " + c
        else:
            merged.append(c)
    return merged


def cues_for(text: str, start: float, duration: float, max_chars: int = MAX_CHARS):
    chunks = _chunks(text, max_chars)
    total = sum(len(c) for c in chunks) or 1
    t, cues = start, []
    for c in chunks:
        d = duration * len(c) / total
        cues.append((t, t + d, c))
        t += d
    return cues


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
