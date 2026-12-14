"""Command-line entry point:  python -m studio <command> ...

Typical flow for one project (others can run at the same time in other terminals):
  new  ->  (write script/sources/assets)  ->  approve script, sources, assets
       ->  narrate  ->  approve narration  ->  render  ->  qc  ->  approve final
"""
from __future__ import annotations

import argparse
import sys

from . import db
from .project import Project, licence_problems
from .util import StudioError

GATES = {
    "narrate": ["script"],
    "render": ["script", "sources", "assets", "narration"],
}


def _check_gates(conn, project: Project, step: str) -> None:
    """Refuse to proceed unless each required checkpoint is approved AND the
    approved content is unchanged since approval."""
    have = db.approvals(conn, project.id)
    missing, stale = [], []
    for stage in GATES[step]:
        if stage not in have:
            missing.append(stage)
        elif have[stage]["content_hash"] != project.stage_hash(stage):
            stale.append(stage)
    if missing or stale:
        msg = []
        if missing:
            msg.append("not approved: " + ", ".join(missing))
        if stale:
            msg.append("changed since approval: " + ", ".join(stale))
        raise StudioError(f"Cannot {step} '{project.id}' ({'; '.join(msg)}).\n"
                          f"Review, then: python -m studio approve {project.id} <stage>")


def cmd_new(a):
    p = Project(a.project)
    with db.connect() as conn:
        db.create_project(conn, a.project, a.title, a.series, a.kind)
    p.scaffold(a.title, a.kind)
    print(f"Created {p.dir}")


def cmd_list(a):
    with db.connect() as conn:
        rows = conn.execute("SELECT * FROM projects ORDER BY series_id, id").fetchall()
        for r in rows:
            ok = db.approvals(conn, r["id"])
            marks = " ".join(("[x]" if s in ok else "[ ]") + s for s in db.STAGES)
            print(f"{r['series_id']:<16} {r['id']:<28} {r['kind']:<5} {r['status']:<12} {marks}")
        if not rows:
            print("No projects yet. Try: python -m studio sample")


def cmd_status(a):
    p = Project(a.project)
    with db.connect() as conn:
        row = db.get_project(conn, a.project)
        ok = db.approvals(conn, a.project)
        print(f"{row['title']}  [{row['kind']}]  status={row['status']}  series={row['series_id']}")
        for s in db.STAGES:
            if s in ok:
                fresh = ok[s]["content_hash"] == p.stage_hash(s)
                print(f"  {s:<10} approved by {ok[s]['approved_by']} at {ok[s]['approved_at']}"
                      + ("" if fresh else "  ** CHANGED SINCE APPROVAL **"))
            else:
                print(f"  {s:<10} pending")
        renders = conn.execute("SELECT * FROM renders WHERE project_id=? ORDER BY id DESC LIMIT 3",
                               (a.project,)).fetchall()
        for r in renders:
            print(f"  render #{r['id']} {r['mode']} {r['status']} {r['duration'] or ''} {r['error'] or ''}")


def cmd_approve(a):
    p = Project(a.project)
    with db.connect() as conn:
        db.get_project(conn, a.project)
        if a.stage == "final":
            import json
            qc = p.output_dir / "qc.json"
            if not qc.exists() or not json.loads(qc.read_text())["passed"]:
                raise StudioError("Final approval requires a passing QC report (python -m studio qc).")
        if a.stage == "assets":
            problems = licence_problems(p, p.load_script())
            if problems:
                raise StudioError("Licence register incomplete:\n  - " + "\n  - ".join(problems))
        db.approve(conn, a.project, a.stage, a.by, a.note, p.stage_hash(a.stage))
        if a.stage == "final":
            db.set_status(conn, a.project, "ready_to_publish")
    print(f"Approved {a.stage} for {a.project}")


def cmd_revoke(a):
    with db.connect() as conn:
        db.revoke(conn, a.project, a.stage)
    print(f"Revoked {a.stage} for {a.project}")


def cmd_narrate(a):
    from .tts import narrate
    p = Project(a.project)
    script = p.load_script()
    with db.connect() as conn:
        db.get_project(conn, a.project)
        _check_gates(conn, p, "narrate")
    durs = narrate(p, script, force=a.force)
    total = sum(durs.values())
    print(f"Narration ready: {len(durs)} scenes, {total:.1f}s of speech. "
          f"Listen in {p.narration_dir}, then approve 'narration'.")
    with db.connect() as conn:
        db.set_status(conn, a.project, "narrated")


def cmd_render(a):
    from .render import acquire_lock, render
    from .tts import narrate
    p = Project(a.project)
    script = p.load_script()
    with db.connect() as conn:
        db.get_project(conn, a.project)
        if not a.preview:
            _check_gates(conn, p, "render")
        rid = db.start_render(conn, a.project, "preview" if a.preview else "final")
    lock = acquire_lock(p)
    try:
        # Previews may synthesise narration on the fly; final renders use exactly what was approved.
        durs = narrate(p, script) if a.preview else _approved_durations(p, script)
        meta = render(p, script, durs, preview=a.preview)
    except Exception as exc:
        with db.connect() as conn:
            db.finish_render(conn, rid, "failed", error=str(exc)[:500])
        raise
    finally:
        lock.unlink(missing_ok=True)
    with db.connect() as conn:
        db.finish_render(conn, rid, "ok", meta["output"], meta["duration"])
        if not a.preview:
            db.set_status(conn, a.project, "rendered")
    print(f"Done: {p.output_dir / meta['output']} ({meta['duration']:.1f}s)")


def _approved_durations(p: Project, script: dict) -> dict:
    from .util import media_duration
    out = {}
    for sc in script["scenes"]:
        wav = p.narration_dir / f"{sc['id']}.wav"
        if sc.get("narration", "").strip():
            if not wav.exists():
                raise StudioError(f"Missing narration {wav}; run narrate first.")
            out[sc["id"]] = media_duration(wav)
    return out


def cmd_qc(a):
    from .qc import run_qc
    p = Project(a.project)
    report = run_qc(p, p.load_script())
    for c in report["checks"]:
        print(f"  [{'PASS' if c['ok'] else 'FAIL'}] {c['check']}  {c['detail']}")
    print("QC PASSED" if report["passed"] else "QC FAILED")
    with db.connect() as conn:
        db.set_status(conn, a.project, "qc_passed" if report["passed"] else "qc_failed")
    if not report["passed"]:
        sys.exit(2)


def cmd_doctor(a):
    """Inspect this machine: tools, FFmpeg capabilities, voices, resources."""
    import os, platform, shutil, subprocess
    ok = True

    def line(good, name, detail=""):
        nonlocal ok
        ok = ok and good is not False
        tag = {True: "OK  ", False: "FAIL", None: "INFO"}[good]
        print(f"  [{tag}] {name}  {detail}")

    line(sys.version_info >= (3, 10), "Python >= 3.10", platform.python_version())
    line(None, "OS", platform.platform())
    line(None, "CPU cores", str(os.cpu_count()))
    free = shutil.disk_usage(".").free / 1e9
    line(free > 10, "free disk > 10 GB", f"{free:.0f} GB")
    ff = shutil.which(os.environ.get("FFMPEG", "ffmpeg"))
    line(bool(ff), "ffmpeg on PATH", ff or "install: winget install Gyan.FFmpeg")
    line(bool(shutil.which(os.environ.get("FFPROBE", "ffprobe"))), "ffprobe on PATH")
    if ff:
        filters = subprocess.run([ff, "-hide_banner", "-filters"], capture_output=True, text=True).stdout
        encoders = subprocess.run([ff, "-hide_banner", "-encoders"], capture_output=True, text=True).stdout
        for name in ["xfade", "zoompan", "subtitles", "sidechaincompress", "loudnorm"]:
            line(f" {name} " in filters, f"ffmpeg filter '{name}'")
        line(" libx264 " in encoders, "ffmpeg encoder libx264")
        line(None if " flite " not in filters else True, "flite voice (optional)",
             "available" if " flite " in filters else "missing: use voice provider 'sapi' or 'file'")
    ps = shutil.which("powershell")
    if ps:
        voices = subprocess.run([ps, "-NoProfile", "-Command",
            "Add-Type -AssemblyName System.Speech;(New-Object System.Speech.Synthesis.SpeechSynthesizer)"
            ".GetInstalledVoices()|%{$_.VoiceInfo.Name}"], capture_output=True, text=True).stdout.split("\n")
        line(None, "Windows SAPI voices", ", ".join(v.strip() for v in voices if v.strip()) or "none")
    for mod in ("PIL", "numpy"):
        try:
            __import__(mod); line(True, f"python module {mod} (sample only)")
        except ImportError:
            line(None, f"python module {mod} (sample only)", "pip install -r requirements.txt")
    print("Environment OK" if ok else "Fix the FAIL items above.")


def cmd_sample(a):
    from .sample import make_sample
    make_sample(a.project)


def main(argv=None):
    ap = argparse.ArgumentParser(prog="studio", description="Documentary production pipeline")
    sub = ap.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("new", help="create a project")
    s.add_argument("project"); s.add_argument("--title", required=True)
    s.add_argument("--series", default="general"); s.add_argument("--kind", choices=["long", "short"], default="long")
    s.set_defaults(fn=cmd_new)
    sub.add_parser("list", help="list projects and approvals").set_defaults(fn=cmd_list)
    sub.add_parser("doctor", help="check this machine's tools").set_defaults(fn=cmd_doctor)
    for name, fn in [("status", cmd_status), ("qc", cmd_qc)]:
        s = sub.add_parser(name); s.add_argument("project"); s.set_defaults(fn=fn)
    s = sub.add_parser("approve", help="record a human approval checkpoint")
    s.add_argument("project"); s.add_argument("stage", choices=db.STAGES)
    s.add_argument("--by", default="owner"); s.add_argument("--note")
    s.set_defaults(fn=cmd_approve)
    s = sub.add_parser("revoke"); s.add_argument("project"); s.add_argument("stage", choices=db.STAGES)
    s.set_defaults(fn=cmd_revoke)
    s = sub.add_parser("narrate", help="generate narration WAVs")
    s.add_argument("project"); s.add_argument("--force", action="store_true"); s.set_defaults(fn=cmd_narrate)
    s = sub.add_parser("render", help="render MP4 (--preview: fast low-res, no approvals needed)")
    s.add_argument("project"); s.add_argument("--preview", action="store_true"); s.set_defaults(fn=cmd_render)
    s = sub.add_parser("sample", help="create the 60-second proof-of-concept project")
    s.add_argument("--project", default="voyager-golden-record"); s.set_defaults(fn=cmd_sample)

    a = ap.parse_args(argv)
    try:
        a.fn(a)
    except StudioError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
