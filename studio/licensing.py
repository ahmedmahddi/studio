"""Licence policy shared by asset acquisition and QC.

Only licences that clearly allow commercial use AND modification (we crop,
animate and grade every image) are accepted. Share-alike (CC BY-SA) is
rejected by default: whether a video using an SA image must itself be SA is
unsettled, so it counts as "uncertain commercial permission".
"""
from __future__ import annotations

import datetime
import re

# canonical licence -> attribution required?
ACCEPTED = {
    "Public domain": False,
    "CC0": False,
    "US Government work (public domain)": False,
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
    if s.startswith("no known restriction"):
        return "No known restrictions on publication"
    if s.startswith("us government work"):
        return "US Government work (public domain)"
    if s.startswith("owned"):
        return "Owned (generated in-house)"
    return None


# Licences that are not a grant from a rights holder but a claim that no rights remain:
# these need a documented basis (date, author death, government authorship).
NEEDS_BASIS = {"Public domain", "US Government work (public domain)"}

# Library of Congress "No known restrictions on publication" is NOT accepted on its own:
# it means the Library is unaware of restrictions, not that the work is free. An item
# qualifies only with a dated public-domain basis (see pd_basis).
LOC_NO_KNOWN = "No known restrictions on publication"

CREATED_YEARS = 120      # US term for anonymous / corporate / unpublished works (17 U.S.C. 302(c))
DEATH_YEARS = 70         # life+70: the longest common term worldwide


def latest_year(text) -> int | None:
    """Most conservative (latest) four-digit year in a free-text date, e.g. '[between 1900 and 1910]' -> 1910."""
    years = [int(y) for y in re.findall(r"(?<!\d)(1[4-9]\d\d|20\d\d)(?!\d)", str(text or ""))]
    return max(years) if years else None


def pd_basis(date_text=None, author_death: int | None = None, today: int | None = None) -> str | None:
    """A documented public-domain basis, or None when it cannot be established.

    - created more than 120 years ago: past the US term for anonymous, corporate and unpublished
      works, and past life+70 / anonymous+70 terms for any plausible author;
    - or the named author died more than 70 years ago (life+70 expired).
    """
    year_now = today or datetime.date.today().year
    if author_death and author_death < year_now - DEATH_YEARS:
        return f"author died {author_death}: life+{DEATH_YEARS} term expired"
    year = latest_year(date_text)
    if year and year < year_now - CREATED_YEARS:
        return f"created {year}: more than {CREATED_YEARS} years ago"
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
    if lic in NEEDS_BASIS and not entry.get("rights_basis"):
        problems.append("public-domain claim has no documented 'rights_basis'")
    if entry.get("source") not in ("generated", None) and not entry.get("source_url"):
        problems.append("missing 'source_url' (provenance)")
    return problems
