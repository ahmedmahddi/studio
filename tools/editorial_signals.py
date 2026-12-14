"""Write editorial/SUBSTACK_SIGNALS.md: the shortlisted Substack articles grouped by underlying idea.

The shortlist (title fragments per idea cluster) is chosen by hand from editorial/data/substack_all.json;
all numbers are read from the data, never typed in.
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "editorial" / "data" / "substack_all.json"

CLUSTERS = [
    ("c01-person-you-become", "Becoming someone else: identity change over a lifetime", [
        "how can you be behind in life", "The Slow Burn of Becoming Yourself",
        "life isn't about finding yourself, it's about creating yourself", "The pain of outgrowing your old life",
        "The Neuroscience Of Personality", "How to know yourself"]),
    ("c02-nobody-is-watching", "Other people's judgement: letting go of being watched", [
        "for your own sanity, let things be", "the “let them” theory", "let whoever think whatever",
        "who are you when you’re not pleasing anyone", "your fear of looking stupid is holding you back",
        "i find so much freedom in being nothing to nobody"]),
    ("c03-overthinking-trap", "Self-awareness that hurts: overthinking and rumination", [
        "Why Highly Self-Aware People Suffer in Ways No One Sees", "Why Highly Self-Aware People Can’t Stop Overthinking",
        "the nightmare of being too self-aware to fix yourself", "Why Deep Thinkers Feel So Alone"]),
    ("c04-great-sameness", "The great sameness: declining deviance and homogenised culture", [
        "The Decline of Deviance", "Nobody Has A Personality Anymore", "Everything is Becoming a Game",
        "Born in the wrong generation"]),
    ("c05-happiness-forecast", "What actually makes a life good: mis-predicting happiness", [
        "Why a ‘Boring’ Life Might Be the Happiest One", "Face it: you're a crazy person",
        "35 Rules for Living an Excellent Life"]),
    ("c06-friendship-recession", "The friendship recession: loneliness and disconnection", [
        "the loneliness of young adulthood", "You Are No Longer Invited to Dinner", "The Age Of Abandonment",
        "Sometimes the reason you can’t find people you resonate with"]),
    ("c07-weird-minds", "Whose minds does psychology study? Culture and cognition", [
        "Harari vs. Henrich", "Does History have a Replication Crisis", "The Invention of Islamic Invention"]),
    ("c08-dark-side-of-empathy", "When empathy misleads: compassion, crowds and cruelty", [
        "How Empathy Makes Us Cruel and Irrational", "False Compassion Always Ends in Hatred",
        "Most \"Good People\" Are Only One Crowd Away From Evil", "Ordinary People Do Terrible Things"]),
    ("c09-understand-ancestors", "Time travel through language and the deep past", [
        "How far back in time can you understand English", "The coolest medieval woman you've never heard of",
        "Unsolved historical mysteries that keep me up at night", "Why the Bronze Age collapsed"]),
    ("c10-sisyphus", "Meaning, absurdity and modern work", [
        "Modern Sisyphus: The Absurdity of the Corporate World", "Existentialism in a Capitalist World",
        "The Examined Life in the Age of Optimisation"]),
]


def main() -> None:
    posts = json.loads(DATA.read_text())["posts"]
    L = ["# Substack signals", "",
         "Articles that clearly outperformed their own publication. **Lift** = engagement ÷ that publication's",
         "median engagement over its recent free posts (likes + comments + restacks, the only public signals).",
         "Data: `data/substack_all.json`, collected with `tools/substack_scan.py`; regenerate this file with",
         "`tools/editorial_signals.py`. Articles are inspiration only; nothing here is used as a source.", ""]
    total = 0
    for cid, name, frags in CLUSTERS:
        rows = []
        for f in frags:
            hits = sorted((p for p in posts if f.lower() in (p["title"] or "").lower()), key=lambda p: -p["engagement"])
            seen = set()
            for p in hits:
                if p["url"] in seen:
                    continue
                seen.add(p["url"])
                rows.append(p)
        rows.sort(key=lambda p: -(p["lift"] or 0))
        eng = sum(p["engagement"] for p in rows)
        L += [f"## {name} (`{cid}`)", "",
              f"{len(rows)} articles · {eng:,} combined engagements · median lift "
              f"{sorted(p['lift'] for p in rows)[len(rows) // 2]:.1f}×", "",
              "| Article | Publication | Date | Likes | Comments | Restacks | Baseline (median) | Lift |",
              "|---|---|---|---:|---:|---:|---:|---:|"]
        for p in rows:
            L.append(f"| [{p['title'].strip()}]({p['url']}) | {p['publication'].strip()} | {p['date']} | "
                     f"{p['reactions']:,} | {p['comments']:,} | {p['restacks']:,} | {p['baseline_median']:,.0f} | "
                     f"{p['lift']:.1f}× |")
        L.append("")
        total += len(rows)
    L.insert(6, f"**{total} articles across {len(CLUSTERS)} idea clusters.**\n")
    (ROOT / "editorial" / "SUBSTACK_SIGNALS.md").write_text("\n".join(L) + "\n")
    print(total, "articles")


if __name__ == "__main__":
    main()
