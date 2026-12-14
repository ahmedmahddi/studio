"""Merge Substack scan files, drop duplicate posts and recompute each publication's baseline.

    python tools/substack_normalise.py   ->  editorial/data/substack_all.json
"""
from __future__ import annotations

import json
import statistics
from collections import defaultdict
from pathlib import Path

D = Path(__file__).resolve().parents[1] / "editorial" / "data"


def main() -> None:
    posts, metas = {}, []
    for f in sorted(D.glob("substack_posts*.json")):
        data = json.loads(f.read_text())
        metas.append({"file": f.name, **data["meta"]})
        for p in data["posts"]:
            posts.setdefault(p["url"], p)
    by = defaultdict(list)
    for p in posts.values():
        by[p["publication_id"]].append(p)
    out, pubs = [], []
    for pid, ps in by.items():
        if len(ps) < 8:
            continue
        med = statistics.median(p["engagement"] for p in ps)
        pubs.append({"publication": ps[0]["publication"], "id": pid, "posts": len(ps), "median_engagement": med})
        for p in ps:
            p["baseline_median"] = med
            p["lift"] = round(p["engagement"] / med, 2) if med else None
            out.append(p)
    (D / "substack_all.json").write_text(json.dumps(
        {"meta": {"sources": metas, "note": "deduplicated by URL; baselines recomputed per publication"},
         "publications": sorted(pubs, key=lambda x: -x["median_engagement"]), "posts": out},
        indent=1, ensure_ascii=False))
    print(f"{len(out)} unique posts, {len(pubs)} publications")


if __name__ == "__main__":
    main()
