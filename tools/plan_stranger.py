"""Build the Remotion edit plan for "The Stranger You Will Become" from its approved storyboard,
and set up the four Shorts as separate small projects.

Data only: no change to the studio engine. Run from the repository root:

    python3 tools/plan_stranger.py            # write cinematic.json + the four Short projects
    python3 tools/plan_stranger.py --check    # validate only

Camera keyframes are timed from an estimate of the narration (156 wpm, 0.28 s between
sentences). They are re-checked against the real Pluto timings after narration is authorised.
"""
from __future__ import annotations

import json
import re
import filecmp
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from studio.tts import split_sentences  # noqa: E402

PID = "the-stranger-you-will-become"
PDIR = ROOT / "projects" / PID
WPM, GAP = 170.0, 0.3
JAMES = "assets/visuals/james_notman_1880.jpg"
JAMES_SRC = ROOT / "projects/why-life-feels-shorter/assets/visuals/s5_commons-file-houghton-2002m-44-james-by-notman-1880-jpg.jpg"


def load(p):
    return json.loads(Path(p).read_text(encoding="utf-8"))


def dump(p, data):
    Path(p).parent.mkdir(parents=True, exist_ok=True)
    Path(p).write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


SCRIPT = load(PDIR / "script.json")
BOARD = load(PDIR / "storyboard.json")
SENTS = {s["id"]: split_sentences(s["narration"]) for s in SCRIPT["scenes"]}


# ------------------------------------------------------------------ timing estimate --
NARR = {}
_TEXT = {s["id"]: s["narration"].strip() for s in SCRIPT["scenes"]}
for _sc in SENTS:
    _f = PDIR / "narration" / f"{_sc}.json"
    if _f.exists() and load(_f).get("text") == _TEXT[_sc]:     # a take of the current wording only
        NARR[_sc] = load(_f)


def est(scene: str, sentence: int, offset: float = 0.0) -> float:
    """Seconds from the scene's first word to a cue: the real narration timings when recorded,
    otherwise an estimate (170 wpm, 0.3 s between sentences)."""
    if scene in NARR:
        sents = NARR[scene]["sentences"]
        return (sents[sentence]["start"] if sentence < len(sents) else NARR[scene]["duration"] + GAP) + offset
    t = 0.0
    for s in SENTS[scene][:sentence]:
        t += len(s.split()) / WPM * 60 + GAP
    return t + offset


def scene_speech(scene: str) -> float:
    return NARR[scene]["duration"] if scene in NARR else est(scene, len(SENTS[scene])) - GAP


def phrase_cue(scene: str, phrase: str, lead: float = -0.1) -> dict:
    """Cue on the first word of `phrase` (a sentence cue plus the offset of that word)."""
    for i, s in enumerate(SENTS[scene]):
        k = s.lower().find(phrase.lower())
        if k >= 0:
            words_before = len(s[:k].split())
            if scene in NARR:
                g = sum(len(x.split()) for x in SENTS[scene][:i]) + words_before
                off = NARR[scene]["words"][g]["start"] - NARR[scene]["sentences"][i]["start"]
            else:
                off = words_before * 60 / WPM
            return {"scene": scene, "sentence": i, "offset": round(max(0.0, off + lead), 2)}
    raise SystemExit(f"phrase not found in {scene}: {phrase!r}")


def cue(scene, sentence, offset=0.0):
    return {"scene": scene, "sentence": sentence, "offset": offset}


# ----------------------------------------------------------------------- camera --
def camera(desc: str, dur: float, code: str) -> list[dict]:
    d = desc.lower()
    end = round(max(dur, 3.0) + 0.5, 1)
    m = re.search(r"\((\d\.\d+) to (\d\.\d+)\)", d)
    if code == "SY-01":
        return [{"t": 0, "scale": 1.35, "x": 0, "y": 0}, {"t": 3.5, "scale": 1.03, "x": 0, "y": 0},
                {"t": end, "scale": 1.02, "x": 0, "y": 0}]
    pan = re.search(r"\((\d+)%", d)
    amp = (int(pan.group(1)) / 2) if pan else 1.6
    x0 = x1 = y0 = y1 = 0.0
    if any(w in d for w in ("pan", "truck", "drift")) and ("right" in d or "left" in d or "along" in d or "across" in d):
        x0, x1 = (-amp, amp) if ("right to left" in d or ("left" in d and "right" not in d)) else (amp, -amp)
    if "tilt up" in d or "crane up" in d:
        y0, y1 = -1.4, 1.4
    elif "tilt down" in d or "crane down" in d or "downstream" in d:
        y0, y1 = 1.4, -1.4
    if m:
        s0, s1 = float(m.group(1)), float(m.group(2))
    elif "locked" in d:
        s0, s1 = 1.02, 1.03
        x0, x1 = (0.4, -0.4) if "drift" in d else (x0, x1)
    elif "pull" in d:
        s0, s1 = 1.10, 1.00
    elif "very slow" in d:
        s0, s1 = 1.00, 1.04
    elif "dolly" in d or "push" in d or "rack focus" in d:
        s0, s1 = 1.00, (1.10 if "dolly" in d else 1.06)
    else:
        s0, s1 = 1.06, 1.08
    if x0 or y0:  # a pan needs headroom so the frame never shows an edge
        need = 1.0 + 2 * max(abs(x0), abs(y0)) / 100 + 0.02
        s0, s1 = max(s0, need), max(s1, need)
    return [{"t": 0, "scale": round(s0, 3), "x": x0, "y": y0}, {"t": end, "scale": round(s1, 3), "x": x1, "y": y1}]


def transition(desc: str) -> dict:
    d = (desc or "").lower()
    if "zoom-through" in d:
        return {"kind": "zoomThrough", "duration": 0.6}
    if "maskwipe" in d or "mask wipe" in d:
        return {"kind": "maskWipe", "duration": 0.8}
    if "dissolve" in d:
        return {"kind": "filmDissolve", "duration": 0.8}
    if "fade" in d:
        return {"kind": "fade", "duration": 0.9}
    return {"kind": "cut", "duration": 0}


ATMOS = {"grain": 0.28, "vignette": 0.75}
ATMOS_SCENE = {"s01": {"dust": 12}, "s03": {"leak": 0.35}, "s07": {"leak": 0.45, "dust": 10}}


# ---------------------------------------------------------------- on-screen text --
def L(text, c, x=0.07, y=0.14, v=None, **kw):
    t = {"text": text, "style": "label", "cue": c, "x": x, "y": y, "align": "left", **kw}
    if v is not None:
        t["v"] = v
    return t


def SRC(text, c, x=0.07, y=0.08, v=None, **kw):
    t = {"text": text, "style": "source", "cue": c, "x": x, "y": y, "align": "left", **kw}
    if v is not None:
        t["v"] = v
    return t


V_TOP = {"x": 0.08, "y": 0.13}
V_SRC = {"x": 0.08, "y": 0.07}

# Texts attached to the illustration shot they sit on (the storyboard's G-xx type cards).
TEXTS: dict[str, list[dict]] = {
    "SY-11": [{"text": "19,000+ people · ages 18 to 68", "style": "kicker", "cue": phrase_cue("s02", "They asked more", 0.3),
               "x": 0.5, "y": 0.2, "v": {"x": 0.5, "y": 0.18}},
              SRC("Quoidbach, Gilbert & Wilson (2013), Science", phrase_cue("s02", "They asked more", 1.2), y=0.29, v={"x": 0.08, "y": 0.25})],
    "SY-12": [L("Remembered change\n(past 10 years)", phrase_cue("s02", "how much their personality"), x=0.07, y=0.62,
                v={"x": 0.08, "y": 0.5})],
    "SY-13": [L("Predicted change\n(next 10 years)", phrase_cue("s02", "predicted how much"), x=0.62, y=0.62,
                v={"x": 0.08, "y": 0.5})],
    "SY-15": [{"text": "The End of\nHistory Illusion", "style": "title", "cue": phrase_cue("s02", "The end of history illusion", 0.0), "x": 0.5, "y": 0.42,
               "v": {"x": 0.5, "y": 0.3}}],
    "SY-23": [L("How much we change\n(any direction)", phrase_cue("s03", "how much people changed"), x=0.52, y=0.15,
                until_cue=phrase_cue("s03", "which way their lives"), v=V_TOP),
              L("Which way we change", phrase_cue("s03", "which way their lives"), x=0.52, y=0.15, v=V_TOP),
              SRC("Harris & Busseri (2019) · Quoidbach, Gilbert & Wilson (2020) · Busseri & Harris (2020)",
                  phrase_cue("s03", "how much people changed", 0.6), x=0.07, y=0.07, v=V_SRC)],
    "SY-31": [L("More self-assured", phrase_cue("s04", "more self-assured", 0.0), y=0.12, v={"x": 0.08, "y": 0.13}),
              L("More organised and dependable", phrase_cue("s04", "more organised", 0.0), y=0.22, v={"x": 0.08, "y": 0.22}),
              L("Less easily shaken", phrase_cue("s04", "less easily", 0.0), y=0.32, v={"x": 0.08, "y": 0.31}),
              SRC("On average · especially between 20 and 40 · Roberts, Walton & Viechtbauer (2006)",
                  phrase_cue("s04", "The averages show", 0.8), y=0.05, v={"x": 0.08, "y": 0.06})],
    "SY-36": [{"text": "“by the age of thirty, the character has set like plaster, and will never soften again”",
               "style": "quote", "cue": phrase_cue("s04", "the character has set", 0.0), "x": 0.47, "y": 0.27, "align": "left", "v": {"x": 0.08, "y": 0.13}},
              SRC("William James, The Principles of Psychology (1890)", phrase_cue("s04", "the character has set", 1.3), x=0.47, y=0.53,
                  v={"x": 0.08, "y": 0.235})],
    "SY-40": [{"text": "70,805 children · born 1936\nScottish Mental Survey 1947", "style": "label", "cue": phrase_cue("s05", "In 1947", 0.4),
               "x": 0.5, "y": 0.15, "align": "center", "v": {"x": 0.5, "y": 0.15}}],
    "SY-47": [L("Age 14 · teacher", phrase_cue("s05", "The teenager, as a teacher", 0.0), x=0.2, y=0.12, v={"x": 0.08, "y": 0.13}),
              L("Age 77 · self and someone close", phrase_cue("s05", "And the older adult", 0.0), x=0.56, y=0.12, v={"x": 0.08, "y": 0.21})],
    "SY-48": [L("Simple correlations:\nno significant stability", phrase_cue("s05", "In simple correlations", 0.6), y=0.14, v=V_TOP),
              SRC("Harris, Brett, Johnson & Deary (2016), Psychology and Aging", phrase_cue("s05", "In simple correlations", 1.4), y=0.05, v=V_SRC)],
    "SY-49": [L("Rater-controlled model:\nStability of Moods held\nConscientiousness nearly", phrase_cue("s05", "found a thread"),
                y=0.16, v={"x": 0.08, "y": 0.16})],
    "SY-56": [L("present self", phrase_cue("s06", "rated their present self", 0.0), x=0.07, y=0.3, v={"x": 0.08, "y": 0.14}),
              L("future self", phrase_cue("s06", "and their future self", 0.0), x=0.07, y=0.4, v={"x": 0.08, "y": 0.21}),
              SRC("Ersner-Hershfield, Wimmer & Knutson (2009)", phrase_cue("s06", "In 2009", 1.0), y=0.07, v=V_SRC)],
    "SY-59": [SRC("Hershfield et al. (2011), Journal of Marketing Research", phrase_cue("s06", "In a later set", 1.0), y=0.07, v=V_SRC)],
    "SY-60": [SRC("Derek Parfit, Personal Identity (1971)", phrase_cue("s06", "Decades earlier", 1.0), y=0.07, v=V_SRC)],
    "SY-72": [{"text": "Sources in the description", "style": "label", "align": "center", "cue": phrase_cue("s07", "at the stranger", 0.0), "x": 0.5, "y": 0.2,
               "v": {"x": 0.5, "y": 0.2}}],
}

# G-07 as four exact figures landing on the spoken values (the bar component rounds to whole numbers).
def _g07_texts():
    rows = [("Childhood", "0.31", "0.3 in childhood"), ("College", "0.54", "0.5 at college"),
            ("Age 30", "0.64", "0.6 at thirty"), ("Ages 50 to 70", "0.74", "roughly 0.7")]
    out = [{"text": "Do people keep their place? (over about 7 years)", "style": "kicker", "cue": phrase_cue("s04", "Measured over gaps", 0.2),
            "x": 0.5, "y": 0.2, "v": {"x": 0.5, "y": 0.13}}]
    for i, (lab, val, ph) in enumerate(rows):
        c = phrase_cue("s04", ph, 0.0)
        x = 0.14 + i * 0.24
        vy = round(0.25 + i * 0.085, 3)
        out.append({"text": val, "style": "stat", "cue": c, "x": x, "y": 0.42, "v": {"x": 0.24, "y": vy}})
        out.append({"text": lab, "style": "label", "cue": c, "x": x, "y": 0.53, "align": "center",
                    "v": {"x": 0.44, "y": vy, "align": "left"}})
    out.append(SRC("0 = no consistent link between earlier and later rankings · 1 = everyone keeps their place · "
                   "Roberts & DelVecchio (2000)", phrase_cue("s04", "Measured over gaps", 1.0), x=0.07, y=0.66, v={"x": 0.08, "y": 0.56}))
    return out


# Diagram shots (storyboard G-04, G-06, G-07, G-10, G-11), placed over a dimmed, defocused plate.
DIAGRAM_PLATE = {"G-04": "SY-29", "G-06": "SY-33", "G-07": "SY-34", "G-10": "SY-40", "G-11": "SY-44"}



# Small re-cues found in the frame checks (the storyboard's intent is kept).
CAMERA_OVERRIDE = {"s02-sy-18": (1.12, 1.02),             # "the map ends today": pull back from the edge
                   "s07-sy-01-callback": (1.14, 1.02)}    # the photograph again: a slow reveal
START_OVERRIDE = {"SY-35": phrase_cue("s04", "steadier", 0.0)}    # let G-07's last figure (0.74) land first
VCAMERA = {"SY-36": [{"t": 0, "scale": 1.3, "x": 0, "y": 8}, {"t": 8, "scale": 1.34, "x": 0, "y": 8}]}

# ------------------------------------------------------------------------ build --
# Each storyboard item lands on a phrase of the spoken-style script (revision 2.2), so shots follow
# the words rather than sentence numbers. Keyed by (scene, storyboard code).
ANCHOR = {
    ("s01", "SY-01"): "Find a photo", ("s01", "SY-02"): "The songs they played",
    ("s01", "SY-03"): "The friend they were sure", ("s01", "SY-04"): "And you know, with",
    ("s01", "SY-05"): "Now try something harder", ("s01", "SY-06"): "It feels like a safe guess",
    ("s01", "SY-07"): "Around 1950", ("s01", "SY-08"): "More than sixty years later",
    ("s01", "SY-09"): "What they found", ("s01", "G-01"): "The story of the stranger",
    ("s02", "SY-10"): "In 2013, three", ("s02", "SY-11"): "They asked more", ("s02", "G-02"): "They asked more",
    ("s02", "SY-12"): "Some told them", ("s02", "G-03"): "Some told them", ("s02", "SY-13"): "Others predicted",
    ("s02", "SY-14"): "And the pattern was the same", ("s02", "SY-15"): "The researchers gave it a name",
    ("s02", "G-03b"): "The end of history illusion", ("s02", "SY-16"): "And that belief has a price",
    ("s02", "SY-17"): "As if the person collecting", ("s02", "SY-18"): "History, in other words",
    ("s03", "SY-19"): "But an honest film", ("s03", "SY-20"): "The 2013 study didn't",
    ("s03", "SY-21"): "And memory is a storyteller", ("s03", "SY-22"): "Later, other researchers",
    ("s03", "SY-23"): "partly because it turns", ("s03", "G-03c"): "how much people changed",
    ("s03", "SY-24"): "Still, the basic pattern", ("s03", "SY-25"): "a team found it in children",
    ("s03", "SY-26"): "It shows up across cultures", ("s03", "SY-27"): "So the feeling is real",
    ("s03", "SY-28"): "To answer that",
    ("s04", "SY-29"): "So psychologists did", ("s04", "G-04"): "In 2006", ("s04", "SY-30"): "And on average",
    ("s04", "SY-31"): "The averages show", ("s04", "G-05"): "The averages show",
    ("s04", "SY-32"): "And it doesn't stop at forty", ("s04", "SY-33"): "So here's a second question",
    ("s04", "G-06"): "In 2000, two researchers", ("s04", "SY-34"): "Picture a score",
    ("s04", "G-07"): "Measured over gaps", ("s04", "SY-35"): "Then it levelled off", ("s04", "G-08"): "In 1890",
    ("s04", "SY-36"): "the character has set", ("s04", "SY-37"): "He was half right",
    ("s04", "SY-38"): "We do settle",
    ("s05", "SY-39"): "Which brings us back", ("s05", "SY-40"): "In 1947", ("s05", "G-09"): "In 1947",
    ("s05", "G-10"): "From them, researchers", ("s05", "SY-41"): "At around fourteen",
    ("s05", "SY-42"): "Things like how stable", ("s05", "SY-43"): "Then the records waited",
    ("s05", "SY-44"): "In 2012", ("s05", "G-11"): "A hundred and seventy-four",
    ("s05", "SY-45"): "They rated themselves", ("s05", "SY-46"): "And each asked someone",
    ("s05", "SY-47"): "Then the researchers laid", ("s05", "SY-48"): "In simple correlations",
    ("s05", "G-12"): "In simple correlations", ("s05", "SY-49"): "Only a more careful model",
    ("s05", "SY-50"): "It's tempting", ("s05", "SY-51"): "Most of the original group",
    ("s05", "SY-52"): "And a teacher's view", ("s05", "SY-53"): "The authors' own conclusion",
    ("s05", "SY-54"): "But some parts of who we are",
    ("s06", "SY-55"): "If the self drifts", ("s06", "SY-56"): "In 2009", ("s06", "G-13"): "In 2009",
    ("s06", "SY-57"): "In some people", ("s06", "SY-58"): "A week later", ("s06", "SY-59"): "In a later set",
    ("s06", "G-14"): "In a later set", ("s06", "SY-58*"): "In every study", ("s06", "SY-60"): "Decades earlier",
    ("s06", "G-15"): "Decades earlier", ("s06", "SY-61"): "Research on self-continuity",
    ("s06", "SY-62"): "So the end of history illusion", ("s06", "SY-63"): "We can remember",
    ("s06", "SY-64"): "We just can't meet",
    ("s07", "SY-65"): "So here's what", ("s07", "SY-66"): "Some threads may run",
    ("s07", "SY-67"): "That's a quietly", ("s07", "SY-68"): "But it's also a kind",
    ("s07", "SY-69"): "The person in that photo", ("s07", "SY-70"): "Someone is coming",
    ("s07", "SY-71"): "But you can leave", ("s07", "SY-01*"): "Look at the photo one more",
    ("s07", "SY-72"): "Then look ahead", ("s07", "G-16"): "at the stranger",
}


def items_in_order():
    for ch in BOARD["chapters"]:
        for it in ch["items"]:
            key = (ch["scene"], it.get("code") + ("*" if it["type"] == "reuse" else ""))
            it = dict(it, cue=phrase_cue(ch["scene"], ANCHOR[key]))
            yield ch["scene"], it


# Sound effects (owner, v2: "add sound effects"): synthesised in-house by tools/make_sfx.py.
# (effect, cue, dB) - levels are relative to each clip's -3 dBFS peak, before loudness normalisation.
SFX_DIR = "assets/sfx"


def sfx_plan() -> list[dict]:
    p = phrase_cue
    fx = [("shutter", p("s01", "Find a photo", 0.0), -14),
          ("page", p("s01", "More than sixty years later", -0.2), -18),
          ("impact", p("s01", "The story of the stranger", -0.1), -8),
          ("impact", p("s02", "The end of history illusion", -0.1), -14),
          ("tick", p("s05", "Then the records waited", -0.3), -12),
          ("page", p("s05", "In 2012", 0.0), -18),
          ("chime", p("s05", "found a thread", -0.2), -12),
          ("hum", p("s06", "In 2009", 0.2), -26),
          ("shutter", p("s07", "Look at the photo one more", -0.4), -12),
          ("wind", p("s07", "Then look ahead", -0.5), -16)]
    for sc in ("s02", "s03", "s04", "s05", "s06", "s07"):          # chapter changes
        fx.append(("whoosh", {"scene": sc, "at": "start", "offset": -0.55}, -14))
    for ph, sc in (("In 2006", "s04"), ("In 2000, two researchers", "s04"), ("Measured over gaps", "s04"),
                   ("From them, researchers", "s05"), ("A hundred and seventy-four", "s05")):   # diagram wipes
        fx.append(("whoosh", p(sc, ph, -0.6), -20))
    return [{"file": f"{SFX_DIR}/{name}.wav", "cue": c, "db": db} for name, c, db in fx]


def build_main() -> dict:
    graphics = {g["id"]: g for g in BOARD["graphics"]}
    seq = []          # (scene, item) for picture items only
    for sc, it in items_in_order():
        if it["type"] in ("illustration", "reuse", "diagram", "archival+type"):
            seq.append((sc, it))

    # estimated durations for camera timing
    def t_of(sc, c):
        return est(sc, c["sentence"], c.get("offset", 0.0))

    shots, scenes = [], [s["id"] for s in SCRIPT["scenes"]]
    for n, (sc, it) in enumerate(seq):
        code = it.get("code")
        c = it["cue"]
        t0 = t_of(sc, c)
        nxt = seq[n + 1] if n + 1 < len(seq) else None
        dur = (t_of(sc, nxt[1]["cue"]) - t0) if nxt and nxt[0] == sc else (scene_speech(sc) - t0 + 1.4)
        first_of_chapter = sc != "s01" and c["sentence"] == 0 and c.get("offset", 0) == 0 and (n == 0 or seq[n - 1][0] != sc)

        chapter_text = None
        if first_of_chapter:
            # Pace first: no black card. The chapter's first plate dissolves in at the scene start and
            # carries the chapter title for its first seconds, while the picture keeps moving.
            start = {"scene": sc, "at": "start", "offset": 0.0}
            chapter_text = {"text": BOARD["chapter_cards"][sc], "style": "label", "align": "center",
                            "cue": {"scene": sc, "at": "start", "offset": 0.25},
                            "until_cue": {"scene": sc, "at": "start", "offset": 3.6},
                            "x": 0.5, "y": 0.44, "v": {"x": 0.5, "y": 0.42}}
        else:
            start = {"scene": sc, **c}
        if code in START_OVERRIDE:
            start = START_OVERRIDE[code]

        atm = {**ATMOS, **ATMOS_SCENE.get(sc, {})}
        if it["type"] == "diagram" and code == "G-07":
            spec = {"id": f"{sc}-{code.lower()}", "scene": sc, "kind": "plate", "src": DIAGRAM_PLATE[code],
                    "dim": 0.62, "blur": 6,
                    "camera": [{"t": 0, "scale": 1.06, "x": 0, "y": 0}, {"t": round(max(dur, 3) + 0.5, 1), "scale": 1.1, "x": 0, "y": 0}],
                    "atmosphere": {"grain": 0.22, "vignette": 0.8}, "texts": _g07_texts()}
            start = {"scene": sc, **c, "offset": c.get("offset", 0) - 0.3}
            tr = {"kind": "maskWipe", "duration": 0.7}
        elif it["type"] == "diagram":
            g = graphics[code]
            spec = {"id": f"{sc}-{code.lower()}", "scene": sc, "kind": "diagram", "src": DIAGRAM_PLATE[code],
                    "dim": 0.62, "blur": 6,
                    "camera": [{"t": 0, "scale": 1.06, "x": 0, "y": 0}, {"t": round(max(dur, 3) + 0.5, 1), "scale": 1.1, "x": 0, "y": 0}],
                    "diagram": {**g["diagram"], "cue": {"scene": sc, **c, "offset": c.get("offset", 0) + 0.3}},
                    "atmosphere": {"grain": 0.22, "vignette": 0.8}}
            start = {"scene": sc, **c, "offset": c.get("offset", 0) - 0.3}
            tr = {"kind": "maskWipe", "duration": 0.7}
        elif it["type"] == "archival+type":     # G-08: William James, then the quote over SY-36
            spec = {"id": f"{sc}-james", "scene": sc, "kind": "plate", "src": JAMES, "grade": "sepia",
                    "camera": [{"t": 0, "scale": 1.08, "x": 0, "y": 0}, {"t": 5, "scale": 1.15, "x": 0, "y": 0.6}],
                    "focus": [0.5, 0.3], "vfocus": [0.5, 0.32],
                    "vcamera": [{"t": 0, "scale": 1.3, "x": 0, "y": 5}, {"t": 5, "scale": 1.38, "x": 0, "y": 6}],
                    "atmosphere": {"grain": 0.35, "vignette": 0.9, "dust": 12},
                    "texts": [L("William James, 1890", cue(sc, c["sentence"], 0.3), x=0.08, y=0.14, v=V_TOP)]}
            tr = {"kind": "filmDissolve", "duration": 0.8}
        elif it["type"] == "reuse":
            spec = {"id": f"{sc}-{code.lower()}-callback", "scene": sc, "kind": "plate", "src": code, "atmosphere": atm}
            if code == "SY-58":     # push towards the larger, later reward (right-hand dish)
                spec["camera"] = [{"t": 0, "scale": 1.04, "x": 0, "y": 0}, {"t": round(dur + 0.5, 1), "scale": 1.16, "x": -4, "y": 1}]
                spec["focus"] = spec["vfocus"] = [0.78, 0.35]
            else:                   # SY-01 in morning light
                spec["camera"] = [{"t": 0, "scale": 1.03, "x": 0, "y": 0}, {"t": round(dur + 0.5, 1), "scale": 1.12, "x": 0, "y": 0}]
                spec["grade"] = "warm"
                spec["tint"] = {"color": "#E8B04A", "strength": 0.12}
                spec["vfocus"] = [0.45, 0.45]
            tr = {"kind": "filmDissolve", "duration": 0.9}
        else:
            spec = {"id": f"{sc}-{code.lower()}", "scene": sc, "kind": "plate", "src": code,
                    "camera": camera(it.get("camera", ""), dur, code), "atmosphere": atm}
            tr = {"kind": "filmDissolve", "duration": 0.8} if first_of_chapter else transition(it.get("transition_in", ""))
            if code in TEXTS:
                spec["texts"] = TEXTS[code]
            if code in VCAMERA:
                spec["vcamera"] = VCAMERA[code]
        if n:
            spec["start"] = start
            spec["transition"] = tr
        if chapter_text:
            spec.setdefault("texts", []).insert(0, chapter_text)
        shots.append(spec)

        if code == "SY-09":        # title: a defocused, dimmed second take of the same plate
            shots.append({"id": "s01-title", "scene": "s01", "kind": "plate", "src": "SY-09", "blur": 8, "dim": 0.35,
                          "start": phrase_cue("s01", "The story of the stranger", -0.5), "transition": {"kind": "fade", "duration": 1.0},
                          "camera": [{"t": 0, "scale": 1.05, "x": 0, "y": 0}, {"t": 8, "scale": 1.0, "x": 0, "y": 0}],
                          "atmosphere": {**ATMOS, "dust": 14},
                          "texts": [{"text": "The Stranger\nYou Will Become", "style": "title", "cue": phrase_cue("s01", "The story of the stranger", 0.0),
                                     "x": 0.5, "y": 0.4, "v": {"x": 0.5, "y": 0.3}}]})

    # Variety QC (no three identical moves in a row): two shots pull out instead of pushing in.
    for sid, (s0, s1) in CAMERA_OVERRIDE.items():
        sh = next(x for x in shots if x["id"] == sid)
        end = sh["camera"][-1]["t"]
        sh["camera"] = [{"t": 0, "scale": s0, "x": 0, "y": 0}, {"t": end, "scale": s1, "x": 0, "y": 0}]

    # A shot starting on a dissolve from a diagram etc. keeps its own transition; sanity: ids unique
    ids = [s["id"] for s in shots]
    assert len(ids) == len(set(ids)), "duplicate shot ids"

    return {
        "about": ("Edit plan for 'The Stranger You Will Become' (Remotion backend), generated by "
                  "tools/plan_stranger.py from the approved storyboard.json. Codes SY-xx resolve to the imported "
                  "ChatGPT plates. Every shot and text is anchored to a narration sentence; camera keyframes are timed "
                  "from an estimate and are re-checked against the real narration timings."),
        "lead_in": 0.35,
        "outro_extra": OUTRO_EXTRA,
        "fade_out": 2.2,
        "hits": [{**phrase_cue("s01", "The story of the stranger", 0.0), "label": "title lands"},
                 {**phrase_cue("s05", "found a thread"), "label": "the golden thread"},
                 {**phrase_cue("s07", "Look at the photo one more"), "label": "the photograph again"}],
        # the score (tools/make_score_stranger.py) is already cut to the chapters: no resolve needed
        "music": {"start_offset": 0.0, "fade_in": 0.25, "fade_out": 3.4,
                  "swell": {"cue": {"scene": "s07", "sentence": len(SENTS["s07"]) - 1, "edge": "end"}, "db": 2.0, "ramp": 1.4}},
        "shots": shots,
        "sfx": sfx_plan(),
    }


# ----------------------------------------------------------------------- checks --
def check_plan(plan: dict, script: dict, manifest_codes: set[str], pdir: Path) -> list[str]:
    sents = {s["id"]: split_sentences(s["narration"]) for s in script["scenes"]}
    probs = []

    def chk(c, where):
        if c["scene"] not in sents:
            probs.append(f"{where}: unknown scene {c['scene']}")
        elif "sentence" in c and not 0 <= c["sentence"] < len(sents[c["scene"]]):
            probs.append(f"{where}: sentence {c['sentence']} out of range for {c['scene']}")

    order = list(sents)

    def key(c):
        if c.get("at") == "start":
            return (order.index(c["scene"]), -1, c.get("offset", 0))
        if c.get("at") == "end":
            return (order.index(c["scene"]), 999, c.get("offset", 0))
        return (order.index(c["scene"]), c.get("sentence", 0), c.get("offset", 0))

    last = None
    for i, s in enumerate(plan["shots"]):
        if i:
            chk(s["start"], s["id"])
            k = key(s["start"])
            if last and k < last:
                probs.append(f"{s['id']}: starts before the previous shot")
            last = k
        src = s.get("src")
        if src and src.upper().startswith("SY-") and src.upper() not in manifest_codes:
            probs.append(f"{s['id']}: {src} not in manifest")
        if src and not src.upper().startswith("SY-") and not (pdir / src).exists():
            probs.append(f"{s['id']}: missing file {src}")
        for t in s.get("texts", []):
            if "cue" in t:
                chk(t["cue"], s["id"] + " text")
            if "until_cue" in t:
                chk(t["until_cue"], s["id"] + " text until")
        if "diagram" in s and "cue" in s["diagram"]:
            chk(s["diagram"]["cue"], s["id"] + " diagram")
    for h in plan.get("hits", []):
        chk(h, "hit")
    return probs


# ----------------------------------------------------------------------- Shorts --
SHORTS = [
    {"n": 1, "title": "You think you're done changing", "scene": "s02", "span": ("They asked more", "The end of history illusion"),
     "hook": "Most of us think we're done changing.\nAre we?", "claims": ["c-eohi"],
     "codes": ["SY-11", "SY-12", "SY-13", "SY-14", "SY-15"]},
    {"n": 2, "title": "Found 63 years later", "scene": "s05", "span": ("At around fourteen", "And conscientiousness nearly had"),
     "hook": "Rated at 14.\nFound again at 77.\nHad they changed?", "end_y": 0.36, "claims": ["c-sixday", "c-harris2016", "c-harris-limits"],
     "codes": ["SY-41", "SY-42", "SY-43", "SY-44", "SY-45", "SY-46", "SY-47", "SY-48", "SY-49"],
     "extra_text": {"SY-45": [SRC("174 of 1,208 took part", ("They rated themselves", 0.8), v={"x": 0.08, "y": 0.07})]}},
    {"n": 3, "title": "Set like plaster?", "scene": "s04", "span": ("In 2000, two researchers", "the more room there is to change"),
     "hook": "“Character sets like\nplaster by 30.”\nWas he right?", "hook_y": 0.45, "claims": ["c-rankorder", "c-james"],
     "codes": ["SY-34", "SY-35", "SY-36", "SY-37", "SY-38"], "james": True},
    {"n": 4, "title": "Meet your future self", "scene": "s06", "span": ("In 2009", "In every study, those who met"),
     "hook": "Why future-you can feel\nlike someone else", "claims": ["c-fmri2009", "c-vr2011"],
     "codes": ["SY-56", "SY-57", "SY-58", "SY-59"]},
]

# 9:16 crop centres for plates used in the Shorts (image x, y in 0..1)
VFOCUS = {"SY-11": [0.5, 0.5], "SY-12": [0.62, 0.5], "SY-13": [0.4, 0.5], "SY-14": [0.5, 0.55], "SY-15": [0.5, 0.5],
          "SY-41": [0.3, 0.5], "SY-42": [0.45, 0.5], "SY-43": [0.45, 0.6], "SY-44": [0.5, 0.55], "SY-45": [0.4, 0.45],
          "SY-46": [0.7, 0.5], "SY-47": [0.5, 0.5], "SY-48": [0.5, 0.5], "SY-49": [0.5, 0.5], "SY-34": [0.5, 0.5],
          "SY-35": [0.55, 0.6], "SY-36": [0.4, 0.5], "SY-37": [0.5, 0.45], "SY-38": [0.5, 0.55], "SY-56": [0.6, 0.5],
          "SY-57": [0.5, 0.5], "SY-58": [0.5, 0.45], "SY-59": [0.4, 0.5]}


def remap_cue(c: dict, scene: str, first: int) -> dict:
    out = dict(c, scene="s1")
    if "sentence" in out:
        out["sentence"] = out["sentence"] - first
    return out


def build_short(sh: dict, main: dict, manifest: dict, sources: dict, register: dict) -> tuple[str, dict]:
    sid = f"{PID}-short{sh['n']}"
    music_rel = f"assets/music/score_short{sh['n']}.mp3"     # cut by tools/make_score_stranger.py
    short_music = ({"file": music_rel, "volume": SCRIPT["music"]["volume"]}
                   if SCRIPT.get("music") and (PDIR / music_rel).exists() else None)
    sc = sh["scene"]
    a, b = (phrase_cue(sc, ph)["sentence"] for ph in sh["span"])
    # keep the film's paragraph breaks and per-paragraph delivery for the sentences in the span
    from studio.tts import chunk_paragraphs
    scene = next(x for x in SCRIPT["scenes"] if x["id"] == sc)
    paras, expr, k = {}, [], 0
    for p, sents in chunk_paragraphs(scene["narration"]):
        for sent in sents:
            if a <= k <= b:
                paras.setdefault(p, []).append(sent)
            k += 1
    text = "\n\n".join(" ".join(v) for v in paras.values())
    expr = [scene["expressivity"][p] for p in paras] if isinstance(scene.get("expressivity"), list) else None
    assert split_sentences(text) == SENTS[sc][a:b + 1], f"Short {sh['n']}: span does not split cleanly"
    script = {
        "id": sid, "title": sh["title"], "kind": "short", "format": {"width": 1080, "height": 1920, "fps": 30},
        "voice": SCRIPT["voice"], "music": short_music, "transition": {"type": "fade", "duration": 0.6},
        "subtitles": {"burn": True}, "series": SCRIPT.get("series", "general"),
        "source_film": PID, "source_span": f"{sc} sentences {a}-{b} (verbatim from the approved script)",
        "scenes": [{"id": "s1", "chapter": sh["title"], "narration": text, "claims": sh["claims"],
                    **({"expressivity": expr} if expr else {}),
                    "direction": f"Short {sh['n']}: verbatim span of {PID} {sc}·{a}–{sc}·{b}. See cinematic.json.",
                    "background": {"type": "color", "color": "#0e1116", "color2": "#1f2a36", "motion": "static"},
                    "layers": []}],
    }
    # shots: the main plan's shots in this span, re-anchored to the Short's single scene
    picked = []
    for s in main["shots"]:
        if s["scene"] != sc or s["kind"] == "color":
            continue
        st = s.get("start", {})
        if st.get("at") == "start":
            continue
        k = st.get("sentence", 0)
        if s["id"].endswith("-james") or s.get("src") in sh["codes"] or (s["kind"] == "diagram" and sh["n"] in (2, 3)):
            if a <= k <= b:
                picked.append(s)
            elif k < a and s.get("src") in sh["codes"]:
                picked.append(s)    # a shot already running when the span begins
    shots = []
    for i, s in enumerate(picked):
        s2 = json.loads(json.dumps(s))
        s2["scene"] = "s1"
        if i == 0:
            s2.pop("start", None); s2.pop("transition", None)
        else:
            s2["start"] = remap_cue(s2["start"], sc, a)
        for t in s2.get("texts", []):
            t["cue"] = remap_cue(t["cue"], sc, a)
            if "until_cue" in t:
                t["until_cue"] = remap_cue(t["until_cue"], sc, a)
        if "diagram" in s2 and "cue" in s2["diagram"]:
            s2["diagram"]["cue"] = remap_cue(s2["diagram"]["cue"], sc, a)
        if s2.get("src") in VFOCUS and "vfocus" not in s2:
            s2["vfocus"] = VFOCUS[s2["src"]]
        s2["texts"] = [t for t in s2.get("texts", []) if t["cue"].get("sentence", 0) >= 0
                       and t["cue"].get("sentence", 0) <= b - a]
        for t in sh.get("extra_text", {}).get(s2.get("src"), []):
            ph, off = t["cue"]
            s2["texts"].append(dict(t, cue=remap_cue(phrase_cue(sc, ph, off), sc, a)))
        if not s2["texts"]:
            s2.pop("texts")
        shots.append(s2)
    # drop shots whose start fell before the span (keep only the last such one, as the opener)
    while len(shots) > 1 and shots[1].get("start", {}).get("sentence", 0) < 0:
        shots.pop(0)
        shots[0].pop("start", None); shots[0].pop("transition", None)
    for s in shots[1:]:
        if s["start"].get("sentence", 0) < 0:
            s["start"]["sentence"] = 0
    hook = {"text": sh["hook"], "style": "quote", "reveal": "words", "at": 0.15, "until": 2.9, "x": 0.5, "y": sh.get("hook_y", 0.2)}
    for t in shots[0].get("texts", []) + ([shots[0]["diagram"]] if "diagram" in shots[0] else []):
        if t.get("cue", {}).get("sentence", 99) == 0 and t["cue"].get("offset", 0) < 3.1:
            t["cue"]["offset"] = 3.1     # keep the opening shot's own texts and diagram clear of the hook
    if shots[0]["kind"] == "diagram":
        # a diagram draws its title and counter from the first frame: open on its plate alone,
        # with the hook, and wipe to the diagram once the hook has gone
        d = shots[0]
        shots.insert(0, {"id": f"{d['id']}-hook", "scene": "s1", "kind": "plate", "src": d["src"],
                         "dim": d.get("dim", 0.62), "blur": d.get("blur", 6), "camera": d["camera"],
                         "atmosphere": d.get("atmosphere", ATMOS)})
        if "vfocus" in d:
            shots[0]["vfocus"] = d["vfocus"]
        d["start"] = {"scene": "s1", "sentence": 0, "offset": 2.9}
        d["transition"] = {"kind": "maskWipe", "duration": 0.7}
    shots[0].setdefault("texts", []).insert(0, hook)
    shots[-1].setdefault("texts", []).append(
        {"text": "Full film on the channel", "style": "label", "align": "center",
         "cue": {"scene": "s1", "sentence": b - a, "edge": "end", "offset": 0.3}, "x": 0.5, "y": sh.get("end_y", 0.5)})
    sfx = [dict(fx, cue=remap_cue(fx["cue"], sc, a)) for fx in main.get("sfx", [])
           if fx["cue"].get("scene") == sc and "sentence" in fx["cue"] and a <= fx["cue"]["sentence"] <= b]
    plan = {"about": f"9:16 Short {sh['n']} of {PID}: shots, texts and diagrams reused from the main film's plan "
                     f"(generated by tools/plan_stranger.py). Render with remotion-render --vertical.",
            "lead_in": 0.3, "outro_extra": 1.2, "fade_out": 1.2,
            "music": {"start_offset": 0.0, "fade_in": 0.2, "fade_out": 1.6},
            "shots": shots, "sfx": sfx}

    # sources and claims: only what this Short's narration uses
    claims = [c for c in sources["claims"] if c["id"] in sh["claims"]]
    used_src = {ev["source"] for c in claims for ev in c["evidence"]}
    src_json = {"sources": [s for s in sources["sources"] if s["id"] in used_src], "claims": claims}

    # image manifest subset and licence register subset
    codes = {s["src"] for s in shots if s.get("src", "").startswith("SY-")}
    man = dict(manifest, project=sid, shots=[s for s in manifest["shots"] if s["code"] in codes])
    paths = {fx["file"] for fx in sfx} | ({JAMES} if sh.get("james") else set()) | ({music_rel} if short_music else set())
    for s in man["shots"]:
        stem = Path(s["file"]).stem
        paths.add(f"assets/generated/{stem}.jpg")
    reg = {"assets": [r for r in register["assets"] if r["path"] in paths]}
    return sid, {"script": script, "plan": plan, "sources": src_json, "manifest": man, "register": reg, "paths": paths}


# Storyboard holds at the end of each scene (seconds added to the natural end): the 4 s title hold,
# end-of-chapter holds on SY-18, SY-54 and SY-64, and about 2.5 s chapter cards. Applied as each scene's
# `min_duration` once the real narration exists (outside the approved script and assets fingerprints).
HOLDS = {}              # pace first (owner, v2): no storyboard holds; pauses stay under a second
OUTRO_EXTRA = 1.5       # short closing hold on the shoreline after the last word


def apply_holds(check_only: bool) -> float | None:
    if len(NARR) != len(SENTS):
        return None
    from studio.render import build_timeline
    script = load(PDIR / "script.json")
    base = {k: v for k, v in script.items()}
    base["scenes"] = [{k: v for k, v in sc.items() if k != "min_duration"} for sc in script["scenes"]]
    tl = build_timeline(base, {k: v["duration"] for k, v in NARR.items()}, lead_first=0.35, outro_extra=OUTRO_EXTRA)
    changed = False
    for sc, t in zip(script["scenes"], tl["scenes"]):
        want = round(t["duration"] + HOLDS.get(sc["id"], 0.0), 2) if sc["id"] in HOLDS else None
        if want is None:
            changed |= sc.pop("min_duration", None) is not None
        elif sc.get("min_duration") != want:
            sc["min_duration"] = want
            changed = True
    if changed and not check_only:
        dump(PDIR / "script.json", script)
    tl2 = build_timeline(script, {k: v["duration"] for k, v in NARR.items()}, lead_first=0.35, outro_extra=OUTRO_EXTRA)
    return tl2["total"]


def register_sfx(register: dict) -> None:
    """(Re)generate the in-house sound effects and register them as owned assets."""
    import datetime
    sys.path.insert(0, str(ROOT / "tools"))
    from make_sfx import make
    from studio.util import sha256_file
    made = make(PDIR / SFX_DIR)
    now = datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")
    for name, desc in made.items():
        rel = f"{SFX_DIR}/{name}.wav"
        sha = sha256_file(PDIR / rel)
        old = next((r for r in register["assets"] if r["path"] == rel), None)
        if old and old.get("sha256") == sha:
            continue
        entry = {"path": rel, "type": "sfx", "source": "generated",
                 "generator": "tools/make_sfx.py (FFmpeg audio synthesis, seeded, no samples)",
                 "license": "Owned (generated in-house)", "commercial_use": True, "attribution_required": False,
                 "title": f"Sound effect: {name} (original)", "note": desc, "retrieved_at": now, "sha256": sha}
        if old:
            register["assets"].remove(old)
        register["assets"].append(entry)
    dump(PDIR / "assets.json", register)


# ------------------------------------------------------------------------- main --
def main(check_only: bool) -> int:
    manifest = load(PDIR / "image_manifest.json")
    codes = {s["code"] for s in manifest["shots"]}
    register = load(PDIR / "assets.json")

    # the William James portrait: same public-domain file and register entry as in why-life-feels-shorter
    if not check_only and not (PDIR / JAMES).exists():
        (PDIR / JAMES).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(JAMES_SRC, PDIR / JAMES)
    if not any(r["path"] == JAMES for r in register["assets"]):
        src = next(r for r in load(ROOT / "projects/why-life-feels-shorter/assets.json")["assets"]
                   if r["path"].endswith("james-by-notman-1880-jpg.jpg"))
        entry = {k: v for k, v in src.items() if k != "provenance_file"}
        entry["path"] = JAMES
        entry["note"] = "Byte-identical copy of the public-domain portrait registered in why-life-feels-shorter (same sha256)."
        register["assets"].append(entry)
        if not check_only:
            dump(PDIR / "assets.json", register)

    if not check_only:
        register_sfx(register)
    total = apply_holds(check_only)
    if total:
        print(f"runtime: {int(total // 60)}:{total % 60:04.1f}")
    plan = build_main()
    probs = check_plan(plan, SCRIPT, codes, PDIR)
    out = []
    for sh in SHORTS:
        sid, parts = build_short(sh, plan, manifest, load(PDIR / "sources.json"), register)
        p2 = check_plan(parts["plan"], parts["script"], {s["code"] for s in parts["manifest"]["shots"]}, PDIR)
        probs += [f"{sid}: {x}" for x in p2]
        out.append((sid, parts))
    if probs:
        print("PROBLEMS:\n  " + "\n  ".join(probs))
        return 1
    print(f"main plan: {len(plan['shots'])} shots, "
          f"{sum(len(s.get('texts', [])) for s in plan['shots'])} texts, "
          f"{sum('diagram' in s for s in plan['shots'])} diagrams")
    for sid, parts in out:
        words = len(parts["script"]["scenes"][0]["narration"].split())
        print(f"{sid}: {len(parts['plan']['shots'])} shots, {words} words ≈ {words / WPM * 60:.0f} s narration, "
              f"{len(parts['manifest']['shots'])} plates, {len(parts['sources']['claims'])} claims")
    if check_only:
        return 0

    dump(PDIR / "cinematic.json", plan)
    for sid, parts in out:
        d = ROOT / "projects" / sid
        for sub in ("assets/generated", "assets/provenance", "assets/sfx", "assets/visuals", "assets/music"):
            (d / sub).mkdir(parents=True, exist_ok=True)
        dump(d / "script.json", parts["script"])
        dump(d / "cinematic.json", parts["plan"])
        dump(d / "sources.json", parts["sources"])
        dump(d / "image_manifest.json", parts["manifest"])
        dump(d / "assets.json", parts["register"])
        for rel in parts["paths"]:
            if not (d / rel).exists() or not filecmp.cmp(PDIR / rel, d / rel, shallow=False):
                shutil.copy2(PDIR / rel, d / rel)
        for r in parts["register"]["assets"]:
            pf = r.get("provenance_file")
            if pf and (PDIR / pf).exists():
                shutil.copy2(PDIR / pf, d / pf)
    return 0


if __name__ == "__main__":
    raise SystemExit(main("--check" in sys.argv))
