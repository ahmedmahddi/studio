"""Write CONCEPTS.md, YOUTUBE_COMPETITION.md and RANKING.md from editorial/research/*.json and the scores below.

Scores are editorial judgements (1-10) recorded here with a one-line reason each, so the ranking is
reproducible and easy to argue with. Everything factual is read from the research files.
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
R = ROOT / "editorial" / "research"
E = ROOT / "editorial"

WEIGHTS = {"audience": 0.25, "story": 0.20, "credibility": 0.20, "visual": 0.15, "production": 0.10,
           "evergreen": 0.10}
LABELS = {"audience": "Audience potential", "story": "Storytelling strength", "credibility": "Scientific credibility",
          "visual": "Visual potential", "production": "Production ease", "evergreen": "Evergreen value"}

# concept -> (proposed title, {criterion: (score, reason)})
SCORES = {
    "c01-person-you-become": ("The Stranger You Will Become", {
        "audience": (8, "Strong Substack cluster (6 articles, median lift 15.5x); TED/TED-Ed prove demand; medium saturation"),
        "story": (9, "Built-in mystery: 1950 Scottish teenagers re-rated at 77; two honest turns"),
        "credibility": (8, "8 of 9 claims verified; the dispute over the illusion is part of the story"),
        "visual": (10, "The channel's child/adult yellow-scarf motif is literally the subject"),
        "production": (8, "Fully illustrable; a few simple charts; no archival dependence"),
        "evergreen": (9, "Personal identity never dates")}),
    "c02-nobody-is-watching": ("The Spotlight Isn't on You", {
        "audience": (8, "Biggest Substack signal (446k engagements) but many near-identical YouTube titles"),
        "story": (7, "Three illusions in sequence; satisfying but predictable arc"),
        "credibility": (6, "Mostly small single-lab studies; no large replication of the spotlight effect"),
        "visual": (8, "Stage-light metaphor, crowds, staircase"),
        "production": (9, "Simple to illustrate; one small chart"),
        "evergreen": (9, "Timeless social anxiety")}),
    "c03-overthinking-trap": ("Self-Reflection Is Not Insight", {
        "audience": (8, "Strong signal (78k engagements) and endless search demand for 'overthinking'"),
        "story": (7, "Good paradox; risk of sliding into tips content"),
        "credibility": (7, "Robust correlational core; distancing evidence mostly one lab network"),
        "visual": (7, "Interior, night-time scenes; harder to vary"),
        "production": (9, "Simple to illustrate"),
        "evergreen": (9, "Timeless")}),
    "c04-great-sameness": ("Why Everything Looks the Same Now", {
        "audience": (8, "Two big outliers (Mastroianni 20x, India 46x); videos are single-domain opinion"),
        "story": (8, "Cross-domain 'exhibits' with two counter-evidence twists"),
        "credibility": (7, "Peer-reviewed core but car colours and box office are industry data"),
        "visual": (9, "Grey car park and one yellow car: a perfect channel image"),
        "production": (6, "Many data charts across five domains"),
        "evergreen": (6, "Trend data dates quickly; needs refreshing")}),
    "c05-happiness-forecast": ("Why We're Wrong About What Will Make Us Happy", {
        "audience": (8, "Strong signal (47k engagements, median lift 17x); Gilbert's TED talk shows huge demand"),
        "story": (9, "Teaches the bias, then audits its own famous examples: a strong twist"),
        "credibility": (9, "8 of 9 verified, with the modern corrections (Lucas, Lindqvist, Levine)"),
        "visual": (8, "Fork in the road, the two Californias, lottery night"),
        "production": (8, "Illustrations plus three simple graphics"),
        "evergreen": (10, "Every viewer makes these predictions")}),
    "c06-friendship-recession": ("Where Did All Our Friends Go?", {
        "audience": (7, "Clear signal (40k engagements) but Kurzgesagt's 'Loneliness' (~28M) owns the space"),
        "story": (8, "Forensic trace of the '15 cigarettes' claim gives it a distinct spine"),
        "credibility": (9, "8 of 10 verified; checked the viral figure against the source paper"),
        "visual": (8, "The diner booth whose chairs vanish and return"),
        "production": (8, "One time-series chart plus illustrations"),
        "evergreen": (7, "Time-use data will be updated; core holds")}),
    "c07-weird-minds": ("The Weirdest People in the World", {
        "audience": (5, "Weak Substack signal; YouTube coverage is lectures only (low supply, unclear demand)"),
        "story": (9, "Science correcting itself twice: WEIRD, then the critique of its flagship example"),
        "credibility": (9, "9 of 10 verified; up to date with 2025/26 critique and Many Labs 2"),
        "visual": (8, "The Müller-Lyer illusion on screen, interactive for the viewer"),
        "production": (7, "Maps and charts; care needed depicting small-scale societies"),
        "evergreen": (9, "Method story ages well")}),
    "c08-dark-side-of-empathy": ("One Face, a Million Deaths", {
        "audience": (6, "Modest signal (7k engagements); Big Think's Bloom clip ~514k"),
        "story": (9, "Famous effect meets failed replications: an excellent turn"),
        "credibility": (8, "Honest about replication failures; several classics only secondary"),
        "visual": (7, "Single face versus crowd; must avoid real victims"),
        "production": (8, "Illustrations and one counter graphic"),
        "evergreen": (8, "Timeless moral question; sensitive subject matter")}),
    "c09-understand-ancestors": ("Where Your Language Turns Foreign", {
        "audience": (7, "Huge single outlier (29x lift) but the premise is owned by Simon Roper and YesterVid"),
        "story": (8, "Clear century-by-century journey"),
        "credibility": (7, "No measured intelligibility data; pronunciation is reconstruction"),
        "visual": (9, "Public-domain manuscripts (Beowulf, Ellesmere Chaucer, 1611 title page)"),
        "production": (3, "Our synthetic voice cannot read Old or Middle English; needs a human reader"),
        "evergreen": (10, "Fully evergreen")}),
    "c10-sisyphus": ("Sisyphus Meets the Lab", {
        "audience": (7, "Strong lift (median 45x) on 'modern Sisyphus'; Camus explainers reach 0.3-1.7M"),
        "story": (8, "Myth tested against the IKEA effect and the 'bullshit jobs' surveys"),
        "credibility": (6, "Only 6 verified; Ariely co-authorship issue; Camus line needs a licensed check"),
        "visual": (9, "Public-domain Titian and Stuck paintings; the boulder"),
        "production": (7, "Copyright care with Camus and modern translations"),
        "evergreen": (9, "Timeless")}),
}


def total(s: dict) -> float:
    return round(sum(WEIGHTS[k] * v[0] for k, v in s.items()), 2)


def load() -> list[dict]:
    out = []
    for f in sorted(R.glob("c*.json")):
        d = json.loads(f.read_text())
        title, s = SCORES[d["concept_id"]]
        d["proposed_title"], d["scores"], d["total"] = title, s, total(s)
        d["verified"] = sum(c["status"] == "verified" for c in d["claims"])
        out.append(d)
    return out


def main() -> None:
    cs = load()
    ranked = sorted(cs, key=lambda d: (-d["total"], -d["scores"]["credibility"][0]))

    # ---- CONCEPTS.md
    L = ["# Ten documentary concepts", "",
         "Each concept is an original film inspired by an idea cluster in `SUBSTACK_SIGNALS.md` and researched",
         "independently (full evidence, quotes and links: `research/<id>.json`). Titles are proposals.", ""]
    for d in cs:
        L += [f"## {d['proposed_title']} (`{d['concept_id']}`)", "",
              f"*Working title in research:* {d['working_title']}  ",
              f"*Logline:* {d['logline']}  ",
              f"*Core question:* {d['core_question']}", "",
              f"**Evidence:** {len(d['claims'])} claims, {d['verified']} verified against an opened source.", ""]
        for c in d["claims"]:
            L.append(f"- *{c['status']}*: {c['text']} ({c['citation'].split('.')[0]})")
        L += ["", f"**Contested or not to be claimed:** {d['replication_and_controversy']}", "",
              "**Original scenario (beats):**", ""]
        L += [f"{i}. {b}" for i, b in enumerate(d["story_beats"], 1)]
        L += ["", "**Visual ideas:** " + " · ".join(d["visual_ideas"]), "",
              "**Risks:** " + " · ".join(d["risks"]), ""]
    (E / "CONCEPTS.md").write_text("\n".join(L) + "\n")

    # ---- YOUTUBE_COMPETITION.md
    L = ["# YouTube competition and demand", "",
         "Collected with web search; the YouTube Data API was not available in this environment, so view",
         "counts are those shown by search results or third-party trackers (marked), often unknown. Treat",
         "this as directional. 'Saturation' = how much existing long-form coverage there is for our angle.", "",
         "| Concept | Saturation | Biggest competitor found | Our gap |", "|---|---|---|---|"]
    for d in cs:
        y = d["youtube"]
        top = y["videos"][0] if y["videos"] else {}
        known = [v for v in y["videos"] if any(ch.isdigit() for ch in str(v.get("views", "")))]
        if known:
            top = known[0]
        comp = f"{top.get('title', '')} ({top.get('channel', '')}; {top.get('views', 'unknown')})" if top else "none"
        L.append(f"| {d['proposed_title']} | {y['saturation']} | {comp} | {y['gap']} |")
    L += [""]
    for d in cs:
        y = d["youtube"]
        L += [f"## {d['proposed_title']}", "", "Searches: " + "; ".join(f"`{q}`" for q in y["queries"]), ""]
        L += [f"- [{v['title']}]({v['url']}) · {v['channel']} · views: {v['views']} · {v.get('published', '')} · "
              f"{v.get('angle', '')}" for v in y["videos"]]
        L.append("")
    (E / "YOUTUBE_COMPETITION.md").write_text("\n".join(L) + "\n")

    # ---- RANKING.md
    keys = list(WEIGHTS)
    L = ["# Ranking", "",
         "Each concept is scored 1-10 on six criteria; the total is the weighted average. Weights:",
         ", ".join(f"{LABELS[k]} {int(WEIGHTS[k] * 100)}%" for k in keys) + ".",
         "*Production ease* is scored so that higher means simpler (fewer rights, voice or data problems).", "",
         "| Rank | Concept | " + " | ".join(LABELS[k] for k in keys) + " | **Total** |",
         "|---:|---|" + "---:|" * len(keys) + "---:|"]
    for i, d in enumerate(ranked, 1):
        L.append(f"| {i} | {d['proposed_title']} | " + " | ".join(str(d['scores'][k][0]) for k in keys)
                 + f" | **{d['total']:.2f}** |")
    L += ["", "## Reasons", ""]
    for d in ranked:
        L += [f"### {d['proposed_title']} ({d['total']:.2f})", ""]
        L += [f"- **{LABELS[k]} {d['scores'][k][0]}**: {d['scores'][k][1]}" for k in keys]
        L.append("")
    (E / "RANKING.md").write_text("\n".join(L) + "\n")
    print("\n".join(f"{d['total']:.2f}  {d['concept_id']}" for d in ranked))


if __name__ == "__main__":
    main()
