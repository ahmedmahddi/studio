"""Automatic visual acquisition from public archives, with provenance.

Sources (tried in the order the scene lists them):
  loc      Library of Congress Prints & Photographs. Accepted only when the
           item's rights statement begins "No known restrictions on publication".
  commons  Wikimedia Commons. Accepted only for Public domain / CC0 / CC BY;
           rejected for BY-SA, NC, ND, GFDL, non-free, or any "Restrictions"
           (personality rights, trademarks, ...).
  nasa     NASA Image and Video Library. Accepted as US Government work unless
           the metadata credits a third party or mentions copyright.

For every downloaded file we store: source, source_url, file_url, licence
(canonical), licence evidence, author, attribution text, retrieval date and
SHA-256 in assets.json, plus the raw archive metadata under assets/provenance/.
Every candidate rejected, and why, is logged in assets/provenance/<scene>_search.json.

Scene usage:
  "background": {"type": "image", "acquire": {"query": "pocket watch", "sources": ["loc", "commons"]}}
  "background": {"type": "video", "acquire": {"query": "earth from space", "sources": ["nasa"]}}
"""
from __future__ import annotations

import hashlib
import html
import io
import re
import urllib.parse
from pathlib import Path

from . import http
from .licensing import attribution_required, canonical
from .util import StudioError, now_iso, read_json, sha256_file, write_json

MAX_IMAGE_BYTES = 60 << 20
MAX_VIDEO_BYTES = 400 << 20
MAX_EDGE = 3840
THIRD_PARTY = re.compile(r"©|\(c\)\s|copyright|courtesy of|getty|associated press|\bap photo|reuters|"
                         r"used with permission|all rights reserved|esa/|jaxa|roscosmos|spacex", re.I)


def _strip_html(s: str | None) -> str:
    return html.unescape(re.sub(r"<[^>]+>", "", s or "")).strip()


class Candidate(dict):
    """id, source, title, file_url, source_url, width, height, media, licence, author, attribution, meta"""


# ------------------------------------------------------------------ LoC ----
def search_loc(query: str, media: str, limit: int = 20):
    if media != "image":
        return [], []
    data = http.get_json("https://www.loc.gov/pictures/search/", {"q": query, "fo": "json", "c": limit})
    found, rejected = [], []
    for r in data.get("results", []):
        pk = r.get("pk")
        try:
            item = http.get_json(f"https://www.loc.gov/pictures/item/{pk}/", {"fo": "json"})
        except StudioError as exc:
            rejected.append({"id": f"loc:{pk}", "reason": f"item metadata unavailable: {exc}"})
            continue
        it = item.get("item", {})
        rights = (it.get("rights_information") or "").strip()
        lic = canonical(rights) if rights.lower().startswith("no known restrictions") else None
        if not lic:
            rejected.append({"id": f"loc:{pk}", "reason": f"rights: {rights[:120] or 'none stated'}"})
            continue
        res = (item.get("resources") or [{}])[0]
        url = None
        for k in ("largest", "larger", "large", "medium"):
            u = res.get(k)
            if u and re.search(r"\.(jpe?g|png)$", u, re.I):
                url = u
                break
        if not url:
            rejected.append({"id": f"loc:{pk}", "reason": "no downloadable JPEG/PNG"})
            continue
        creators = ", ".join(c.get("title", "") for c in it.get("creators", []) if isinstance(c, dict))
        found.append(Candidate(
            id=f"loc:{pk}", source="Library of Congress", title=it.get("title", ""), file_url=url,
            source_url=f"https://www.loc.gov/pictures/item/{pk}/", width=None, height=None, media="image",
            license=lic, license_evidence=rights, author=creators or "Unknown",
            attribution=f"Library of Congress, Prints & Photographs Division ({it.get('reproduction_number') or pk})",
            meta={"item": {k: it.get(k) for k in ("title", "rights_information", "creators", "created_published_date",
                                                  "reproduction_number", "medium", "call_number")},
                  "resource": res}))
    return found, rejected


# -------------------------------------------------------------- Commons ----
def search_commons(query: str, media: str, limit: int = 20):
    params = {"action": "query", "format": "json", "generator": "search", "gsrnamespace": 6,
              "gsrsearch": f"{query} {'filetype:bitmap' if media == 'image' else 'filetype:video'}",
              "gsrlimit": limit, "prop": "imageinfo", "iiprop": "url|extmetadata|size|mime|sha1",
              "iiurlwidth": MAX_EDGE}
    data = http.get_json("https://commons.wikimedia.org/w/api.php", params)
    found, rejected = [], []
    for page in sorted((data.get("query") or {}).get("pages", {}).values(), key=lambda p: p.get("index", 0)):
        title = page.get("title", "")
        info = (page.get("imageinfo") or [{}])[0]
        em = {k: (v or {}).get("value") for k, v in (info.get("extmetadata") or {}).items()}
        cid = f"commons:{title}"
        raw_lic = _strip_html(em.get("LicenseShortName")) or _strip_html(em.get("License"))
        lic = canonical(raw_lic)
        restrictions = _strip_html(em.get("Restrictions"))
        if em.get("NonFree") in ("true", True):
            rejected.append({"id": cid, "reason": "marked non-free"})
            continue
        if not lic:
            rejected.append({"id": cid, "reason": f"licence not accepted: {raw_lic or 'unknown'}"})
            continue
        if restrictions:
            rejected.append({"id": cid, "reason": f"restrictions: {restrictions}"})
            continue
        mime = info.get("mime", "")
        if media == "image" and mime not in ("image/jpeg", "image/png"):
            rejected.append({"id": cid, "reason": f"unsupported type {mime}"})
            continue
        if media == "video" and mime not in ("video/webm", "video/ogg", "video/mp4"):
            rejected.append({"id": cid, "reason": f"unsupported type {mime}"})
            continue
        author = _strip_html(em.get("Artist")) or "Unknown"
        url = info.get("thumburl") if media == "image" and info.get("width", 0) > MAX_EDGE else info.get("url")
        found.append(Candidate(
            id=cid, source="Wikimedia Commons", title=_strip_html(em.get("ObjectName")) or title,
            file_url=url, source_url=info.get("descriptionurl"), width=info.get("width"), height=info.get("height"),
            media=media, license=lic, license_evidence=raw_lic, license_url=em.get("LicenseUrl"), author=author,
            attribution=f"{author} / Wikimedia Commons / {lic}" + (f" ({em.get('LicenseUrl')})" if em.get("LicenseUrl") else ""),
            meta={"title": title, "extmetadata": em, "mime": mime, "sha1": info.get("sha1")}))
    return found, rejected


# ----------------------------------------------------------------- NASA ----
def search_nasa(query: str, media: str, limit: int = 20):
    data = http.get_json("https://images-api.nasa.gov/search",
                         {"q": query, "media_type": media, "page_size": limit})
    found, rejected = [], []
    for item in data.get("collection", {}).get("items", []):
        d = (item.get("data") or [{}])[0]
        nid = d.get("nasa_id")
        cid = f"nasa:{nid}"
        text = " ".join(str(d.get(k, "")) for k in ("title", "description", "photographer",
                                                       "secondary_creator", "keywords", "location"))
        if THIRD_PARTY.search(text):
            rejected.append({"id": cid, "reason": "possible third-party copyright in metadata"})
            continue
        if not d.get("center"):
            rejected.append({"id": cid, "reason": "no NASA center recorded"})
            continue
        if re.search(r"\b(logo|insignia|meatball|emblem)\b", text, re.I):
            rejected.append({"id": cid, "reason": "NASA insignia/logo (restricted use)"})
            continue
        try:
            assets = [i["href"] for i in http.get_json(f"https://images-api.nasa.gov/asset/{urllib.parse.quote(nid)}")
                      ["collection"]["items"]]
        except (StudioError, KeyError) as exc:
            rejected.append({"id": cid, "reason": f"asset list unavailable: {exc}"})
            continue
        if media == "image":
            pref = ["~large.jpg", "~orig.jpg", "~medium.jpg"]
        else:
            pref = ["~large.mp4", "~medium.mp4", "~orig.mp4", "~mobile.mp4"]
        url = next((a for p in pref for a in assets if a.endswith(p)), None)
        if not url:
            rejected.append({"id": cid, "reason": "no suitable rendition"})
            continue
        url = url.replace("http://", "https://")
        found.append(Candidate(
            id=cid, source="NASA Image and Video Library", title=d.get("title", ""), file_url=url,
            source_url=f"https://images.nasa.gov/details/{urllib.parse.quote(nid)}", width=None, height=None,
            media=media, license=canonical("US Government work"),
            license_evidence="NASA media usage guidelines: NASA material is generally not subject to US copyright; "
                             "no third-party credit found in metadata",
            license_url="https://www.nasa.gov/nasa-brand-center/images-and-media/",
            author=d.get("photographer") or d.get("center"), attribution=f"NASA ({d.get('center')})",
            meta={"data": d}))
    return found, rejected


SEARCHERS = {"loc": search_loc, "commons": search_commons, "nasa": search_nasa}


# ------------------------------------------------------------- download ----
def _check_magic(body: bytes, media: str) -> str:
    if body[:3] == b"\xff\xd8\xff":
        return ".jpg"
    if body[:8] == b"\x89PNG\r\n\x1a\n":
        return ".png"
    if media == "video":
        if body[:4] == b"\x1a\x45\xdf\xa3":
            return ".webm"
        if body[4:8] == b"ftyp":
            return ".mp4"
        if body[:4] == b"OggS":
            return ".ogv"
    raise StudioError("downloaded file is not a recognised image/video")


def _download(cand: Candidate, dest_base: Path) -> tuple[Path, dict]:
    body, headers = http.request(cand["file_url"],
                                 max_bytes=MAX_VIDEO_BYTES if cand["media"] == "video" else MAX_IMAGE_BYTES,
                                 timeout=180)
    ext = _check_magic(body, cand["media"])
    out = dest_base.with_suffix(ext)
    info = {"downloaded_bytes": len(body), "original_sha256": hashlib.sha256(body).hexdigest()}
    if cand["media"] == "image":
        from PIL import Image
        with Image.open(io.BytesIO(body)) as im:
            im.load()
            info["original_size"] = list(im.size)
            if max(im.size) > MAX_EDGE:                    # keep laptop renders light
                im.thumbnail((MAX_EDGE, MAX_EDGE), Image.LANCZOS)
                info["derivative"] = f"downscaled to {im.size[0]}x{im.size[1]}"
            im = im.convert("RGB")
            out = dest_base.with_suffix(".jpg")
            im.save(out, quality=92)
            info["size"] = list(im.size)
    else:
        out.write_bytes(body)
    return out, info


def _score(c: Candidate, aspect: float) -> float:
    w, h = c.get("width") or 0, c.get("height") or 0
    s = 0.0
    if w and h:
        s -= abs((w / h) - aspect) * 2
        s += min(w, 3840) / 3840
    return s


def acquire_scene(project, scene: dict, frame_aspect: float, force: bool = False) -> dict | None:
    bg = scene["background"]
    spec = bg.get("acquire")
    if not spec or (bg.get("src") and not force):
        return None
    media = "video" if bg["type"] == "video" else "image"
    query = spec["query"]
    sources = spec.get("sources", ["loc", "commons", "nasa"])
    exclude = set(spec.get("exclude", []))
    log = {"scene": scene["id"], "query": query, "media": media, "searched_at": now_iso(),
           "sources": sources, "accepted": [], "rejected": []}
    candidates = []
    for src in sources:
        if src not in SEARCHERS:
            raise StudioError(f"Unknown acquisition source {src!r}")
        try:
            found, rejected = SEARCHERS[src](query, media)
        except StudioError as exc:
            log["rejected"].append({"id": f"{src}:*", "reason": f"search failed: {exc}"[:300]})
            continue
        log["rejected"] += rejected
        found = [c for c in found if c["id"] not in exclude]
        if spec.get("id"):
            found = [c for c in found if c["id"] == spec["id"]]
        min_w = int(spec.get("min_width", 1000))
        ok = [c for c in found if not c.get("width") or c["width"] >= min_w]
        log["rejected"] += [{"id": c["id"], "reason": f"too small ({c.get('width')}px)"} for c in found if c not in ok]
        candidates += sorted(ok, key=lambda c: -_score(c, frame_aspect))
        if candidates and not spec.get("search_all"):
            break
    vis = project.dir / "assets" / "visuals"
    prov = project.dir / "assets" / "provenance"
    vis.mkdir(parents=True, exist_ok=True)
    prov.mkdir(parents=True, exist_ok=True)
    chosen = None
    for c in candidates[: int(spec.get("max_tries", 4))]:
        slug = re.sub(r"[^a-z0-9]+", "-", c["id"].lower()).strip("-")[:60]
        try:
            path, dl = _download(c, vis / f"{scene['id']}_{slug}")
        except StudioError as exc:
            log["rejected"].append({"id": c["id"], "reason": f"download failed: {exc}"[:300]})
            continue
        if media == "image" and min(dl["size"]) < int(spec.get("min_short_edge", 600)):
            log["rejected"].append({"id": c["id"], "reason": f"resolution too low {dl['size']}"})
            path.unlink(missing_ok=True)
            continue
        chosen = (c, path, dl)
        break
    write_json(prov / f"{scene['id']}_search.json", log)
    if not chosen:
        raise StudioError(f"No licence-clean {media} found for scene {scene['id']} ({query!r}); "
                          f"see assets/provenance/{scene['id']}_search.json")
    c, path, dl = chosen
    rel = str(path.relative_to(project.dir)).replace("\\", "/")
    entry = {
        "path": rel, "type": media, "source": c["source"], "source_id": c["id"], "title": c["title"],
        "source_url": c["source_url"], "file_url": c["file_url"], "license": c["license"],
        "license_evidence": c.get("license_evidence"), "license_url": c.get("license_url"),
        "author": c.get("author"), "attribution_required": attribution_required(c["license"]),
        "attribution": c["attribution"], "commercial_use": True, "retrieved_at": now_iso(),
        "sha256": sha256_file(path), "download": dl, "provenance_file": f"assets/provenance/{scene['id']}.json",
    }
    write_json(prov / f"{scene['id']}.json", {"candidate": {k: v for k, v in c.items() if k != "meta"},
                                               "raw_metadata": c.get("meta"), "download": dl})
    register_asset(project, entry)
    bg["src"] = rel
    log["accepted"].append(c["id"])
    write_json(prov / f"{scene['id']}_search.json", log)
    print(f"  {scene['id']}: {c['id']} [{c['license']}] -> {rel}")
    return entry


def register_asset(project, entry: dict) -> None:
    reg = read_json(project.assets_path) if project.assets_path.exists() else {"assets": []}
    reg["assets"] = [a for a in reg["assets"] if a["path"] != entry["path"]] + [entry]
    write_json(project.assets_path, reg)


def acquire_project(project, force: bool = False) -> int:
    """Fill every scene's acquire spec; writes src paths back into script.json."""
    from .jobs import checkpoint
    script = read_json(project.script_path)
    fmt = script["format"]
    aspect = fmt["width"] / fmt["height"]
    n = 0
    for sc in script["scenes"]:
        bg = sc.get("background", {})
        if bg.get("acquire") and (force or not bg.get("src") or not (project.dir / bg["src"]).exists()):
            acquire_scene(project, sc, aspect, force=True)
            write_json(project.script_path, script)          # checkpoint after each scene
            checkpoint(f"acquired {sc['id']}")
            n += 1
    return n
