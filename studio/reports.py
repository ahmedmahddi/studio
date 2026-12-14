"""Owner/reviewer reports written to output/:

  licensing_report.md/.json  every asset: source, licence, evidence, attribution,
                             SHA-256; plus a ready-to-paste credits block
  research_report.md         each claim -> scenes -> quoted evidence -> source
  production_report.md/.json wall-clock time per stage, machine, and cost
  storyboard.md + storyboard/ one frame per scene from the latest render, with timing,
                             narration, claims, visual direction and the licence of each visual
"""
from __future__ import annotations

import platform
from pathlib import Path

from . import db
from .project import Project
from .util import FONTS_DIR, now_iso, read_json, run_ffmpeg, sha256_file, write_json



def _scene_usage(script: dict) -> dict[str, list[str]]:
    use: dict[str, list[str]] = {}
    for sc in script["scenes"]:
        bg = sc["background"]
        if bg.get("src"):
            use.setdefault(bg["src"], []).append(sc["id"])
        for layer in sc.get("layers", []):
            if layer["type"] == "image":
                use.setdefault(layer["src"], []).append(sc["id"])
    if script.get("music"):
        use.setdefault(script["music"]["file"], []).append("music bed")
    return use


def _plan_usage(project: Project, script: dict, plan_name: str) -> dict[str, list[str]]:
    """Files used by a Remotion edit plan, per shot (as the render resolved them)."""
    from .remotion_bridge import _resolve_src
    plan = read_json(project.path(plan_name))
    mpath = project.dir / "image_manifest.json"
    manifest = read_json(mpath) if mpath.exists() else None
    use: dict[str, list[str]] = {}
    for shot in plan["shots"]:
        refs = [shot.get("src")] + [layer["src"] for layer in shot.get("layers", [])]
        for ref in filter(None, refs):
            use.setdefault(_resolve_src(project, ref, manifest), []).append(shot["id"])
    if script.get("music"):
        use.setdefault(script["music"]["file"], []).append("music bed")
    return use


def _render_meta(project: Project, kind: str) -> dict:
    path = project.output_dir / f"render_{kind}.json"
    return read_json(path) if path.exists() else {}


def licensing(project: Project, script: dict, kind: str) -> list[Path]:
    reg = {a["path"]: a for a in read_json(project.assets_path).get("assets", [])}
    meta = _render_meta(project, kind)
    use = _plan_usage(project, script, meta["plan"]) if meta.get("engine") == "remotion" else _scene_usage(script)
    rows, credits = [], []
    for path, scenes in use.items():
        a = reg.get(path, {})
        p = project.path(path)
        ok_hash = p.exists() and a.get("sha256") == sha256_file(p)
        rows.append({"path": path, "scenes": scenes, "source": a.get("source"), "title": a.get("title"),
                     "source_url": a.get("source_url"), "license": a.get("license"),
                     "license_evidence": a.get("license_evidence"), "author": a.get("author"),
                     "rights_basis": a.get("rights_basis"),
                     "attribution_required": a.get("attribution_required"), "attribution": a.get("attribution"),
                     "retrieved_at": a.get("retrieved_at"), "sha256": a.get("sha256"), "sha256_verified": ok_hash})
        rows[-1]["derivative"] = (a.get("download") or {}).get("derivative")
        if a.get("attribution"):
            attribution = " ".join(str(a["attribution"]).split())        # call numbers can span lines
            credits.append(f"- {a.get('title') or Path(path).name}: {attribution}. Source: {a.get('source_url')}")
    voice = script.get("voice") or {}
    generated = [
        {"item": "Charts, text cards, gradients, transitions", "license": "Owned (generated in-house by studio)"},
        {"item": "Inter typeface (bundled)", "license": "SIL Open Font License 1.1",
         "note": f"see {FONTS_DIR.name}/LICENSE.txt; OFL places no restriction on documents/videos made with it"},
    ]
    data = {"project": project.id, "generated_at": now_iso(), "render_kind": kind, "assets": rows,
            "generated": generated, "voice": voice,
            "disclosure": "Narration is AI-generated (synthetic voice). Required by Deepgram ToS s.3.5 and "
                          "appropriate under YouTube's altered/synthetic content policy."}
    out = project.output_dir
    write_json(out / "licensing_report.json", data)
    lines = [f"# Licensing report: {script['title']}", "", f"Generated {data['generated_at']} for the {kind} render.",
             "", f"| File | {'Shots' if meta.get('engine') == 'remotion' else 'Scenes'} | Source | Licence | Attribution | SHA-256 ok |",
             "|---|---|---|---|---|---|"]
    for r in rows:
        src = f"[{r['source']}]({r['source_url']})" if r.get("source_url") else str(r["source"])
        lines.append(f"| `{Path(r['path']).name}` | {', '.join(r['scenes'])} | {src} | "
                     f"{r['license']} | {'required' if r['attribution_required'] else 'not required'} | "
                     f"{'yes' if r['sha256_verified'] else '**NO**'} |")
    lines += ["", "## Licence evidence", ""]
    for r in rows:
        extra = [f"basis: {r['rights_basis']}"] * bool(r.get("rights_basis")) + [f"retrieved {r['retrieved_at']}"] + [f"author: {r['author']}"] * bool(r.get("author")) + \
                [f"derivative: {r['derivative']}"] * bool(r.get("derivative"))
        lines.append(f"- `{Path(r['path']).name}`: {r['license_evidence'] or r['license']} ({'; '.join(extra)})")
    lines += ["", "## Generated and bundled material", ""]
    lines += [f"- {g['item']}: {g['license']}" + (f" ({g['note']})" if g.get("note") else "") for g in generated]
    lines += ["", "## Voice", "",
              f"- Production provider: `{voice.get('provider')}` voice `{voice.get('voice')}`; "
              f"preview provider: `{voice.get('preview_provider', 'flite')}` (CMU Flite, permissive licence, "
              "draft use only).", "", "## Paste into the video description", "", "```",
              "Narration: AI-generated voice.", "Visual credits:"] + \
             [c[2:] for c in credits] + ["Charts and graphics: original."] + \
             (["Illustrations: original, created for this channel with AI image generation (ChatGPT)."]
              if any(r.get("source") == "chatgpt" for r in rows) else []) + ["```", ""]
    (out / "licensing_report.md").write_text("\n".join(lines), encoding="utf-8")
    return [out / "licensing_report.md", out / "licensing_report.json"]


def research(project: Project, script: dict) -> Path:
    data = project.sources()
    src = {s["id"]: s for s in data.get("sources", [])}
    scenes_by_claim: dict[str, list[str]] = {}
    for sc in script["scenes"]:
        for c in sc.get("claims", []):
            scenes_by_claim.setdefault(c, []).append(sc["id"])
    lines = [f"# Research and fact-check: {script['title']}", ""]
    for c in data.get("claims", []):
        lines += [f"## {c['id']}: {c['text']}", "",
                  f"Status: **{c.get('status')}** (by {c.get('verified_by', '?')}, {c.get('verified_at', '?')}). "
                  f"Scenes: {', '.join(scenes_by_claim.get(c['id'], [])) or 'none'}.", ""]
        if c.get("caveat"):
            lines += [f"Caveat: {c['caveat']}", ""]
        for ev in c.get("evidence", []):
            s = src.get(ev["source"], {})
            link = s.get("url") or (f"https://doi.org/{s['doi']}" if s.get("doi") else "")
            lines.append(f"- \"{ev['quote']}\" ({ev.get('locator', 'abstract')}). {s.get('citation', ev['source'])} "
                         f"{link}")
        lines.append("")
    lines += ["## Sources", ""] + [f"- **{s['id']}**: {s.get('citation', s.get('title'))} "
                                    f"{s.get('url') or ('https://doi.org/' + s['doi'] if s.get('doi') else '')}"
                                    for s in data.get("sources", [])]
    out = project.output_dir / "research_report.md"
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return out


def production(project: Project, script: dict, kind: str) -> list[Path]:
    log_path = project.output_dir / "production_log.json"
    entries = read_json(log_path)["entries"] if log_path.exists() else []
    by_stage: dict[str, float] = {}
    for e in entries:
        by_stage[e["stage"]] = by_stage.get(e["stage"], 0) + e["seconds"]
    render_meta = project.output_dir / f"render_{kind}.json"
    meta = read_json(render_meta) if render_meta.exists() else {}
    voice = script.get("voice") or {}
    chars = sum(len(sc.get("narration", "")) for sc in script["scenes"])
    provider = voice.get("provider") if meta.get("voice_mode") == "production" else voice.get("preview_provider", "flite")
    cost = {"cash_spent_usd": 0.0, "subscriptions_used": "none beyond existing ChatGPT Plus / Claude",
            "narration_provider": provider, "narration_characters": chars}
    from . import credits
    with db.connect() as conn:
        ledger = {prov: credits.totals(conn, prov, project.id)["project"] for prov in credits.limits()}
    used = {prov: t for prov, t in ledger.items() if t["requests"]}
    cost["free_allowance_ledger"] = used          # actual metered requests for this project (credits.py)
    cost["free_allowance_consumed"] = "; ".join(
        f"{prov}: ${t['usd']:.4f} of free credit" + (f", {t['neurons']:.0f} neurons" if t["neurons"] else "")
        + f" over {t['requests']} requests" for prov, t in used.items()) or "none (no metered requests)"
    cost["archives"] = "Library of Congress, Wikimedia Commons, NASA: free public APIs, no keys"
    data = {"project": project.id, "generated_at": now_iso(), "render_kind": kind,
            "machine": platform.platform(), "stage_seconds": by_stage,
            "total_machine_seconds": round(sum(by_stage.values()), 1), "video_seconds": meta.get("duration"),
            "cost": cost, "log": entries}
    write_json(project.output_dir / "production_report.json", data)
    lines = [f"# Production report: {script['title']}", "", f"Machine: {data['machine']}", "",
             "| Stage | Machine time (s) |", "|---|---|"]
    lines += [f"| {k} | {v:.1f} |" for k, v in by_stage.items()]
    lines += [f"| **total** | **{data['total_machine_seconds']:.1f}** |", "",
              f"Video length: {meta.get('duration', 0):.1f}s", "", "## Cost", "",
              "- Cash spent: **$0.00**", f"- Narration: `{provider}`, {chars} characters; "
              f"{cost['free_allowance_consumed']}", f"- {cost['archives']}",
              ("- Rendering: local CPU, Remotion " + str(meta.get("remotion")) + " (free licence for an individual; "
               "no licence key, telemetry off) plus FFmpeg for the audio; no paid services, no billing accounts."
               if meta.get("engine") == "remotion" else
               "- Rendering: local CPU (FFmpeg); no paid services, no billing accounts."),
              "- Images: original illustrations made in the owner's existing ChatGPT subscription (no extra cost)."
              if meta.get("engine") == "remotion" else "", ""]
    (project.output_dir / "production_report.md").write_text("\n".join(lines), encoding="utf-8")
    return [project.output_dir / "production_report.md", project.output_dir / "production_report.json"]


def storyboard(project: Project, script: dict, kind: str) -> list[Path]:
    """Frame grabs from the rendered video (one per scene, taken once the scene's text has
    appeared) plus a table a reviewer can read without opening the video."""
    manifest_path = project.output_dir / f"render_{'preview' if kind == 'preview' else 'final'}.json"
    if not manifest_path.exists():
        return []
    man = read_json(manifest_path)
    video = project.output_dir / man["output"]
    if not video.exists() or sha256_file(video) != man["output_sha256"]:
        return []                               # never describe a video we cannot vouch for
    timing = {t["id"]: t for t in man["timeline"]["scenes"]}
    reg = {a["path"]: a for a in read_json(project.assets_path).get("assets", [])} \
        if project.assets_path.exists() else {}
    frames_dir = project.output_dir / "storyboard"
    frames_dir.mkdir(exist_ok=True)
    lines = [f"# Storyboard: {script['title']}", "",
             f"From `{man['output']}` ({man['kind']}, {man['width']}x{man['height']}, "
             f"{man['duration']:.1f} s, SHA-256 `{man['output_sha256'][:16]}…`). "
             "Frames are taken late in each scene, after its on-screen text has appeared.", ""]
    for sc in script["scenes"]:
        t = timing.get(sc["id"])
        if not t:
            continue
        at = t["start"] + min(t["duration"] - 0.4, max(t["duration"] * 0.8, 1.0))
        frame = frames_dir / f"{sc['id']}.jpg"
        run_ffmpeg(["-ss", f"{at:.2f}", "-i", str(video), "-frames:v", "1", "-vf", "scale=960:-2",
                    "-q:v", "3", str(frame)])
        bg = sc["background"]
        if bg.get("type") == "chart":
            visual = f"Procedural {bg['chart']['kind']} chart, generated in-house (owned)"
        else:
            a = reg.get(bg.get("src"), {})
            visual = (f"{a.get('title', bg.get('src'))} ({a.get('source', '?')}; {a.get('license', '?')}; "
                      f"basis: {a.get('rights_basis') or 'n/a'})")
        insets = [reg.get(l.get("src"), {}).get("title", l.get("src")) for l in sc.get("layers", [])
                  if l["type"] == "image"]
        text = [l["text"] for l in sc.get("layers", []) if l["type"] == "text"]
        lines += [f"## {sc['id']} · {t['start']:.1f}–{t['start'] + t['duration']:.1f} s", "",
                  f"![{sc['id']}](storyboard/{sc['id']}.jpg)", "",
                  f"- **Narration:** {sc['narration']}",
                  f"- **Claims:** {', '.join(sc.get('claims', [])) or 'none'}",
                  f"- **Direction:** {sc.get('direction', '')}",
                  f"- **Visual:** {visual}"]
        if insets:
            lines.append(f"- **Inset:** {'; '.join(map(str, insets))}")
        if text:
            lines.append(f"- **On-screen text:** {' / '.join(text)}")
        lines += [f"- **Motion / transition in:** {t.get('motion') or '-'} / {t.get('transition_in') or 'cut'}", ""]
    out = project.output_dir / "storyboard.md"
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return [out]


def write_reports(project: Project, kind: str = "final") -> list[Path]:
    script = project.load_script()
    return (licensing(project, script, kind) + [research(project, script)] + production(project, script, kind)
            + storyboard(project, script, kind))
