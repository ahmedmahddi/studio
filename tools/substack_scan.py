"""Editorial intelligence: scan public Substack leaderboards for unusually high-performing posts.

Uses only public, unauthenticated JSON that substack.com serves to its own web app:
  /api/v1/category/public/<id>/all?page=N      leaderboard of publications in a category
  /api/v1/profile/posts?profile_user_id=<id>   an author's recent posts with reaction / comment / restack counts

For each publication it builds a baseline (median engagement of its recent free posts) and scores
every post by how far it beats that baseline ("lift"). Output: editorial/data/substack_posts.json
plus a per-publication baseline table. Polite: one request at a time, a pause between requests,
a generic User-Agent, backs off on HTTP 429.

    python tools/substack_scan.py --categories 134 114 18 355 --pages 3 --post-pages 3
"""
from __future__ import annotations

import argparse
import json
import statistics
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

API = "https://substack.com/api/v1"
UA = "Mozilla/5.0 (compatible; studio-editorial-research/1.0)"
OUT = Path(__file__).resolve().parents[1] / "editorial" / "data"


def get(url: str, pause: float, tries: int = 4):
    for i in range(tries):
        time.sleep(pause)
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json"})
            with urllib.request.urlopen(req, timeout=30) as r:
                return json.loads(r.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            if e.code == 429:
                time.sleep(20 * (i + 1))
                continue
            if e.code in (404, 403):
                return None
            time.sleep(3 * (i + 1))
        except Exception:
            time.sleep(3 * (i + 1))
    return None


def score(p: dict) -> int:
    return (p.get("reaction_count") or 0) + (p.get("comment_count") or 0) + (p.get("restacks") or 0)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--categories", nargs="+", type=int, default=[134, 114, 18, 355])
    ap.add_argument("--pages", type=int, default=3, help="leaderboard pages per category (25 each)")
    ap.add_argument("--post-pages", type=int, default=3, help="post pages per author (about 20-50 each)")
    ap.add_argument("--pause", type=float, default=0.8)
    ap.add_argument("--handles", nargs="*", default=[],
                    help="also scan these authors' primary publications (Substack user handles)")
    ap.add_argument("--only-handles", action="store_true", help="skip the category leaderboards")
    ap.add_argument("--tag", default="", help="suffix for the output files, e.g. 'curated'")
    a = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)

    pubs: dict[int, dict] = {}
    for h in a.handles:
        d = get(f"{API}/user/{h}/public_profile", a.pause)
        pp = (d or {}).get("primaryPublication") or {}
        if not pp.get("id"):
            print(f"  handle not found: {h}", file=sys.stderr)
            continue
        pubs.setdefault(pp["id"], {"id": pp["id"], "name": pp.get("name"), "subdomain": pp.get("subdomain"),
                                   "custom_domain": pp.get("custom_domain"), "author_id": d["id"],
                                   "categories": [{"category": "curated", "rank": None}], "hero_text": ""})
    for cat in ([] if a.only_handles else a.categories):
        for page in range(a.pages):
            d = get(f"{API}/category/public/{cat}/all?page={page}", a.pause)
            if not d:
                break
            for rank, p in enumerate(d.get("publications", []), start=page * 25 + 1):
                pubs.setdefault(p["id"], {
                    "id": p["id"], "name": p.get("name"), "subdomain": p.get("subdomain"),
                    "custom_domain": p.get("custom_domain"), "author_id": p.get("author_id"),
                    "categories": [], "hero_text": (p.get("hero_text") or "")[:300]})["categories"].append(
                    {"category": cat, "rank": rank})
            if not d.get("more"):
                break
    print(f"{len(pubs)} publications", file=sys.stderr)

    posts, baselines = [], []
    for n, pub in enumerate(pubs.values(), 1):
        mine, cursor = [], None
        for _ in range(a.post_pages):
            url = f"{API}/profile/posts?profile_user_id={pub['author_id']}&limit=50"
            if cursor:
                url += f"&cursor={urllib.request.quote(cursor)}"
            d = get(url, a.pause)
            if not d:
                break
            mine += [p for p in d.get("posts", []) if p.get("publication_id") == pub["id"]]
            cursor = d.get("nextCursor")
            if not cursor:
                break
        mine = list({p.get("id") or p.get("canonical_url"): p for p in mine}.values())
        free = [p for p in mine if p.get("audience") == "everyone" and p.get("type", "newsletter") == "newsletter"]
        if len(free) < 8:
            continue
        scores = [score(p) for p in free]
        med = statistics.median(scores)
        dates = sorted(p["post_date"][:10] for p in free)
        baselines.append({"publication": pub["name"], "id": pub["id"], "posts": len(free),
                          "median_engagement": med, "window": [dates[0], dates[-1]],
                          "categories": pub["categories"]})
        for p in free:
            s = score(p)
            posts.append({
                "publication": pub["name"], "publication_id": pub["id"], "categories": pub["categories"],
                "title": p.get("title"), "subtitle": p.get("subtitle"), "url": p.get("canonical_url"),
                "date": p.get("post_date", "")[:10], "wordcount": p.get("wordcount"),
                "reactions": p.get("reaction_count") or 0, "comments": p.get("comment_count") or 0,
                "restacks": p.get("restacks") or 0, "engagement": s, "baseline_median": med,
                "lift": round(s / med, 2) if med else None})
        print(f"[{n}/{len(pubs)}] {pub['name']}: {len(free)} posts, median {med}", file=sys.stderr)

    stamp = datetime.now(timezone.utc).replace(microsecond=0).isoformat()
    meta = {"collected_at": stamp, "source": "substack.com public JSON (category leaderboards, profile posts)",
            "engagement": "reactions (likes) + comments + restacks, as shown publicly on each post",
            "lift": "post engagement / median engagement of the same publication's recent free posts",
            "categories": a.categories}
    sfx = f"_{a.tag}" if a.tag else ""
    meta["handles"] = a.handles
    (OUT / f"substack_posts{sfx}.json").write_text(json.dumps({"meta": meta, "posts": posts}, indent=1, ensure_ascii=False))
    (OUT / f"substack_baselines{sfx}.json").write_text(json.dumps({"meta": meta, "publications": baselines}, indent=1, ensure_ascii=False))
    print(f"wrote {len(posts)} posts from {len(baselines)} publications", file=sys.stderr)


if __name__ == "__main__":
    main()
