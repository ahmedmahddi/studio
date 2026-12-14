"""Licence policy shared by asset acquisition and QC.

Only licences that clearly allow commercial use AND modification (we crop,
animate and grade every image) are accepted. Share-alike (CC BY-SA) is
rejected by default: whether a video using an SA image must itself be SA is
unsettled, so it counts as "uncertain commercial permission".
"""
from __future__ import annotations

import re

# canonical licence -> attribution required?
ACCEPTED = {
    "Public domain": False,
    "CC0": False,
    "US Government work (public domain)": False,
    "No known restrictions on publication": False,
    "Owned (generated in-house)": False,
    "CC BY 1.0": True, "CC BY 2.0": True, "CC BY 2.5": True,
    "CC BY 3.0": True, "CC BY 4.0": True,
}


def canonical(raw: str | None) -> str | None:
    """Map a licence string from an archive to a canonical accepted name, or None."""
    if not raw:
        return None
    s = re.sub(r"[\s_]+", " ", str(raw)).strip().lower()
    if re.search(r"\b(nc|nd|non-?commercial|no ?deriv|by-sa|by sa|sharealike|share-alike|gfdl|fair use|"
                 r"all rights reserved|copyrighted)\b", s):
        return None
    if s in ("pd", "public domain") or s.startswith("pd-") or s.startswith("public domain"):
        return "Public domain"
    if s.startswith("cc0") or s.startswith("cc-zero") or "cc0" in s.split():
        return "CC0"
    m = re.fullmatch(r"cc[ -]by[ -]?(\d\.\d)(?:[ -]?\w+)?", s)
    if m and f"CC BY {m.group(1)}" in ACCEPTED:
        return f"CC BY {m.group(1)}"
    if s.startswith("no known restrictions"):
        return "No known restrictions on publication"
    if s.startswith("us government work"):
        return "US Government work (public domain)"
    if s.startswith("owned"):
        return "Owned (generated in-house)"
    return None


def attribution_required(lic: str) -> bool:
    return ACCEPTED.get(lic, True)


def check_entry(entry: dict) -> list[str]:
    """Problems with one assets.json register entry (empty list = acceptable)."""
    problems = []
    lic = entry.get("license")
    if lic not in ACCEPTED:
        problems.append(f"licence {lic!r} is not on the accepted list")
    if entry.get("commercial_use") is not True:
        problems.append("commercial_use is not confirmed true")
    for field in ("source", "retrieved_at"):
        if not entry.get(field):
            problems.append(f"missing '{field}'")
    if lic in ACCEPTED and ACCEPTED[lic] and not entry.get("attribution"):
        problems.append("attribution required but none recorded")
    if entry.get("source") not in ("generated", None) and not entry.get("source_url"):
        problems.append("missing 'source_url' (provenance)")
    return problems
