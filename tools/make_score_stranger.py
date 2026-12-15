"""Cut the music score for 'The Stranger You Will Become' from Kevin MacLeod tracks (CC BY 4.0),
timed to the film's real narration, and register it.

    python tools/make_score_stranger.py <folder with the source mp3s>

The source files come from the Internet Archive item `incompetech-music-archive-2022-a`
(Kevin MacLeod's own release of his catalogue, licensed CC BY 4.0). Output, in the main project:

  assets/music/score.mp3            the film's score: one track per act, crossfaded at chapter changes
  assets/music/score_short<n>.mp3   for each Short, the score from where its passage sits in the film

Each segment is level-matched (whole-track loudness to -20 LUFS) and crossfaded over 3 s. Every
output is registered in assets.json as a CC BY 4.0 derivative with the required attribution.
Run tools/plan_stranger.py afterwards: it copies each Short's excerpt into the Short's project.
"""
from __future__ import annotations

import datetime
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from studio import remotion_bridge as RB  # noqa: E402
from studio.project import Project  # noqa: E402
from studio.util import run_ffmpeg, sha256_file  # noqa: E402

PID = "the-stranger-you-will-become"
ITEM = "https://archive.org/details/incompetech-music-archive-2022-a"
TRACKS = {
    "passing": ("On the Passing of Time", "On_the_Passing_of_Time.mp3"),
    "clean": ("Clean Soul", "Clean_Soul.mp3"),
    "medit": ("Meditation Impromptu 02", "Meditation_Impromptu_02.mp3"),
}
TARGET_LUFS = -20.0
XF = 3.0                 # crossfade at chapter changes (s)
# act structure: (track, seconds into the track at the act's start, first scene of the act)
ACTS = [("passing", 0.0, "s01"), ("clean", 0.0, "s02"), ("medit", 0.0, "s05"), ("passing", None, "s07")]
ENDING_PEAK = 92.0       # 'On the Passing of Time' swells from about 90 s: land it on "Then look ahead"
SHORT_PHRASE = {1: ("s02", "They asked more"), 2: ("s05", "At around fourteen"),
                3: ("s04", "In 2000, two researchers"), 4: ("s06", "In 2009")}


def attribution(title: str) -> str:
    return (f'"{title}" Kevin MacLeod (incompetech.com). Licensed under Creative Commons: '
            f'By Attribution 4.0 License, http://creativecommons.org/licenses/by/4.0/')


def lufs(path: Path) -> float:
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostdin", "-i", str(path), "-af", "ebur128", "-f", "null", "-"],
                       capture_output=True, text=True)
    return float(re.findall(r"I:\s+(-?[\d.]+) LUFS", r.stderr)[-1])


def main(src_dir: Path) -> None:
    pr = Project(PID)
    script = pr.load_script()
    plan = json.loads((pr.dir / "cinematic.json").read_text(encoding="utf-8"))
    props, tl, timings = RB.build_props(pr, plan, "production", None, None)
    total = props["duration"]
    start = {s["id"]: s["start"] for s in tl["scenes"]}
    peak_at = RB._cue_time({**RB_phrase(plan, "Then look ahead")}, tl, timings)

    files = {k: src_dir / f for k, (_, f) in TRACKS.items()}
    gains = {k: TARGET_LUFS - lufs(p) for k, p in files.items()}
    inputs, graph, labels = [], [], []
    for i, (key, t_in, scene) in enumerate(ACTS):
        f_in = 0.0 if i == 0 else start[scene] - XF / 2
        f_out = total if i == len(ACTS) - 1 else start[ACTS[i + 1][2]] + XF / 2
        if t_in is None:
            t_in = max(0.0, ENDING_PEAK - (peak_at - f_in))
        inputs += ["-i", str(files[key])]
        chain = (f"[{i}:a]aresample=48000,aformat=channel_layouts=stereo,"
                 f"atrim={t_in:.3f}:{t_in + f_out - f_in:.3f},asetpts=PTS-STARTPTS,volume={gains[key]:.2f}dB")
        if i:
            chain += f",afade=t=in:d={XF}"
        if i < len(ACTS) - 1:
            chain += f",afade=t=out:st={f_out - f_in - XF:.3f}:d={XF}"
        ms = int(round(f_in * 1000))
        graph.append(chain + f",adelay={ms}|{ms}[a{i}]")
        labels.append(f"[a{i}]")
        print(f"  {scene}+: {TRACKS[key][0]} from {t_in:.1f}s, film {f_in:.1f}-{f_out:.1f}s, {gains[key]:+.1f} dB")
    graph.append(f"{''.join(labels)}amix=inputs={len(labels)}:normalize=0,atrim=0:{total:.3f}[out]")
    music = pr.dir / "assets" / "music"
    music.mkdir(parents=True, exist_ok=True)
    score = music / "score.mp3"
    run_ffmpeg([*inputs, "-filter_complex", ";".join(graph), "-map", "[out]", "-c:a", "libmp3lame", "-b:a", "192k",
                str(score)])

    # Shorts: the score from where each Short's passage sits in the film
    excerpts = {}
    for n, (sc, phrase) in SHORT_PHRASE.items():
        t0 = max(0.0, RB._cue_time(RB_phrase(plan, phrase, sc), tl, timings) - 0.3)
        out = music / f"score_short{n}.mp3"
        run_ffmpeg(["-ss", f"{t0:.3f}", "-t", "75", "-i", str(score), "-c:a", "libmp3lame", "-b:a", "192k", str(out)])
        excerpts[n] = (out, t0)

    # register
    reg_path = pr.assets_path
    reg = json.loads(reg_path.read_text(encoding="utf-8"))
    now = datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")
    used = [TRACKS[k][0] for k in dict.fromkeys(a[0] for a in ACTS)]
    base = {"type": "music", "source": "archive.org (Kevin MacLeod, incompetech.com)", "source_url": ITEM,
            "author": "Kevin MacLeod", "license": "CC BY 4.0", "commercial_use": True,
            "attribution_required": True, "attribution": " | ".join(attribution(t) for t in used),
            "license_evidence": ("Internet Archive item metadata licenseurl https://creativecommons.org/licenses/by/4.0/ "
                                 "(Kevin MacLeod's own release of the incompetech catalogue); incompetech.com tracks are "
                                 "offered under CC BY 4.0. The same tracks are on Wikimedia Commons under CC BY 3.0."),
            "modifications": "cut, level-matched and crossfaded into one score timed to the narration",
            "retrieved_at": now}
    entries = {"assets/music/score.mp3": dict(base, title="Score: " + ", ".join(used) + " (edited)")}
    for n, (out, t0) in excerpts.items():
        entries[f"assets/music/score_short{n}.mp3"] = dict(
            base, title=f"Score excerpt for Short {n} (from {t0:.1f} s of the film's score)")
    reg["assets"] = [a for a in reg["assets"] if a["path"] not in entries and a["path"] != "assets/music/pad.wav"]
    for rel, e in entries.items():
        reg["assets"].append(dict(e, path=rel, sha256=sha256_file(pr.dir / rel)))
    reg_path.write_text(json.dumps(reg, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"score: {score.relative_to(ROOT)} ({total:.1f}s); excerpts: {', '.join(str(n) for n in excerpts)}")


def RB_phrase(plan: dict, phrase: str, scene: str = "s07") -> dict:
    """A cue on the first word of `phrase` in `scene` (same rule as tools/plan_stranger.py)."""
    sys.path.insert(0, str(ROOT / "tools"))
    import plan_stranger
    return plan_stranger.phrase_cue(scene, phrase)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
