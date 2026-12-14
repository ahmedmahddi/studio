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
import os
import re
import time
import urllib.parse
from pathlib import Path

from . import http
from .licensing import LOC_NO_KNOWN, attribution_required, canonical, pd_basis
from .util import (USER_AGENT, StudioError, media_duration, now_iso, read_json, run_ffmpeg,
                   sha256_file, write_json)

MAX_IMAGE_BYTES = 60 << 20
MAX_VIDEO_BYTES = 400 << 20
MAX_EDGE = 3840
COMMONS_THUMB = 1920    # a Wikimedia standard thumbnail width; covers 1080p output
# https://www.mediawiki.org/wiki/Common_thumbnail_sizes (other widths are rejected for direct requests)
COMMONS_STD_WIDTHS = (250, 330, 500, 960, 1280, 1920, 3840)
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
        cand, why = loc_item(r.get("pk"))
        if cand:
            found.append(cand)
        else:
            rejected.append(why)
    return found, rejected


def loc_item(pk) -> tuple[Candidate | None, dict | None]:
    """One LoC picture item -> (candidate, None) or (None, rejection). One request."""
    try:
        item = http.get_json(f"https://www.loc.gov/pictures/item/{pk}/", {"fo": "json"})
    except StudioError as exc:
        return None, {"id": f"loc:{pk}", "reason": f"item metadata unavailable: {exc}"}
    it = item.get("item", {})
    rights = (it.get("rights_information") or "").strip()
    if canonical(rights) != LOC_NO_KNOWN:
        return None, {"id": f"loc:{pk}", "reason": f"rights: {rights[:120] or 'none stated'}"}
    date = it.get("created_published_date") or ""
    basis = pd_basis(date)
    if not basis:                       # "no known restrictions" alone is not a licence
        return None, {"id": f"loc:{pk}", "reason": f"no documented public-domain basis (date: {date or 'unknown'})"}
    lic = "Public domain"
    res = (item.get("resources") or [{}])[0]
    url = None
    # Prefer the uncompressed master (TIFF) when it fits the size limit: the service JPEGs
    # are often only ~1024 px wide, too soft for 1080p.
    for k in ("largest", "larger"):
        u, size = res.get(k), res.get(f"{k}_s") or 0
        if u and re.search(r"\.tiff?$", u, re.I) and 0 < size <= MAX_IMAGE_BYTES:
            url = u
            break
    for k in ("largest", "larger", "large", "medium"):
        if url:
            break
        u = res.get(k)
        if u and re.search(r"\.(jpe?g|png)$", u, re.I):
            url = u
    if not url:
        return None, {"id": f"loc:{pk}", "reason": "no downloadable JPEG/PNG"}
    if "/stereo/" in url or re.search(r"stereo", f"{it.get('medium', '')} {it.get('title', '')}", re.I):
        return None, {"id": f"loc:{pk}", "reason": "stereograph (side-by-side pair): unsuitable for video"}
    creators = ", ".join(c.get("title", "") for c in it.get("creators", []) if isinstance(c, dict))
    return Candidate(
        id=f"loc:{pk}", source="Library of Congress", title=it.get("title", ""), file_url=url,
        source_url=f"https://www.loc.gov/pictures/item/{pk}/", width=None, height=None, media="image",
        license=lic, license_evidence=f"LoC: {rights} Date: {date}", rights_basis=basis,
        author=creators or "Unknown",
        attribution=f"Library of Congress, Prints & Photographs Division ({it.get('reproduction_number') or pk})",
        meta={"item": {k: it.get(k) for k in ("title", "rights_information", "creators", "created_published_date",
                                              "reproduction_number", "medium", "call_number")},
              "resource": res}), None


# -------------------------------------------------------------- Commons ----
def search_commons(query: str, media: str, limit: int = 20, category: str | None = None):
    """Full-text search, or (with `category`) the files of one Commons category.

    Category listing does not use the CirrusSearch cluster, so it still works when
    search reports "too busy" for shared IPs.
    """
    params = {"action": "query", "format": "json", "prop": "imageinfo",
              "iiprop": "url|extmetadata|size|mime|sha1", "iiurlwidth": COMMONS_THUMB}
    if category:
        params |= {"generator": "categorymembers", "gcmtype": "file", "gcmlimit": limit,
                   "gcmtitle": "Category:" + category.removeprefix("Category:")}
    else:
        params |= {"generator": "search", "gsrnamespace": 6, "gsrlimit": limit,
                   "gsrsearch": f"{query} {'filetype:bitmap' if media == 'image' else 'filetype:video'}"}
    for attempt in range(4):                    # Commons reports overload inside a 200 response
        data = http.get_json("https://commons.wikimedia.org/w/api.php", params)
        code = (data.get("error") or {}).get("code", "")
        if code not in ("cirrussearch-too-busy-error", "ratelimited", "maxlag"):
            break
        time.sleep(5 * 2 ** attempt)
    if "error" in data:                         # e.g. rate limiting reported in a 200 response
        raise StudioError(f"Commons API error: {data['error'].get('code')}: {data['error'].get('info', '')[:120]}")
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
        if lic == "Public domain":
            cats = [c.strip().lower() for c in (em.get("Categories") or "").split("|")]
            date = _strip_html(em.get("DateTimeOriginal"))
            basis = pd_basis(date)
            if not basis and any(c.startswith(("pd old", "pd-old")) for c in cats):
                basis = f"Commons PD-old tag (author died 70+ years ago); dated {date or 'unknown'}"
            if not basis:              # e.g. PD-US only: public domain in the US but not established worldwide
                rejected.append({"id": cid, "reason": f"public-domain basis not established worldwide (date: {date or 'unknown'})"})
                continue
        else:
            basis = f"explicit licence from the rights holder: {lic}"
        mime = info.get("mime", "")
        if media == "image" and mime not in ("image/jpeg", "image/png"):
            rejected.append({"id": cid, "reason": f"unsupported type {mime}"})
            continue
        if media == "video" and mime not in ("video/webm", "video/ogg", "video/mp4"):
            rejected.append({"id": cid, "reason": f"unsupported type {mime}"})
            continue
        author = _strip_html(em.get("Artist")) or "Unknown"
        # Wikimedia throttles automated downloads of originals and asks clients to use
        # imageinfo thumbnails in standard widths (originals narrower than that are served as-is).
        url = (info.get("thumburl") or info.get("url")) if media == "image" else info.get("url")
        found.append(Candidate(
            id=cid, source="Wikimedia Commons", title=_strip_html(em.get("ObjectName")) or title,
            file_url=url, source_url=info.get("descriptionurl"), width=info.get("width"), height=info.get("height"),
            media=media, license=lic, license_evidence=raw_lic, license_url=em.get("LicenseUrl"), author=author,
            rights_basis=basis,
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
        urls = [a.replace("http://", "https://") for p in pref for a in assets if a.endswith(p)]
        if not urls:
            rejected.append({"id": cid, "reason": "no suitable rendition"})
            continue
        found.append(Candidate(
            id=cid, source="NASA Image and Video Library", title=d.get("title", ""), file_url=urls[0],
            alt_urls=urls[1:],
            source_url=f"https://images.nasa.gov/details/{urllib.parse.quote(nid)}", width=None, height=None,
            media=media, license=canonical("US Government work"),
            license_evidence="NASA media usage guidelines: NASA material is generally not subject to US copyright; "
                             "no third-party credit found in metadata",
            license_url="https://www.nasa.gov/nasa-brand-center/images-and-media/",
            rights_basis="work of NASA, a US federal agency: no US copyright (17 U.S.C. 105); "
                         "no third-party credit in metadata; NASA insignia not used",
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
    if media == "image" and body[:4] in (b"II*\x00", b"MM\x00*"):
        return ".tif"                      # archive masters; re-encoded to JPEG below
    if media == "video":
        if body[:4] == b"\x1a\x45\xdf\xa3":
            return ".webm"
        if body[4:8] == b"ftyp":
            return ".mp4"
        if body[:4] == b"OggS":
            return ".ogv"
    raise StudioError("downloaded file is not a recognised image/video")


def _download_clip(cand: Candidate, dest_base: Path, clip: dict) -> tuple[Path, dict]:
    """Fetch only a segment of a long remote video (FFmpeg uses HTTP range requests).

    TLS is verified against the system/proxy CA bundle; the segment is stream-copied,
    so cuts land on keyframes and nothing is re-encoded.
    """
    start, dur = float(clip.get("start", 60)), float(clip.get("duration", 20))
    if not (0 <= start and 1 <= dur <= 120):
        raise StudioError(f"Invalid clip spec {clip}")
    url = cand["file_url"]
    if not url.startswith("https://"):
        raise StudioError(f"Refusing non-HTTPS URL: {url}")
    url = http.normalise_url(url)
    ca = next((c for c in (os.environ.get("SSL_CERT_FILE"), os.environ.get("REQUESTS_CA_BUNDLE"),
                           "/etc/ssl/certs/ca-certificates.crt") if c and os.path.exists(c)), None)
    tls = ["-tls_verify", "1"] + (["-ca_file", ca] if ca else [])
    out = dest_base.with_suffix(".mp4")
    run_ffmpeg(["-y", *tls, "-user_agent", USER_AGENT, "-ss", f"{start:.2f}", "-i", url, "-t", f"{dur:.2f}",
                "-an", "-c:v", "copy", "-movflags", "+faststart", str(out)])
    if not out.exists() or out.stat().st_size < 10_000 or media_duration(out) < min(dur, 1.0):
        out.unlink(missing_ok=True)
        raise StudioError(f"Segment extraction produced no usable video from {url}")
    return out, {"downloaded_bytes": out.stat().st_size, "original_sha256": None,
                 "derivative": f"segment {start:.1f}s + {dur:.1f}s, stream copy (no re-encode); "
                               "only this segment was fetched, so the full original was not hashed"}


def _commons_standard_thumb(cand: Candidate) -> None:
    """Swap an unscaled Commons original for the largest standard-width thumbnail.

    Wikimedia throttles automated original downloads (HTTP 429) and asks clients to use
    standard thumbnail widths via the imageinfo API.
    """
    width = cand.get("width") or 0
    std = max((w for w in COMMONS_STD_WIDTHS if w <= width), default=None)
    if not std or std >= width:
        return
    data = http.get_json("https://commons.wikimedia.org/w/api.php", {
        "action": "query", "format": "json", "titles": cand["meta"]["title"], "prop": "imageinfo",
        "iiprop": "url", "iiurlwidth": std})
    info = (next(iter(data.get("query", {}).get("pages", {}).values()), {}).get("imageinfo") or [{}])[0]
    if info.get("thumburl"):
        cand["file_url"] = info["thumburl"]


def _download(cand: Candidate, dest_base: Path, clip: dict | None = None) -> tuple[Path, dict]:
    if clip and cand["media"] == "video":
        return _download_clip(cand, dest_base, clip)
    if (cand["source"] == "Wikimedia Commons" and cand["media"] == "image"
            and "/thumb/" not in cand["file_url"]):
        _commons_standard_thumb(cand)
    limit = MAX_VIDEO_BYTES if cand["media"] == "video" else MAX_IMAGE_BYTES
    for url in [cand["file_url"], *cand.get("alt_urls", [])]:
        try:
            body, headers = http.request(url, max_bytes=limit, timeout=180)
        except http.TooLarge:
            continue                                       # try the next, smaller rendition
        cand["file_url"] = url                             # provenance records what was fetched
        break
    else:
        raise StudioError(f"Every rendition exceeds {limit >> 20} MiB")
    ext = _check_magic(body, cand["media"])
    out = dest_base.with_suffix(ext)
    info = {"downloaded_bytes": len(body), "original_sha256": hashlib.sha256(body).hexdigest()}
    if cand["media"] == "image":
        from PIL import Image
        Image.MAX_IMAGE_PIXELS = 400_000_000              # archive masters are large but trusted sources
        with Image.open(io.BytesIO(body)) as im:
            im.load()
            info["original_size"] = list(im.size)
            if im.mode in ("I;16", "I;16B", "I;16L", "I"):  # 16-bit greyscale masters
                im = im.point(lambda v: v * (1 / 256)).convert("L")
            if max(im.size) > MAX_EDGE:                    # keep laptop renders light
                im.thumbnail((MAX_EDGE, MAX_EDGE), Image.LANCZOS)
                info["derivative"] = f"downscaled to {im.size[0]}x{im.size[1]}"
            if ext == ".tif":
                info["derivative"] = (info.get("derivative", "") + "; " if info.get("derivative") else "") + \
                    "TIFF master re-encoded as JPEG q92"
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


def acquire_scene(project, scene: dict, frame_aspect: float, force: bool = False,
                  target: dict | None = None, tag: str | None = None) -> dict | None:
    """Acquire into `target` (the scene background by default, or an image layer)."""
    bg = target if target is not None else scene["background"]
    tag = tag or scene["id"]
    spec = bg.get("acquire")
    if not spec or (bg.get("src") and not force):
        return None
    media = "video" if bg["type"] == "video" else "image"
    query = spec["query"]
    sources = spec.get("sources", ["loc", "commons", "nasa"])
    exclude = set(spec.get("exclude", []))
    log = {"scene": tag, "query": query, "media": media, "searched_at": now_iso(),
           "sources": sources, "accepted": [], "rejected": []}
    vis = project.dir / "assets" / "visuals"
    prov = project.dir / "assets" / "provenance"
    vis.mkdir(parents=True, exist_ok=True)
    prov.mkdir(parents=True, exist_ok=True)
    min_w = int(spec.get("min_width", 1000))
    max_tries = int(spec.get("max_tries", 4))

    def batches():
        """Yield ranked candidates source by source (all at once with search_all)."""
        pooled = []
        for src in sources:
            if src not in SEARCHERS:
                raise StudioError(f"Unknown acquisition source {src!r}")
            try:
                pinned = spec.get("id") or ""
                if src == "loc" and pinned.startswith("loc:"):     # pinned: one request, no search
                    cand, why = loc_item(pinned[4:])
                    found, rejected = ([cand], []) if cand else ([], [why])
                elif src == "commons" and spec.get("commons_category"):
                    found, rejected = search_commons(query, media, category=spec["commons_category"])
                else:
                    found, rejected = SEARCHERS[src](query, media)
            except StudioError as exc:
                log["rejected"].append({"id": f"{src}:*", "reason": f"search failed: {exc}"[:300]})
                continue
            log["rejected"].extend(rejected)
            found = [c for c in found if c["id"] not in exclude]
            if spec.get("id"):
                found = [c for c in found if c["id"] == spec["id"]]
            ok = [c for c in found if not c.get("width") or c["width"] >= min_w]
            log["rejected"].extend({"id": c["id"], "reason": f"too small ({c.get('width')}px)"}
                                   for c in found if c not in ok)
            ok.sort(key=lambda c: -_score(c, frame_aspect))
            if spec.get("search_all"):
                pooled += ok
            elif ok:
                yield ok                      # if every download fails, fall through to the next source
        if pooled:
            yield sorted(pooled, key=lambda c: -_score(c, frame_aspect))

    chosen = None
    for batch in batches():
        for c in batch[:max_tries]:
            slug = re.sub(r"[^a-z0-9]+", "-", c["id"].lower()).strip("-")[:60]
            try:
                path, dl = _download(c, vis / f"{tag}_{slug}", clip=spec.get("clip"))
            except StudioError as exc:
                log["rejected"].append({"id": c["id"], "reason": f"download failed: {exc}"[:300]})
                continue
            if media == "image" and min(dl["size"]) < int(spec.get("min_short_edge", 600)):
                log["rejected"].append({"id": c["id"], "reason": f"resolution too low {dl['size']}"})
                path.unlink(missing_ok=True)
                continue
            chosen = (c, path, dl)
            break
        if chosen:
            break
    write_json(prov / f"{tag}_search.json", log)
    if not chosen:
        raise StudioError(f"No licence-clean {media} found for {tag} ({query!r}); "
                          f"see assets/provenance/{tag}_search.json")
    c, path, dl = chosen
    rel = str(path.relative_to(project.dir)).replace("\\", "/")
    entry = {
        "path": rel, "type": media, "source": c["source"], "source_id": c["id"], "title": c["title"],
        "source_url": c["source_url"], "file_url": c["file_url"], "license": c["license"],
        "license_evidence": c.get("license_evidence"), "license_url": c.get("license_url"),
        "author": c.get("author"), "rights_basis": c.get("rights_basis"),
        "attribution_required": attribution_required(c["license"]),
        "attribution": c["attribution"], "commercial_use": True, "retrieved_at": now_iso(),
        "sha256": sha256_file(path), "download": dl, "provenance_file": f"assets/provenance/{tag}.json",
    }
    write_json(prov / f"{tag}.json", {"candidate": {k: v for k, v in c.items() if k != "meta"},
                                               "raw_metadata": c.get("meta"), "download": dl})
    register_asset(project, entry)
    bg["src"] = rel
    log["accepted"].append(c["id"])
    write_json(prov / f"{tag}_search.json", log)
    print(f"  {tag}: {c['id']} [{c['license']}] -> {rel}")
    return entry


def register_asset(project, entry: dict) -> None:
    reg = read_json(project.assets_path) if project.assets_path.exists() else {"assets": []}
    keep = []
    for a in reg["assets"]:
        same_slot = entry.get("provenance_file") and a.get("provenance_file") == entry["provenance_file"]
        if a["path"] == entry["path"]:
            continue
        if same_slot:                            # re-acquired: retire the previous file for this slot
            project.path(a["path"]).unlink(missing_ok=True)
            continue
        keep.append(a)
    reg["assets"] = keep + [entry]
    write_json(project.assets_path, reg)


def acquire_project(project, force: bool = False) -> int:
    """Fill every scene's acquire spec; writes src paths back into script.json."""
    from .jobs import checkpoint
    script = read_json(project.script_path)
    fmt = script["format"]
    aspect = fmt["width"] / fmt["height"]
    n = 0
    for sc in script["scenes"]:
        targets = [(sc.get("background", {}), sc["id"])]
        targets += [(l, f"{sc['id']}_layer{i}") for i, l in enumerate(sc.get("layers", []))
                    if l.get("type") == "image" and l.get("acquire")]
        for target, tag in targets:
            if target.get("acquire") and (force or not target.get("src")
                                          or not (project.dir / target["src"]).exists()):
                entry = acquire_scene(project, sc, aspect, force=True, target=target, tag=tag)
                write_json(project.script_path, script)      # checkpoint after each asset
                checkpoint(f"acquired {tag}")
                n += 1 if entry else 0
    prune_unused(project, script)
    return n


def prune_unused(project, script: dict) -> list[str]:
    """Drop acquired visuals the script no longer uses (file + register entry), so the
    licence register and report describe exactly what is in the video."""
    used = {sc.get("background", {}).get("src") for sc in script["scenes"]}
    used |= {l.get("src") for sc in script["scenes"] for l in sc.get("layers", [])}
    used.add((script.get("music") or {}).get("file"))
    if not project.assets_path.exists():
        return []
    reg = read_json(project.assets_path)
    keep, removed = [], []
    for a in reg["assets"]:
        if a["path"] in used or not a["path"].startswith("assets/visuals/"):
            keep.append(a)
        else:
            project.path(a["path"]).unlink(missing_ok=True)
            removed.append(a["path"])
    if removed:
        reg["assets"] = keep
        write_json(project.assets_path, reg)
        print(f"Pruned {len(removed)} unused visual(s): {', '.join(removed)}")
    return removed
