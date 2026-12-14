"""ChatGPT image production: brief generation and ZIP import.

The project's `image_manifest.json` is the single source of truth:

  brief(project)            -> IMAGE_PRODUCTION_BRIEF.md (one paste into ChatGPT) and fills each
                               shot's complete `prompt` and estimated `intended_time` back into
                               the manifest
  import_zip(project, zip)  -> safely unpacks a ZIP of downloads, matches files to shots, validates
                               them, optimises them into assets/generated/, records provenance and
                               registers each one in assets.json

Matching needs no renaming by the owner:
  1. a file whose name contains a shot code (WL-03, wl03, WL_03) is that shot;
  2. otherwise, files are taken in download order (the timestamp ChatGPT puts in its default
     filenames, else the ZIP entry time) and given to the remaining shots in brief order,
     checked against each slot's shape and transparency.
Every import writes a labelled contact sheet so the result can be checked at a glance.
"""
from __future__ import annotations

import hashlib
import io
import re
import zipfile
from datetime import datetime
from pathlib import Path

from .util import StudioError, now_iso, read_json, sha256_file, write_json

MANIFEST = "image_manifest.json"
BRIEF = "IMAGE_PRODUCTION_BRIEF.md"
MAX_ZIP_MEMBERS = 200
MAX_MEMBER_BYTES = 60 * 1024 * 1024
MAX_TOTAL_BYTES = 1024 * 1024 * 1024
IMAGE_EXT = {".png", ".jpg", ".jpeg", ".webp"}
MIN_LONG_EDGE = 1024
OWNED = "Owned (generated in-house)"


# ------------------------------------------------------------------ helpers --
def load(project) -> dict:
    p = project.dir / MANIFEST
    if not p.exists():
        raise StudioError(f"No {MANIFEST} in {project.dir}")
    return read_json(p)


def full_prompt(m: dict, shot: dict) -> str:
    """A self-contained prompt: ChatGPT needs nothing else to produce the exact image."""
    ident = m["identity"]
    palette = ", ".join(f"{c['name']} {c['hex']}" for c in ident["palette"])
    chars = [v for k, v in ident["characters"].items() if k.upper() in shot["scene_prompt"]]
    parts = [
        f"Create one image: {shot['size']} pixels, {shot['aspect']}"
        + (", PNG with a fully transparent background" if shot.get("transparent") else "") + ".",
        f"STYLE: {ident['style']}",
        f"PALETTE: {palette}.",
        *([f"CHARACTER: {c}" for c in chars]),
        f"SCENE: {shot['scene_prompt']}",
        f"COMPOSITION: {shot['composition']}",
        f"CAMERA: {shot['camera_angle']}",
        f"LIGHTING: {shot['lighting']}",
        "DEPTH: foreground: {foreground}; midground: {midground}; background: {background}.".format(**shot["layers"]),
    ]
    if shot.get("text_space"):
        parts.append(f"NEGATIVE SPACE: {shot['text_space']} Keep that area calm and uncluttered.")
    parts.append("RULES: " + " ".join(ident["rules"]))
    return "\n".join(parts)


def _timeline(project) -> dict[str, dict]:
    """Scene start times and sentence timings from the latest render + narration (estimates)."""
    out: dict[str, dict] = {}
    for kind in ("final", "draft", "preview"):
        man = project.output_dir / f"render_{kind}.json"
        if man.exists():
            for t in read_json(man)["timeline"]["scenes"]:
                out[t["id"]] = {"start": t["start"], "speech_start": t["speech_start"], "sentences": []}
            break
    for mode in ("production", "preview"):
        nd = project.dir / "narration" / mode
        if nd.exists():
            for sid in out:
                f = nd / f"{sid}.json"
                if f.exists():
                    out[sid]["sentences"] = read_json(f).get("sentences") or []
            break
    return out


def _time(tl: dict, cue: dict | None, scene: str) -> float | None:
    if not cue or scene not in tl:
        return None
    t = tl[scene]
    sents = t["sentences"]
    base = t["speech_start"] + (sents[cue["sentence"]]["start"] if cue["sentence"] < len(sents) else 0.0)
    return round(max(t["start"], base + cue.get("offset", 0.0)), 1)


# -------------------------------------------------------------------- brief --
def brief(project) -> Path:
    m = load(project)
    tl = _timeline(project)
    for s in m["shots"]:
        s["prompt"] = full_prompt(m, s)
        s["intended_time"] = _time(tl, s.get("cue"), s["scene"])
    m["brief_generated_at"] = now_iso()
    write_json(project.dir / MANIFEST, m)

    ident = m["identity"]
    L = [f"# Image production brief: {m['title']}", "",
         "## How to use this brief (owner)", "", m["delivery"]["how"], "",
         "**Message to send to ChatGPT with this document:**", "",
         *(["> Please read this whole document first. Then generate the images of BATCH 1 only, one at a "
            "time, in order, following each prompt exactly. Do not add any text to the images. After each "
            "image, continue with the next one in the batch without waiting for me. When I reply **next "
            "batch**, do the next batch the same way.", ""]
           if any(s.get("batch") for s in m["shots"]) else
           ["> Please generate every image in the SHOT LIST below, one at a time, in order, "
            "following each prompt exactly. Do not add any text to the images. After each image, "
            "continue with the next one without waiting for me.", ""]),
         "If ChatGPT stops after an image, reply **next** until the list is done. If an image "
         f"comes out wrong, reply **redo <code>** (e.g. **redo {m['shots'][0]['code']}**); only the last version of each is needed.", "",
         f"## Master visual identity: {ident['name']}", "", ident["logline"], "",
         f"**Artistic direction.** {ident['style']}", "",
         "**Colour palette**", "", "| Colour | Hex | Use |", "|---|---|---|",
         *[f"| {c['name']} | `{c['hex']}` | {c['use']} |" for c in ident["palette"]], "",
         "**Recurring subjects (keep them identical in every image)**", "",
         *[f"- {v}" for v in ident["characters"].values()], "",
         "**Motifs**", "", *[f"- {x}" for x in ident["motifs"]], "",
         "**Rules for every image**", "", *[f"- {x}" for x in ident["rules"]], "",
         "## Shot overview", "",
         "Times are estimates from the current edit; they follow the narration automatically.", "",
         "| Code | Scene | Time (s) | File | Role | Camera move | Transition out |", "|---|---|---|---|---|---|---|"]
    for s in m["shots"]:
        t = "" if s.get("intended_time") is None else f"{s['intended_time']:.1f}"
        out = (s.get("transition") or {}).get("out", "")
        L.append(f"| {s['code']} | {s['scene']} | {t} | `{s['file']}` | {s['role']}"
                 f"{' (transparent)' if s.get('transparent') else ''} | {s['camera_move']} | {out} |")
    L += ["", "## SHOT LIST (generate in this order)", ""]
    batches = sorted({s["batch"] for s in m["shots"] if s.get("batch")})
    current = None
    for s in m["shots"]:
        if s.get("batch") and s["batch"] != current:
            current = s["batch"]
            codes = [x["code"] for x in m["shots"] if x.get("batch") == current]
            L += [f"## BATCH {current} of {len(batches)} ({codes[0]} to {codes[-1]}, {len(codes)} images)", "",
                  f"> Generate the {len(codes)} images of BATCH {current}, one at a time, in order. Then stop and "
                  "wait until the owner replies **next batch**.", ""]
        t = "" if s.get("intended_time") is None else f" · about {s['intended_time']:.1f} s"
        L += [f"### {s['code']} · scene {s['scene']}{t} · `{s['file']}`", "",
              f"*Purpose:* {s['purpose']}  ",
              f"*Aspect:* {s['aspect']}, {s['size']}{', transparent PNG' if s.get('transparent') else ''}  ",
              f"*Camera move in the edit:* {s['camera_move']}  "]
        if s.get("parallax"):
            p = s["parallax"]
            L.append(f"*Parallax:* {p['layer']} layer, depth {p['depth']}, paired with {p['pairs_with']}  ")
        if s.get("transition"):
            L.append(f"*Transitions:* in: {s['transition']['in']}; out: {s['transition']['out']}  ")
        if s.get("fallback"):
            L.append(f"*If this fails:* {s['fallback']}  ")
        L += ["", "**Prompt:**", "", "```text", s["prompt"], "```", ""]
    if m.get("archival") or m.get("procedural"):
        L += ["## Not generated (for context)", ""]
        L += [f"- {a['scene']}: archival `{Path(a.get('asset') or a.get('commons', '')).name}`: {a['why']}" for a in m.get("archival", [])]
        L += [f"- {p['scene']}: animated in the edit: {p['what']}" for p in m.get("procedural", [])]
        L.append("")
    out = project.dir / BRIEF
    out.write_text("\n".join(L), encoding="utf-8")
    return out


# ------------------------------------------------------------------- import --
_CODE = re.compile(r"(?<![a-z0-9])([a-z]{2})[-_ ]?(t?\d{1,2})(?![0-9])", re.I)
_CHATGPT_TS = re.compile(r"(\w{3}) (\d{1,2}), (\d{4}),? (\d{1,2})[_:.](\d{2})[_:.](\d{2}) ?([AP]M)", re.I)


def _norm_code(prefix: str, num: str) -> str:
    num = num.upper()
    return f"{prefix.upper()}-{num if num.startswith('T') else num.zfill(2)}"


def _code_in(name: str, codes: set[str]) -> str | None:
    for m in _CODE.finditer(Path(name).stem):
        c = _norm_code(*m.groups())
        if c in codes:
            return c
    return None


def _order_key(info: zipfile.ZipInfo):
    m = _CHATGPT_TS.search(info.filename)
    if m:
        try:
            dt = datetime.strptime(" ".join(m.groups()), "%b %d %Y %I %M %S %p")
            return (0, dt.timestamp(), info.filename)
        except ValueError:
            pass
    return (1, datetime(*info.date_time).timestamp(), info.filename)


def _safe_members(zf: zipfile.ZipFile) -> list[zipfile.ZipInfo]:
    members, total = [], 0
    for info in zf.infolist():
        if info.is_dir():
            continue
        name = info.filename
        parts = Path(name).parts
        if name.startswith(("/", "\\")) or ".." in parts or ":" in name or "__MACOSX" in parts \
                or Path(name).name.startswith("."):
            continue                                    # path traversal, absolute, resource forks
        if Path(name).suffix.lower() not in IMAGE_EXT:
            continue
        if info.file_size > MAX_MEMBER_BYTES:
            raise StudioError(f"{name}: larger than {MAX_MEMBER_BYTES // 2**20} MB")
        total += info.file_size
        members.append(info)
    if len(members) > MAX_ZIP_MEMBERS or total > MAX_TOTAL_BYTES:
        raise StudioError("ZIP too large")
    return members


def _inspect(data: bytes):
    from PIL import Image
    Image.MAX_IMAGE_PIXELS = 80_000_000
    im = Image.open(io.BytesIO(data))
    im.load()
    alpha = 0.0
    if im.mode in ("RGBA", "LA") or (im.mode == "P" and "transparency" in im.info):
        a = im.convert("RGBA").getchannel("A").resize((128, 128))
        alpha = sum(a.histogram()[:16]) / (128 * 128)
    return im, alpha


def _fits(shot: dict, im, alpha: float) -> list[str]:
    problems = []
    w, h = im.size
    if max(w, h) < MIN_LONG_EDGE:
        problems.append(f"too small ({w}x{h})")
    if shot["role"] != "thumbnail" and w < h:
        problems.append("portrait, expected landscape")
    if shot.get("transparent") and alpha < 0.05:
        problems.append("expected a transparent background")
    if not shot.get("transparent") and alpha > 0.02:
        problems.append("unexpected transparency")
    return problems


def _retouch(im, ops: list[dict]):
    """Apply the manifest's documented retouches (e.g. removing an anachronism) to an image.

    op "clone": cover `box` [x0, y0, x1, y1] (pixels of the original) with the area shifted by
    `from` [dx, dy], optionally mirrored, blended through a feathered mask.
    """
    from PIL import Image, ImageDraw, ImageFilter
    for op in ops:
        if op.get("op") != "clone":
            raise StudioError(f"unknown retouch op {op.get('op')!r}")
        x0, y0, x1, y1 = op["box"]
        dx, dy = op.get("from", [0, 0])
        if not (0 <= x0 + dx and x1 + dx <= im.width and 0 <= y0 + dy and y1 + dy <= im.height):
            raise StudioError(f"retouch source outside the image: {op}")
        patch = im.crop((x0 + dx, y0 + dy, x1 + dx, y1 + dy))
        if op.get("mirror"):
            patch = patch.transpose(Image.FLIP_LEFT_RIGHT)
        f = int(op.get("feather", 6))
        mask = Image.new("L", patch.size, 0)
        ImageDraw.Draw(mask).rectangle((f + 4, f + 4, patch.width - f - 4, patch.height - f - 4), fill=255)
        im = im.copy()
        im.paste(patch, (x0, y0), mask.filter(ImageFilter.GaussianBlur(f)))
    return im


def import_zip(project, zip_path: Path, dry_run: bool = False) -> dict:
    m = load(project)
    shots = m["shots"]
    if not any(s.get("prompt") for s in shots):
        brief(project)
        m = load(project)
        shots = m["shots"]
    codes = {s["code"]: s for s in shots}
    zip_path = Path(zip_path)
    zip_sha = sha256_file(zip_path)
    with zipfile.ZipFile(zip_path) as zf:
        members = _safe_members(zf)
        blobs = {i.filename: zf.read(i) for i in members}
    if not members:
        raise StudioError("The ZIP holds no PNG/JPEG/WebP images")

    assigned: dict[str, tuple[zipfile.ZipInfo, str]] = {}
    rest = []
    for info in members:
        c = _code_in(info.filename, set(codes))
        if c and c not in assigned:
            assigned[c] = (info, "code in filename")
        else:
            rest.append(info)
    # Download order for the rest; transparent files go to transparent slots and vice versa.
    rest.sort(key=_order_key)
    open_slots = [s for s in shots if s["code"] not in assigned]
    inspected = {i.filename: _inspect(blobs[i.filename]) for i in members}
    for info in rest:
        _, alpha = inspected[info.filename]
        want_transparent = alpha >= 0.05
        slot = next((s for s in open_slots if bool(s.get("transparent")) == want_transparent), None)
        if slot is None:
            continue
        assigned[slot["code"]] = (info, "download order")
        open_slots.remove(slot)

    gen_dir = project.dir / "assets" / "generated"
    prov_dir = project.dir / "assets" / "provenance"
    results = []
    for s in shots:
        if s["code"] not in assigned:
            results.append({"code": s["code"], "status": "missing", "required": s.get("required", True)})
            continue
        info, how = assigned[s["code"]]
        data = blobs[info.filename]
        im, alpha = inspected[info.filename]
        problems = _fits(s, im, alpha)
        row = {"code": s["code"], "source_file": info.filename, "matched_by": how,
               "size": list(im.size), "transparent_fraction": round(alpha, 3), "problems": problems,
               "status": "rejected" if problems else "ok"}
        if not problems and not dry_run:
            gen_dir.mkdir(parents=True, exist_ok=True)
            prov_dir.mkdir(parents=True, exist_ok=True)
            stem = Path(s["file"]).stem
            if s.get("retouch"):
                im = _retouch(im, s["retouch"])
            if s.get("transparent"):
                out = gen_dir / f"{stem}.png"
                im.convert("RGBA").save(out, optimize=True)
                deriv = "re-saved as optimised RGBA PNG (lossless)"
            else:
                out = gen_dir / f"{stem}.jpg"
                im.convert("RGB").save(out, quality=93, subsampling=0, optimize=True, progressive=True)
                deriv = "converted to RGB JPEG q93 4:4:4 (no resizing)"
            if s.get("retouch"):
                deriv += "; retouched: " + "; ".join(o.get("note", o["op"]) for o in s["retouch"])
            rel = out.relative_to(project.dir).as_posix()
            prov_rel = f"assets/provenance/{stem}.json"
            write_json(project.dir / prov_rel, {
                "shot": s["code"], "source": "ChatGPT image generation (owner's ChatGPT Plus subscription)",
                "prompt": s["prompt"], "prompt_sha256": hashlib.sha256(s["prompt"].encode()).hexdigest(),
                "zip": zip_path.name, "zip_sha256": zip_sha, "member": info.filename,
                "member_sha256": hashlib.sha256(data).hexdigest(), "matched_by": how,
                "original_size": list(im.size), "derivative": deriv,
                "retouch": s.get("retouch", []), "imported_at": now_iso()})
            from .acquire import register_asset
            register_asset(project, {
                "path": rel, "type": "image", "source": "chatgpt", "source_id": s["code"],
                "title": f"{s['code']}: {s['purpose']}", "author": "Generated with ChatGPT for this channel",
                "license": OWNED, "commercial_use": True, "attribution_required": False, "attribution": "",
                "license_url": "https://openai.com/policies/terms-of-use",
                "license_evidence": ("Original image generated with ChatGPT from this project's prompt. "
                                     "OpenAI Terms of Use: as between the user and OpenAI, the user owns the "
                                     "output. Prompt forbids real people, brands and named-artist styles."),
                "rights_basis": "original generated work owned by the channel under the OpenAI Terms of Use",
                "retrieved_at": now_iso(), "provenance_file": prov_rel, "sha256": sha256_file(out),
                "download": {"original_sha256": hashlib.sha256(data).hexdigest(), "derivative": deriv}})
            row["path"] = rel
        results.append(row)

    extra = [i.filename for i in members if all(a[0] is not i for a in assigned.values())]
    report = {"zip": zip_path.name, "zip_sha256": zip_sha, "imported_at": now_iso(), "dry_run": dry_run,
              "results": results, "unmatched_files": extra}
    if not dry_run:
        write_json(project.dir / "assets" / "image_import.json", report)
        _contact_sheet(project, results, blobs, assigned)
    return report


def _contact_sheet(project, results, blobs, assigned) -> Path:
    from PIL import Image, ImageDraw
    from .graphics import _font
    tiles = [r for r in results if r.get("source_file")]
    if not tiles:
        return None
    cols, tw, th = 4, 384, 256
    rows = (len(tiles) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * tw, rows * (th + 40)), (14, 17, 22))
    d = ImageDraw.Draw(sheet)
    f = _font(20, "semibold")
    for k, r in enumerate(tiles):
        im = Image.open(io.BytesIO(blobs[r["source_file"]])).convert("RGBA")
        im.thumbnail((tw - 8, th - 8))
        bg = Image.new("RGBA", im.size, (60, 60, 60, 255))     # shows transparency as grey
        x, y = (k % cols) * tw + 4, (k // cols) * (th + 40) + 4
        sheet.paste(Image.alpha_composite(bg, im).convert("RGB"), (x, y))
        colour = (120, 200, 140) if r["status"] == "ok" else (230, 110, 90)
        d.text((x, y + th - 2), f"{r['code']} {r['status']} ({r['matched_by']})", font=f, fill=colour)
    out = project.dir / "assets" / "image_import_sheet.jpg"
    sheet.save(out, quality=88)
    return out
