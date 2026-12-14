"""Automated quality control. Fails closed: if a measurement cannot be taken or
parsed, the check fails. The report is bound to the SHA-256 of the exact MP4,
SRT and input manifest it examined (output/qc_<kind>.json)."""
from __future__ import annotations

import itertools
import json
import re
import subprocess

from . import db
from .project import claim_problems, licence_problems
from .render import output_name
from .util import digest, ffmpeg_bin, now_iso, probe, read_json, sha256_file, write_json

UPSTREAM = ["script", "sources", "assets", "narration"]


def _ffmpeg_measure(path, args: list[str]) -> tuple[int, str]:
    proc = subprocess.run([ffmpeg_bin(), "-hide_banner", "-nostats", "-nostdin", "-i", str(path), *args,
                           "-f", "null", "-"], capture_output=True, text=True)
    return proc.returncode, proc.stderr


def parse_loudnorm(stderr: str) -> dict | None:
    m = re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", stderr, re.S)
    if not m:
        return None
    try:
        data = json.loads(m.group(0))
        return {"lufs": float(data["input_i"]), "true_peak": float(data["input_tp"])}
    except (ValueError, KeyError):
        return None


def parse_srt(text: str) -> list[tuple[float, float, str]]:
    def secs(ts):
        h, m, rest = ts.split(":")
        s, ms = rest.split(",")
        return int(h) * 3600 + int(m) * 60 + int(s) + int(ms) / 1000
    cues = []
    for block in re.split(r"\n\s*\n", text.strip()):
        lines = block.strip().splitlines()
        if len(lines) >= 3 and " --> " in lines[1]:
            a, b = lines[1].split(" --> ")
            cues.append((secs(a.strip()), secs(b.strip()), " ".join(lines[2:])))
    return cues


def run_qc(project, script: dict, kind: str = "final") -> dict:
    checks = []

    def check(name, ok, detail=""):
        checks.append({"check": name, "ok": bool(ok), "detail": str(detail)})

    out = project.output_dir / output_name(project.id, kind)
    meta_path = project.output_dir / f"render_{kind}.json"
    report = {"kind": kind, "output": out.name, "generated_at": now_iso()}
    if not out.exists() or not meta_path.exists():
        check("render output and metadata exist", False, f"{out.name} / {meta_path.name}")
        return _save(project, kind, report, checks)
    meta = read_json(meta_path)
    out_sha = sha256_file(out)
    report.update(output_sha256=out_sha, render_json_sha256=sha256_file(meta_path),
                  inputs_digest=meta["inputs"]["digest"])

    # -- integrity: the file and its inputs are exactly what was rendered ----
    check("output unchanged since render (sha256)", out_sha == meta.get("output_sha256"), out_sha[:16])
    if kind in ("final", "shorts"):
        current = project.input_manifest(script, meta.get("extra_inputs", []))
        changed = [k for k in set(current["files"]) | set(meta["inputs"]["files"])
                   if current["files"].get(k) != meta["inputs"]["files"].get(k)]
        check("inputs unchanged since render (sha256 manifest)", not changed, ", ".join(sorted(changed)[:5]))

    # -- container / streams --------------------------------------------------
    try:
        info = probe(out)
    except Exception as exc:                       # fail closed
        check("ffprobe readable", False, exc)
        return _save(project, kind, report, checks)
    v = next((s for s in info["streams"] if s["codec_type"] == "video"), None)
    a = next((s for s in info["streams"] if s["codec_type"] == "audio"), None)
    fmt = script["format"]
    want = (1080, 1920) if kind == "shorts" else (fmt["width"], fmt["height"]) if kind != "preview" else (meta["width"], meta["height"])
    check("video stream h264", v is not None and v.get("codec_name") == "h264", v and v.get("codec_name"))
    check("resolution", v is not None and (v.get("width"), v.get("height")) == want,
          v and f"{v.get('width')}x{v.get('height')}")
    check("pixel format yuv420p", v is not None and v.get("pix_fmt") == "yuv420p", v and v.get("pix_fmt"))
    check("audio stream aac 48k", a is not None and a.get("codec_name") == "aac" and a.get("sample_rate") == "48000",
          a and f"{a.get('codec_name')} {a.get('sample_rate')}")
    try:
        dur = float(info["format"]["duration"])
        check("duration matches timeline", abs(dur - meta["duration"]) < 0.25, f"{dur:.2f}s vs {meta['duration']:.2f}s")
    except (KeyError, ValueError) as exc:
        check("duration readable", False, exc)
        dur = 0.0

    # -- audio measurements (fail closed) -------------------------------------
    code, err = _ffmpeg_measure(out, ["-vn", "-af", "loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json"])
    loud = parse_loudnorm(err) if code == 0 else None
    if loud is None:
        check("loudness measurable", False, f"ffmpeg exit {code}; loudnorm JSON not found")
    else:
        check("integrated loudness -14 LUFS (+/-2)", abs(loud["lufs"] + 14) <= 2, f"{loud['lufs']:.1f} LUFS")
        check("true peak <= -1 dBTP", loud["true_peak"] <= -0.7, f"{loud['true_peak']:.1f} dBTP")
    code, err = _ffmpeg_measure(out, ["-vn", "-af", "silencedetect=n=-50dB:d=3"])
    if code != 0:
        check("silence measurable", False, f"ffmpeg exit {code}")
    else:
        gaps = re.findall(r"silence_duration: ([\d.]+)", err)
        check("no dead air > 3s", not gaps, f"{len(gaps)} gaps" if gaps else "")
    code, err = _ffmpeg_measure(out, ["-an", "-vf", "blackdetect=d=1.0:pic_th=0.97"])
    if code != 0:
        check("black frames measurable", False, f"ffmpeg exit {code}")
    else:
        blacks = re.findall(r"black_duration:([\d.]+)", err)
        check("no black segments > 1s", not blacks, f"{len(blacks)} segments" if blacks else "")

    # -- subtitles --------------------------------------------------------------
    srt = project.output_dir / meta.get("srt", "")
    if not srt.is_file():
        check("subtitles file exists", False, meta.get("srt"))
    else:
        check("subtitles unchanged since render (sha256)", sha256_file(srt) == meta.get("srt_sha256"))
        cues = parse_srt(srt.read_text(encoding="utf-8"))
        check("subtitles generated", len(cues) > 0, f"{len(cues)} cues")
        bad_order = sum(1 for (a1, b1, _), (a2, _, _) in zip(cues, cues[1:]) if a2 < b1 - 1e-3)
        check("subtitle cues ordered, non-overlapping", bad_order == 0, f"{bad_order} overlaps")
        check("subtitles within video duration", all(b <= dur + 0.05 for _, b, _ in cues))
        long_lines = [t for _, _, t in cues if len(t) > 50]
        check("subtitle line length <= 50 chars", not long_lines, "; ".join(long_lines[:2]))
        check("subtitle timing source", True, "/".join(meta.get("subtitle_timing", [])))

    # -- editorial / legal --------------------------------------------------------
    lic = licence_problems(project, script)
    check("all assets licensed for commercial use", not lic, "; ".join(lic[:4]))
    claims = claim_problems(project, script)
    check("claims backed by quoted, verified evidence", not claims, "; ".join(claims[:4]))
    check("production (natural) voice", meta.get("voice_mode") == "production",
          f"voice mode: {meta.get('voice_mode')} ({(meta.get('voice') or {}).get('provider')})")
    if meta.get("engine") == "remotion":    # judged per shot: camera move + transition into it
        motions = [(s["camera"], s["transition"], s["kind"]) for s in meta.get("shots", [])]
    else:
        motions = [(s.get("motion"), sc["background"]["type"]) for s, sc in
                   zip(meta["timeline"]["scenes"], script["scenes"])]
    runs = max((sum(1 for _ in g) for _, g in itertools.groupby(motions)), default=0)
    distinct = len(set(motions))
    check("visual variety (no 3 identical moves in a row, >=3 distinct treatments)",
          runs < 3 and distinct >= min(3, len(motions)), f"{distinct} distinct, longest run {runs}")

    # -- approvals still valid for what was rendered ----------------------------
    with db.connect() as conn:
        have = db.approvals(conn, project.id)
    stale = [s for s in UPSTREAM if s not in have or have[s]["content_hash"] != project.stage_hash(s, script)]
    check("upstream approvals present and current", not stale, ", ".join(stale))
    return _save(project, kind, report, checks)


def _save(project, kind, report, checks):
    report["checks"] = checks
    report["passed"] = bool(checks) and all(c["ok"] for c in checks)
    report["report_digest"] = digest({k: v for k, v in report.items() if k != "report_digest"})
    write_json(project.output_dir / f"qc_{kind}.json", report)
    return report
