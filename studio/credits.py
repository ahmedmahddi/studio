"""Free-credit safeguards for metered providers (Deepgram credit, Cloudflare daily neurons).

Nothing here can spend money: the accounts have no card. The point is to never
exhaust the free allowances by accident, and to see exactly what was used.

* Every metered request is checked BEFORE it is sent (`guard`) and recorded AFTER
  it succeeds (`record`) in the `usage` table of studio.db.
* A whole narration run is estimated up front (`preflight`); if it would cross
  any cap, nothing is sent at all.
* Caps: per request, per project, per UTC day and lifetime (credit minus a
  reserve that is never touched). Defaults below; override in budget.json at
  the studio root.
* HTTP 402 (credit exhausted) or 401/403 from a provider sets a halt flag.
  While it is set every metered call is refused, and jobs fail without retry
  (exit code 4). Only the owner clears it: `python -m studio credits --clear-halt`.
* Deepgram keys with the Member role cannot read the account balance, so the
  ledger is the source of truth; the owner can compare it with the console.
"""
from __future__ import annotations

import json
import math
from datetime import datetime, timezone

from . import db
from .util import ROOT, NoRetryError

# Official list prices (https://deepgram.com/pricing, checked 2026-12-14). Opting out
# of the Model Improvement Program has no price impact since 2026-03-05.
PRICES = {
    ("deepgram", "tts"): {"unit": "char", "usd_per_unit": 0.030 / 1000, "model": "Aura-2"},
    ("deepgram", "tts_flux"): {"unit": "char", "usd_per_unit": 0.045 / 1000, "model": "Flux TTS"},
    ("deepgram", "stt"): {"unit": "second", "usd_per_unit": 0.0043 / 60, "model": "Nova-3 pre-recorded"},
    # Cloudflare free plan: 10,000 neurons/day; aura-1 = 1,363.64 neurons per 1k characters.
    ("cloudflare", "tts"): {"unit": "char", "neurons_per_unit": 1363.64 / 1000, "model": "@cf/deepgram/aura-1"},
}

DEFAULTS = {
    "deepgram": {
        "credit_usd": 200.0,           # one-time free credit
        "reserve_usd": 20.0,           # never spent: a safety margin against estimate error
        "per_project_usd": 2.0,        # a 15-minute documentary is about $0.50 incl. alignment
        "per_day_usd": 5.0,
        "per_request_chars": 2000,     # Deepgram's own per-request limit
    },
    "cloudflare": {
        "per_day_neurons": 9000,       # of the 10,000 free daily neurons (UTC day)
        "per_request_chars": 2000,
    },
}


class BudgetError(NoRetryError):
    """A credit safeguard refused the request. Not retryable: the worker fails the job (exit 4)."""


def limits() -> dict:
    cfg = {k: dict(v) for k, v in DEFAULTS.items()}
    path = ROOT / "budget.json"
    if path.exists():
        for prov, over in json.loads(path.read_text(encoding="utf-8")).items():
            cfg.setdefault(prov, {}).update(over)
    return cfg


def estimate(provider: str, kind: str, units: float) -> dict:
    p = PRICES.get((provider, kind))
    if p is None:
        return {"usd": 0.0, "neurons": 0.0}
    return {"usd": round(units * p.get("usd_per_unit", 0.0), 6),
            "neurons": round(units * p.get("neurons_per_unit", 0.0), 2)}


def _today() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d")


def totals(conn, provider: str, project: str | None = None) -> dict:
    def q(where: str, args: tuple) -> dict:
        r = conn.execute(f"SELECT COALESCE(SUM(usd),0) usd, COALESCE(SUM(neurons),0) neurons, COUNT(*) n "
                         f"FROM usage WHERE provider=? {where}", (provider, *args)).fetchone()
        return {"usd": r["usd"], "neurons": r["neurons"], "requests": r["n"]}
    out = {"lifetime": q("", ()), "today": q("AND day=?", (_today(),))}
    if project:
        out["project"] = q("AND project_id=?", (project,))
    return out


def halted(conn, provider: str) -> str | None:
    r = conn.execute("SELECT reason FROM credit_halts WHERE provider=?", (provider,)).fetchone()
    return r["reason"] if r else None


def halt(provider: str, reason: str) -> None:
    with db.connect() as conn:
        conn.execute("INSERT OR REPLACE INTO credit_halts(provider, reason, at) VALUES(?,?,?)",
                     (provider, reason[:500], db.now()))


def clear_halt(provider: str | None = None) -> int:
    with db.connect() as conn:
        if provider:
            return conn.execute("DELETE FROM credit_halts WHERE provider=?", (provider,)).rowcount
        return conn.execute("DELETE FROM credit_halts").rowcount


def check(conn, provider: str, project: str, usd: float = 0.0, neurons: float = 0.0,
          chars: int = 0) -> None:
    """Raise BudgetError if spending `usd`/`neurons` now would cross any cap."""
    if provider not in PRICES_PROVIDERS:
        return
    why = halted(conn, provider)
    if why:
        raise BudgetError(f"{provider} is halted ({why}). Nothing was sent. The owner must check the account, "
                          f"then clear it with: python -m studio credits --clear-halt")
    lim = limits().get(provider, {})
    if chars and chars > lim.get("per_request_chars", math.inf):
        raise BudgetError(f"{provider}: request of {chars} characters exceeds per-request cap "
                          f"{lim['per_request_chars']}")
    t = totals(conn, provider, project)
    checks = []
    if "credit_usd" in lim:
        ceiling = lim["credit_usd"] - lim.get("reserve_usd", 0)
        checks.append(("lifetime credit (excluding reserve)", t["lifetime"]["usd"] + usd, ceiling, "$"))
    if "per_project_usd" in lim:
        checks.append((f"project '{project}'", t["project"]["usd"] + usd, lim["per_project_usd"], "$"))
    if "per_day_usd" in lim:
        checks.append(("today (UTC)", t["today"]["usd"] + usd, lim["per_day_usd"], "$"))
    if "per_day_neurons" in lim:
        checks.append(("today's neurons (UTC)", t["today"]["neurons"] + neurons, lim["per_day_neurons"], ""))
    for label, would, cap, cur in checks:
        if would > cap + 1e-9:
            raise BudgetError(f"{provider}: {label} would reach {cur}{would:.4f}, over the cap of {cur}{cap:.4f}. "
                              f"Nothing was sent. Raise the cap in budget.json only if the owner agrees.")


PRICES_PROVIDERS = {p for p, _ in PRICES}


def guard(provider: str, kind: str, units: float, project: str, chars: int = 0) -> dict:
    est = estimate(provider, kind, units)
    with db.connect() as conn:
        check(conn, provider, project, est["usd"], est["neurons"], chars)
    return est


def record(provider: str, kind: str, units: float, project: str, model: str = "", note: str = "") -> dict:
    est = estimate(provider, kind, units)
    with db.connect() as conn:
        conn.execute("INSERT INTO usage(at, day, provider, kind, model, project_id, units, usd, neurons, note) "
                     "VALUES(?,?,?,?,?,?,?,?,?,?)",
                     (db.now(), _today(), provider, kind, model, project, units, est["usd"], est["neurons"],
                      note[:200]))
    return est


def preflight(provider: str, project: str, chars: int, speech_seconds: float, align: bool,
              kind: str = "tts") -> dict:
    """Check a whole run before anything is sent. Returns the estimate."""
    tts = estimate(provider, kind, chars)
    stt = estimate(provider, "stt", speech_seconds) if align else {"usd": 0.0, "neurons": 0.0}
    total = {"usd": round(tts["usd"] + stt["usd"], 6), "neurons": round(tts["neurons"] + stt["neurons"], 2)}
    with db.connect() as conn:
        check(conn, provider, project, total["usd"], total["neurons"])
    return total


def summary() -> dict:
    out = {}
    with db.connect() as conn:
        for prov, lim in limits().items():
            t = totals(conn, prov)
            by_project = {r["project_id"]: round(r["usd"], 4) for r in conn.execute(
                "SELECT project_id, SUM(usd) usd FROM usage WHERE provider=? GROUP BY project_id", (prov,))}
            entry = {"limits": lim, "lifetime": t["lifetime"], "today": t["today"], "by_project": by_project,
                     "halted": halted(conn, prov)}
            if "credit_usd" in lim:
                entry["estimated_credit_remaining_usd"] = round(lim["credit_usd"] - t["lifetime"]["usd"], 4)
            out[prov] = entry
    return out
