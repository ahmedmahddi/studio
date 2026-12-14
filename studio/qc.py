"""Automated quality control on a finished render. Writes output/qc.json."""
from __future__ import annotations

import json
import re
import subprocess

from .project import licence_problems
from .util import ffmpeg_bin, probe, read_json, write_json


def _measure(path, af: str) -> str:
    proc = subprocess.run([ffmpeg_bin(), "-hide_banner", "-nostats", "-i", str(path),
                           "-af", af, "-vn", "-f", "null", "-"], capture_output=True, text=True)
    return proc.stderr


def _black(path) -> str:
    proc = subprocess.run([ffmpeg_bin(), "-hide_banner", "-nostats", "-i", str(path), "-an",
                           "-vf", "blackdetect=d=1.0:pic_th=0.97", "-f", "null", "-"],
                          capture_output=True, text=True)
    return proc.stderr


def run_qc(project, script: dict) -> dict:
    out = project.output_dir / f"{project.id}.mp4"
    checks = []

    def check(name, ok, detail=""):
        checks.append({"check": name, "ok": bool(ok), "detail": detail})

    if not out.exists():
        check("output exists", False, str(out))
        return _save(project, checks)
    meta = read_json(project.output_dir / "render.json")
    info = probe(out)
    v = next((s for s in info["streams"] if s["codec_type"] == "video"), None)
    a = next((s for s in info["streams"] if s["codec_type"] == "audio"), None)
    fmt = script["format"]
    check("video stream h264", v and v["codec_name"] == "h264", v and v["codec_name"])
    check("resolution", v and (v["width"], v["height"]) == (fmt["width"], fmt["height"]),
          v and f"{v['width']}x{v['height']}")
    check("pixel format yuv420p", v and v.get("pix_fmt") == "yuv420p", v and v.get("pix_fmt"))
    check("audio stream aac 48k", a and a["codec_name"] == "aac" and a["sample_rate"] == "48000",
          a and f"{a['codec_name']} {a['sample_rate']}")
    dur = float(info["format"]["duration"])
    check("duration matches timeline", abs(dur - meta["duration"]) < 0.25,
          f"{dur:.2f}s vs {meta['duration']:.2f}s")

    if a:
        m = re.search(r"\{[^{}]*\"input_i\"[^{}]*\}",
                      _measure(out, "loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json"), re.S)
        if m:
            loud = json.loads(m.group(0))
            lufs, tp = float(loud["input_i"]), float(loud["input_tp"])
            check("integrated loudness -14 LUFS (+/-2)", abs(lufs + 14) <= 2, f"{lufs:.1f} LUFS")
            check("true peak <= -1 dBTP", tp <= -1.0 + 0.3, f"{tp:.1f} dBTP")
        silences = re.findall(r"silence_duration: ([\d.]+)",
                              _measure(out, "silencedetect=n=-50dB:d=3"))
        check("no dead air > 3s", not silences, f"{len(silences)} gaps" if silences else "")

    blacks = re.findall(r"black_duration:([\d.]+)", _black(out))
    check("no black segments > 1s", not blacks, f"{len(blacks)} segments" if blacks else "")

    srt = project.output_dir / f"{project.id}.srt"
    n_cues = srt.read_text(encoding="utf-8").count(" --> ") if srt.exists() else 0
    check("subtitles generated", n_cues > 0, f"{n_cues} cues")

    lic = licence_problems(project, script)
    check("all assets licensed for commercial use", not lic, "; ".join(lic))
    sources = read_json(project.sources_path)
    unverified = [c["claim"] for c in sources.get("claims", []) if not c.get("verified")]
    check("sources listed", bool(sources.get("sources")), f"{len(sources.get('sources', []))} sources")
    check("all claims verified", not unverified, "; ".join(unverified[:3]))
    return _save(project, checks)


def _save(project, checks):
    report = {"passed": all(c["ok"] for c in checks), "checks": checks}
    write_json(project.output_dir / "qc.json", report)
    return report
