"""Command-line entry point:  python -m studio <command> ...

Exit codes: 0 ok, 1 error, 2 QC failed, 3 waiting for a human approval.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
from pathlib import Path

from . import db
from .project import Project
from .util import FileLock, GateError, NoRetryError, StudioError, now_iso, read_json, write_json

GATES = {
    "narrate": ["script"],
    "draft": ["script", "sources", "assets"],
    "render": ["script", "sources", "assets", "narration"],
}


def check_gates(conn, project: Project, step: str, script: dict | None = None) -> None:
    """Refuse unless each required checkpoint is approved AND the approved
    content is byte-for-byte unchanged since approval."""
    have = db.approvals(conn, project.id)
    missing, stale = [], []
    for stage in GATES[step]:
        if stage not in have:
            missing.append(stage)
        elif have[stage]["content_hash"] != project.stage_hash(stage, script):
            stale.append(stage)
    if missing or stale:
        msg = []
        if missing:
            msg.append("not approved: " + ", ".join(missing))
        if stale:
            msg.append("changed since approval: " + ", ".join(stale))
        raise GateError(f"Cannot {step} '{project.id}' ({'; '.join(msg)}). "
                        f"Review, then: python -m studio approve {project.id} <stage>")


def log_stage(project: Project, stage: str, started: float, extra: dict | None = None) -> None:
    """Append to output/production_log.json (feeds the time & cost report)."""
    path = project.output_dir / "production_log.json"
    data = read_json(path) if path.exists() else {"entries": []}
    data["entries"].append({"stage": stage, "finished_at": now_iso(), "seconds": round(time.time() - started, 2),
                            "job_id": os.environ.get("STUDIO_JOB_ID"), **(extra or {})})
    write_json(path, data)


# ------------------------------------------------------------------ cmds ----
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
            print(f"{r['series_id']:<16} {r['id']:<30} {r['kind']:<5} {r['status']:<16} {marks}")
        if not rows:
            print("No projects yet.")


def cmd_status(a):
    p = Project(a.project)
    with db.connect() as conn:
        row = db.get_project(conn, a.project)
        ok = db.approvals(conn, a.project)
        print(f"{row['title']}  [{row['kind']}]  status={row['status']}  series={row['series_id']}")
        for s in db.STAGES:
            if s in ok:
                try:
                    fresh = ok[s]["content_hash"] == p.stage_hash(s)
                except (StudioError, OSError):
                    fresh = False
                print(f"  {s:<10} approved by {ok[s]['approved_by']} at {ok[s]['approved_at']}"
                      + ("" if fresh else "  ** CHANGED SINCE APPROVAL **"))
            else:
                print(f"  {s:<10} pending")
        for j in conn.execute("SELECT * FROM jobs WHERE project_id=? ORDER BY id DESC LIMIT 6", (a.project,)):
            print(f"  job #{j['id']} {j['kind']:<8} {j['status']:<9} attempts {j['attempts']}/{j['max_attempts']}"
                  f" {j['checkpoint'] or ''} {(j['error'] or '')[:80]}")


def cmd_approve(a):
    p = Project(a.project)
    script = p.load_script()
    with db.connect() as conn:
        db.get_project(conn, a.project)
        if a.stage == "assets":
            from .project import licence_problems
            problems = licence_problems(p, script)
            if problems:
                raise StudioError("Licence register incomplete:\n  - " + "\n  - ".join(problems))
        if a.stage == "sources":
            from .project import claim_problems
            problems = claim_problems(p, script)
            if problems:
                raise StudioError("Claims/evidence incomplete:\n  - " + "\n  - ".join(problems))
        if a.stage == "narration":
            from .tts import load_timings
            load_timings(p, script, "production")       # must be production voice, in sync with script
        if a.stage == "final":
            _check_final(conn, p, script)
        db.approve(conn, a.project, a.stage, a.by, a.note, p.stage_hash(a.stage, script))
        if a.stage == "final":
            db.set_status(conn, a.project, "ready_to_publish")
    print(f"Approved {a.stage} for {a.project}")


def _check_final(conn, p: Project, script: dict) -> None:
    """Final approval re-verifies everything instead of trusting earlier state."""
    from .util import sha256_file
    kind = p.final_kind(script)                          # a Short is approved on its vertical render
    flag = " --shorts" if kind == "shorts" else ""
    qc_path = p.output_dir / f"qc_{kind}.json"
    if not qc_path.exists():
        raise StudioError(f"No QC report for the {kind} render (python -m studio qc <project>{flag}).")
    qc = read_json(qc_path)
    if not qc.get("passed"):
        raise StudioError("QC did not pass; final approval refused.")
    out = p.final_mp4(script)
    if not out.exists() or sha256_file(out) != qc.get("output_sha256"):
        raise StudioError("The MP4 differs from the one QC examined (sha256 mismatch). Re-run QC.")
    rmeta = p.output_dir / f"render_{kind}.json"
    extra = read_json(rmeta).get("extra_inputs", []) if rmeta.exists() else []
    if p.input_manifest(script, extra)["digest"] != qc.get("inputs_digest"):
        raise StudioError("Production inputs changed after QC (manifest digest mismatch). Re-render and re-run QC.")
    check_gates(conn, p, "render", script)               # upstream approvals still current


def cmd_revoke(a):
    with db.connect() as conn:
        db.revoke(conn, a.project, a.stage)
    print(f"Revoked {a.stage} for {a.project}")


def cmd_acquire(a):
    from .acquire import acquire_project
    p = Project(a.project)
    t = time.time()
    n = acquire_project(p, force=a.force)
    p.load_script()                                        # validate result
    log_stage(p, "acquire", t, {"scenes_acquired": n})
    print(f"Acquired {n} visual(s). Review assets/ and assets.json, then approve 'assets'.")


def cmd_narrate(a):
    from .tts import narrate
    p = Project(a.project)
    script = p.load_script()
    mode = "preview" if a.preview_voice else "production"
    with db.connect() as conn:
        db.get_project(conn, a.project)
        if mode == "production":
            check_gates(conn, p, "narrate", script)
    t = time.time()
    res = narrate(p, script, mode=mode, force=a.force)
    chars = sum(len(sc.get("narration", "")) for sc in script["scenes"])
    log_stage(p, f"narrate_{mode}", t, {"provider": (script.get("voice") or {}).get(
        "provider" if mode == "production" else "preview_provider"), "characters": chars})
    print(f"Narration ({mode}) ready: {len(res)} scenes, {sum(m['duration'] for m in res.values()):.1f}s of speech.")


def cmd_render(a):
    from .render import render
    from .tts import load_timings, narrate
    p = Project(a.project)
    script = p.load_script()
    kind = "preview" if a.preview else ("draft" if a.draft else "final")
    with db.connect() as conn:
        db.get_project(conn, a.project)
        if kind == "final":
            check_gates(conn, p, "render", script)
        elif kind == "draft":
            check_gates(conn, p, "draft", script)
    with FileLock(p.build_dir / ".render.lock"):
        with db.connect() as conn:
            rid = db.start_render(conn, a.project, kind, os.getpid())
        t = time.time()
        try:
            if kind == "final":
                timings, voice_mode = load_timings(p, script, "production"), "production"
            else:
                try:
                    timings, voice_mode = load_timings(p, script, "production"), "production"
                except StudioError:
                    print("  NOTE: no current production narration; using the PREVIEW voice "
                          "(output is watermarked and cannot be approved for publishing).")
                    narrate(p, script, mode="preview")
                    timings, voice_mode = load_timings(p, script, "preview"), "preview"
            meta = render(p, script, timings, kind, voice_mode)
        except BaseException as exc:
            with db.connect() as conn:
                db.finish_render(conn, rid, "failed", error=str(exc)[:500])
            raise
    with db.connect() as conn:
        db.finish_render(conn, rid, "ok", meta["output"], meta["duration"])
        if kind == "final":
            db.set_status(conn, a.project, "rendered")
    log_stage(p, f"render_{kind}", t, {"duration": meta["duration"], "resolution": f"{meta['width']}x{meta['height']}"})
    print(f"Done: {p.output_dir / meta['output']} ({meta['duration']:.1f}s)")


def cmd_qc(a):
    from .qc import run_qc
    p = Project(a.project)
    t = time.time()
    kind = "preview" if a.preview else ("draft" if a.draft else ("shorts" if a.shorts else "final"))
    report = run_qc(p, p.load_script(), kind)
    for c in report["checks"]:
        print(f"  [{'PASS' if c['ok'] else 'FAIL'}] {c['check']}  {c['detail']}")
    print("QC PASSED" if report["passed"] else "QC FAILED")
    log_stage(p, f"qc_{kind}", t, {"passed": report["passed"]})
    with db.connect() as conn:
        db.set_status(conn, a.project, f"qc_{'passed' if report['passed'] else 'failed'}_{kind}")
    if not report["passed"]:
        sys.exit(2)


def cmd_report(a):
    from .reports import write_reports
    paths = write_reports(Project(a.project), "preview" if a.preview else ("draft" if a.draft else "final"))
    for p in paths:
        print(f"  wrote {p}")


def cmd_enqueue(a):
    from .jobs import enqueue, enqueue_pipeline
    with db.connect() as conn:
        if a.kind == "pipeline":
            ids = enqueue_pipeline(conn, a.project, "preview" if a.preview_voice else "production")
        else:
            ids = [enqueue(conn, a.project, a.kind, a.args or [], depends_on=a.after or [],
                           max_attempts=a.max_attempts)]
    print(f"Queued job(s) {ids} for {a.project}")


def cmd_jobs(a):
    with db.connect() as conn:
        q = "SELECT * FROM jobs" + (" WHERE project_id=?" if a.project else "") + " ORDER BY id"
        for j in conn.execute(q, (a.project,) if a.project else ()):
            print(f"#{j['id']:<4} {j['project_id']:<28} {j['kind']:<8} {j['status']:<9} "
                  f"try {j['attempts']}/{j['max_attempts']} deps {json.loads(j['depends_on'])} "
                  f"{j['checkpoint'] or ''} {(j['error'] or '')[:70]}")


def cmd_worker(a):
    from .jobs import Worker
    Worker(a.concurrency, a.max_heavy, a.max_cpu, a.min_free_gb).run(until_idle=a.until_idle,
                                                                     max_seconds=a.max_seconds)


def cmd_retry(a):
    with db.connect() as conn:
        conn.execute("UPDATE jobs SET status='queued', attempts=0, error=NULL, next_run_at=? WHERE id=?",
                     (now_iso(), a.job))
        if a.cascade:                                   # revive dependants cancelled by the failure
            frontier = {a.job}
            while frontier:
                nxt = set()
                for j in conn.execute("SELECT id, depends_on FROM jobs WHERE status='cancelled'").fetchall():
                    if frontier & set(json.loads(j["depends_on"])):
                        conn.execute("UPDATE jobs SET status='queued', error=NULL WHERE id=?", (j["id"],))
                        nxt.add(j["id"])
                frontier = nxt
    print(f"Re-queued job #{a.job}")


def cmd_cancel(a):
    with db.connect() as conn:
        conn.execute("UPDATE jobs SET status='cancelled', error='cancelled by owner' WHERE id=? AND "
                     "status IN ('queued','waiting')", (a.job,))
    print(f"Cancelled job #{a.job} (running jobs finish first)")


def cmd_recover(a):
    from .jobs import recover
    from .util import PROJECTS_DIR
    with db.connect() as conn:
        n = recover(conn)
    locks = 0
    for lock in PROJECTS_DIR.glob("*/build/.render.lock"):
        fl = FileLock(lock)
        reason = fl._stale()
        if reason:
            lock.unlink(missing_ok=True)
            locks += 1
            print(f"  removed stale lock {lock} ({reason})")
    for tmp in PROJECTS_DIR.glob("*/*/_tmp_*"):
        tmp.unlink(missing_ok=True)
    print(f"Recovered {n} job(s)/render(s), {locks} stale lock(s).")


def cmd_doctor(a):
    from .doctor import doctor
    sys.exit(0 if doctor() else 1)


def cmd_sample(a):
    from .sample import make_sample
    make_sample(a.project)


def cmd_audition(a):
    from .tts import audition
    from .project import normalise
    p = Project(a.project)
    script = normalise(read_json(p.script_path))     # only narration text matters; visuals may be pending
    scenes = a.scene or [sc["id"] for sc in script["scenes"][:2]]
    for r in audition(p, script, a.voices.split(","), scenes):
        print(f"  {r['voice']}: {r['file']} ({r['seconds']}s, {r['characters']} chars)")


def cmd_image_brief(a):
    from .imagebrief import brief
    print(f"  wrote {brief(Project(a.project))}")


def cmd_import_images(a):
    from .imagebrief import import_zip
    rep = import_zip(Project(a.project), Path(a.zip), dry_run=a.dry_run)
    for r in rep["results"]:
        print(f"  {r['code']:<6} {r['status']:<9} {r.get('source_file', ''):<50} "
              f"{r.get('matched_by', '')} {'; '.join(r.get('problems', []))}")
    if rep["unmatched_files"]:
        print(f"  unmatched: {', '.join(rep['unmatched_files'])}")
    missing = [r["code"] for r in rep["results"] if r["status"] != "ok" and r.get("required", True)]
    if missing:
        raise StudioError(f"Required shots missing or rejected: {', '.join(missing)}")


def cmd_remotion(a):
    from .remotion_bridge import render as rrender
    p = Project(a.project)
    if a.review and a.preview_voice:
        raise StudioError("--review renders the natural voice; drop --preview-voice")
    if not a.preview_voice:
        with db.connect() as conn:
            db.get_project(conn, a.project)
            # A review copy (watermarked, for judging the recorded narration) needs the content gates;
            # the clean, publishable render needs the narration approval too, like `render`.
            check_gates(conn, p, "draft" if a.review else "render", p.load_script())
    t = time.time()
    meta = rrender(p, a.plan, "preview" if a.preview_voice else "production",
                   until=a.until, out_name=a.out, concurrency=a.concurrency, scale=a.scale, review=a.review,
                   frame="vertical" if a.vertical else "landscape")
    log_stage(p, f"remotion_render_{meta['kind']}", t, {"plan": a.plan, "output": meta["output"]})
    print(f"Done: {meta['output']} ({meta['duration']:.1f}s, Remotion {meta['remotion']})")


def cmd_credits(a):
    from . import credits
    if a.clear_halt is not None:
        n = credits.clear_halt(a.clear_halt or None)
        print(f"Cleared {n} halt(s). Check the provider console before producing again.")
        return
    data = credits.summary()
    if a.json:
        print(json.dumps(data, indent=2))
        return
    for prov, d in data.items():
        lim = d["limits"]
        print(f"{prov}:" + (f"  HALTED: {d['halted']}" if d["halted"] else ""))
        if "credit_usd" in lim:
            print(f"  spent ${d['lifetime']['usd']:.4f} of ${lim['credit_usd']:.2f} free credit "
                  f"(reserve ${lim['reserve_usd']:.2f} never used); today ${d['today']['usd']:.4f} "
                  f"of ${lim['per_day_usd']:.2f}; per project cap ${lim['per_project_usd']:.2f}")
        if "per_day_neurons" in lim:
            print(f"  today {d['today']['neurons']:.0f} of {lim['per_day_neurons']} neurons")
        for proj, usd in sorted(d["by_project"].items()):
            print(f"    {proj}: ${usd:.4f}")


def main(argv=None):
    ap = argparse.ArgumentParser(prog="studio", description="Documentary production pipeline")
    sub = ap.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("new", help="create a project")
    s.add_argument("project"); s.add_argument("--title", required=True)
    s.add_argument("--series", default="general"); s.add_argument("--kind", choices=["long", "short"], default="long")
    s.set_defaults(fn=cmd_new)
    sub.add_parser("list", help="list projects and approvals").set_defaults(fn=cmd_list)
    sub.add_parser("doctor", help="check this machine's tools").set_defaults(fn=cmd_doctor)
    sub.add_parser("recover", help="recover stale locks, interrupted jobs/renders").set_defaults(fn=cmd_recover)
    s = sub.add_parser("status"); s.add_argument("project"); s.set_defaults(fn=cmd_status)
    s = sub.add_parser("approve", help="record a human approval checkpoint")
    s.add_argument("project"); s.add_argument("stage", choices=db.STAGES)
    s.add_argument("--by", default="owner"); s.add_argument("--note")
    s.set_defaults(fn=cmd_approve)
    s = sub.add_parser("revoke"); s.add_argument("project"); s.add_argument("stage", choices=db.STAGES)
    s.set_defaults(fn=cmd_revoke)
    s = sub.add_parser("acquire", help="find and download licence-clean visuals")
    s.add_argument("project"); s.add_argument("--force", action="store_true"); s.set_defaults(fn=cmd_acquire)
    s = sub.add_parser("narrate", help="generate narration")
    s.add_argument("project"); s.add_argument("--force", action="store_true")
    s.add_argument("--preview-voice", action="store_true", help="robotic preview voice (never for publishing)")
    s.set_defaults(fn=cmd_narrate)
    s = sub.add_parser("render", help="final render; --draft: full-res with preview voice; --preview: low-res")
    s.add_argument("project")
    g = s.add_mutually_exclusive_group()
    g.add_argument("--preview", action="store_true"); g.add_argument("--draft", action="store_true")
    s.set_defaults(fn=cmd_render)
    s = sub.add_parser("qc"); s.add_argument("project")
    g = s.add_mutually_exclusive_group()
    g.add_argument("--draft", action="store_true"); g.add_argument("--preview", action="store_true")
    g.add_argument("--shorts", action="store_true", help="the 9:16 adaptation (remotion-render --vertical)")
    s.set_defaults(fn=cmd_qc)
    s = sub.add_parser("report", help="licensing + production time/cost reports")
    s.add_argument("project")
    g = s.add_mutually_exclusive_group()
    g.add_argument("--draft", action="store_true"); g.add_argument("--preview", action="store_true")
    s.set_defaults(fn=cmd_report)
    s = sub.add_parser("enqueue", help="queue a job, or the whole pipeline")
    s.add_argument("project"); s.add_argument("kind", nargs="?", default="pipeline")
    s.add_argument("args", nargs="*"); s.add_argument("--preview-voice", action="store_true")
    s.add_argument("--max-attempts", type=int, default=3)
    s.add_argument("--after", type=int, action="append", help="job id this job depends on (repeatable)")
    s.set_defaults(fn=cmd_enqueue)
    s = sub.add_parser("audition", help="same passage in several production voices (choose a narrator)")
    s.add_argument("project"); s.add_argument("--voices", required=True, help="comma-separated Aura-2 voice ids")
    s.add_argument("--scene", action="append", help="scene id(s) to read (default: first two)")
    s.set_defaults(fn=cmd_audition)
    s = sub.add_parser("image-brief", help="write IMAGE_PRODUCTION_BRIEF.md from image_manifest.json")
    s.add_argument("project"); s.set_defaults(fn=cmd_image_brief)
    s = sub.add_parser("import-images", help="import a ZIP of ChatGPT images (no renaming needed)")
    s.add_argument("project"); s.add_argument("zip"); s.add_argument("--dry-run", action="store_true")
    s.set_defaults(fn=cmd_import_images)
    s = sub.add_parser("remotion-render", help="optional cinematic backend: render an edit plan with Remotion")
    s.add_argument("project"); s.add_argument("--plan", default="cinematic.json")
    s.add_argument("--preview-voice", action="store_true", help="use the preview narration (watermarked)")
    s.add_argument("--review", action="store_true",
                   help="natural voice before narration approval: watermarked review copy")
    s.add_argument("--until", type=float, help="render only the first N seconds")
    s.add_argument("--vertical", action="store_true", help="9:16 Shorts adaptation of the same plan")
    s.add_argument("--out"); s.add_argument("--concurrency", type=int); s.add_argument("--scale", type=float, default=1.0)
    s.set_defaults(fn=cmd_remotion)
    s = sub.add_parser("credits", help="free-credit ledger, caps and halts")
    s.add_argument("--json", action="store_true")
    s.add_argument("--clear-halt", nargs="?", const="", metavar="PROVIDER",
                   help="owner only: clear a halt after checking the provider console")
    s.set_defaults(fn=cmd_credits)
    s = sub.add_parser("jobs", help="list jobs"); s.add_argument("project", nargs="?"); s.set_defaults(fn=cmd_jobs)
    s = sub.add_parser("worker", help="run queued jobs")
    s.add_argument("--concurrency", type=int, default=2); s.add_argument("--max-heavy", type=int, default=1)
    s.add_argument("--max-cpu", type=float, default=85); s.add_argument("--min-free-gb", type=float, default=5)
    s.add_argument("--until-idle", action="store_true"); s.add_argument("--max-seconds", type=float)
    s.set_defaults(fn=cmd_worker)
    s = sub.add_parser("retry"); s.add_argument("job", type=int); s.add_argument("--cascade", action="store_true")
    s.set_defaults(fn=cmd_retry)
    s = sub.add_parser("cancel"); s.add_argument("job", type=int); s.set_defaults(fn=cmd_cancel)
    s = sub.add_parser("sample", help="create the Milestone-1 sample project")
    s.add_argument("--project", default="voyager-golden-record"); s.set_defaults(fn=cmd_sample)

    a = ap.parse_args(argv)
    try:
        a.fn(a)
    except GateError as exc:
        print(f"WAITING: {exc}", file=sys.stderr)
        sys.exit(3)
    except NoRetryError as exc:
        print(f"HALTED: {exc}", file=sys.stderr)
        sys.exit(4)
    except StudioError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
