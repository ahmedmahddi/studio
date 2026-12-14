"""Build the Documentary 01 script-review package (deliverables/doc01-script-review/).

Reads the files tools/draft_stranger.py writes and the image brief, estimates timings from word counts
(Pluto narrates at about 156 words per minute, measured on the previous film), and writes the Markdown
review documents plus SHA256SUMS. Nothing here calls a paid service or generates narration.
"""
from __future__ import annotations

import hashlib
import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
import draft_stranger as D  # noqa: E402

P = D.P
OUT = ROOT / "deliverables" / "doc01-script-review"
WPM = 156.0          # aura-2-pluto-en, measured: 149 words in 57.28 s
GAP = 0.35           # pause between sentences
CARD = 2.5           # chapter card hold
SCENE_GAP = 1.2      # breath between chapters


def mmss(t: float) -> str:
    return f"{int(t // 60)}:{int(t % 60):02d}"


def timeline():
    """Estimated start time of every sentence, plus extra holds from the storyboard."""
    t, out = 0.35, {}
    holds = {("s01", 3): 3.0, ("s02", 11): 3.0, ("s05", 4): 4.0, ("s06", 12): 3.0, ("s07", 6): 1.5, ("s07", 13): 3.0, ("s07", 14): 1.5, ("s07", 15): 5.6}
    for sid, label, title, claims, sents in D.CHAPTERS:
        if sid in D.CHAPTER_CARDS:
            t += CARD
        for i, s in enumerate(sents):
            out[(sid, i)] = t
            t += len(s.split()) / WPM * 60 + GAP + holds.get((sid, i), 0.0)
        out[(sid, "end")] = t
        t += SCENE_GAP
    return out, t


def visual_items(tl):
    items = []
    for s in D.SHOTS:
        if s["role"] == "thumbnail":
            continue
        t0 = tl[(s["scene"], s["cue"]["sentence"])] + s["cue"]["offset"]
        if s["scene"] in D.CHAPTER_CARDS and s["cue"]["sentence"] == 0 and not s["cue"]["offset"]:
            t0 -= CARD  # the chapter card sits on the chapter plate
        items.append((t0, s["code"], s["purpose"], s["scene"]))
    for g in D.GRAPHICS:
        if g["kind"] in ("diagram", "archival+type"):
            items.append((tl[(g["scene"], g["cue"]["sentence"])] + g["cue"]["offset"], g["id"],
                          (g.get("diagram") or {}).get("title") or g.get("what", "")[:60], g["scene"]))
    for r in D.REUSE:
        items.append((tl[(r["scene"], r["cue"]["sentence"])] + r["cue"]["offset"], r["code"] + " (reuse)", r["what"][:60], r["scene"]))
    items.sort()
    return items


def w(name: str, text: str) -> None:
    (OUT / name).write_text(text.rstrip() + "\n", encoding="utf-8")


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    tl, total = timeline()
    items = visual_items(tl)
    words = sum(len(" ".join(s).split()) for *_, s in D.CHAPTERS)
    chars = sum(len(" ".join(s)) for *_, s in D.CHAPTERS)
    srcs = {s["id"]: s for s in D.SOURCES}
    illus = [s for s in D.SHOTS if s["role"] != "thumbnail"]
    NB = len({s["batch"] for s in D.SHOTS})
    durs = [(items[i + 1][0] if i + 1 < len(items) else total) - items[i][0] for i in range(len(items))]

    # ------------------------------------------------------------------ SCRIPT.md
    L = ["# The Stranger You Will Become: narration script (for review)", "",
         "Documentary 01 · series *mind-and-time* · narrator Deepgram Aura-2 Pluto (not yet generated).", "",
         f"**{words} words** · {chars:,} characters · estimated **{mmss(total)}** with chapter cards and holds "
         f"(speech alone ≈ {mmss(words / WPM * 60)} at Pluto's measured {WPM:.0f} wpm).", "",
         "Sentence numbers (`[s04·8]`) are the cue points the storyboard and the Remotion edit plan attach to; "
         "changing a sentence's wording is free, but adding or removing a sentence shifts the cues "
         "(re-run `tools/draft_stranger.py`, which checks them).", "",
         "## Chapter structure", "", "| # | Chapter | Starts | Words | Runs | Job in the story |", "|---|---|---|---|---|---|"]
    jobs = {"s01": "Hook: the photograph test, then the Scottish mystery as a promise",
            "s02": "The core finding and its cost", "s03": "Counterarguments and limits: is it a trick of memory?",
            "s04": "Long-term evidence: average change and rank-order stability; James 'half right'",
            "s05": "The 63-year study: the centrepiece, with its caveats", "s06": "Why: the future self feels like someone else",
            "s07": "Philosophical close and bookend"}
    for sid, label, title, cl, sents in D.CHAPTERS:
        n = len(" ".join(sents).split())
        start = tl[(sid, 0)] - (CARD if sid in D.CHAPTER_CARDS else 0)
        L.append(f"| {label} | {title} | {mmss(start)} | {n} | {mmss(tl[(sid, 'end')] - start)} | {jobs[sid]} |")
    L.append("")
    for sid, label, title, cl, sents in D.CHAPTERS:
        L += [f"## {label}: {title} ({sid})", ""]
        if cl:
            L += ["*Claims:* " + ", ".join(f"`{c}`" for c in cl), ""]
        for i, s in enumerate(sents):
            L.append(f"`[{sid}·{i}]` {mmss(tl[(sid, i)])}  {s}  ")
        L.append("")
    L += ["## What the script deliberately does not say", "",
          "- No dollar figures for the 'overpaying' finding (the often-retold concert-ticket numbers were not verified).",
          "- No effect sizes from the 2013 paper; it is described as reported versus predicted change.",
          "- The six characteristics in the Scottish study are not listed; only the two the abstract names.",
          "- No claim that people 'become different people', and no claim that the brain treats the future self "
          "'as a stranger'. The fMRI finding is described as individual differences that predicted choices.",
          "- Parfit is paraphrased, not quoted.",
          "- No self-help advice: the close offers a way of seeing, not a technique."]
    w("SCRIPT.md", "\n".join(L))

    # ------------------------------------------------------------------ SOURCES_AND_VERIFICATION.md
    L = ["# Sources and claim verification", "",
         "Every factual sentence in the script is tied to a claim id; each claim cites a source and, where "
         "the abstract or page was opened, the exact supporting sentence. Status: **verified** = the quote was "
         "matched against the opened abstract/page; **secondary** = the citation exists (Crossref or the "
         "authors' summary) but the specific wording was not matched against the full text.", "",
         "| Claim | Status | Used in | Source |", "|---|---|---|---|"]
    used = {}
    for sid, *_rest in D.CHAPTERS:
        for c in _rest[2]:
            used.setdefault(c, []).append(sid)
    for c in D.CLAIMS:
        L.append(f"| `{c['id']}` | {c['status']} | {', '.join(used.get(c['id'], ['(graphic only)']))} | "
                 f"{', '.join(sorted({e['source'] for e in c['evidence']}))} |")
    L.append("")
    for c in D.CLAIMS:
        L += [f"### `{c['id']}` ({c['status']})", "", c["text"], ""]
        for e in c["evidence"]:
            q = f"> \"{e['quote']}\"" if e["quote"] else "> (no quotation: see locator)"
            L += [q, f"> *{srcs[e['source']]['citation']}* · {e['locator']}", ""]
        if c.get("caveat"):
            L += [f"**Caveat:** {c['caveat']}", ""]
        L += [f"*Checked by:* {c['verified_by']}", ""]
    L += ["## Limitations, conflicting findings and counterarguments (as handled on screen)", "",
          "1. **Design of the 2013 study** (s03·2–4): cross-sectional comparison of predictions with other people's "
          "recollections; memory may exaggerate past change. Narrated explicitly.",
          "2. **Life-satisfaction challenge** (s03·5–6): a study that surveyed the same people three times questioned the "
          "illusion for life satisfaction; the original authors replied; narrated as unresolved, and partly a question "
          "of measurement (the 2013 study counted the amount of change in any direction, not its direction).",
          "3. **Generality** (s03·8–9): present in children but not for judgements of others; varies by culture.",
          "4. **Average vs individual** (s04·5–6): mean-level change is an average; rank-order is addressed separately.",
          "5. **Plateau** (s04·10): consistency levels off around .74, so 'we set' is half true.",
          "6. **Scottish study** (s05·12–15): attrition (174 of 1,208), different raters at 14 and 77, and the "
          "authors' own hedged conclusion; the film refuses the 'complete strangers' headline.",
          "7. **Neuroimaging** (s06·3): described as individual differences predicting a later choice, not as proof "
          "that the brain 'sees a stranger'.",
          "8. **Close** (s07·1): 'more than you expect, though perhaps less dramatically than the boldest headlines suggest'.",
          "", "## Items for the reviewer to check before narration", "",
          "- All 17 claims are now `verified` with a verbatim supporting quote for every evidence item; the "
          "studio's own claim check (`claim_problems`) reports no problems.",
          "- `c-eohi-dispute`: the 2019–2020 exchange itself is paywalled; its titles and the 2013 method are "
          "verified, and the narration says only 'partly' about measurement.",
          "- `c-parfit`: Parfit's words come from verbatim quotations in two peer-reviewed articles, not the books.",
          "- The cold open's 'around 1950' is inferred (born 1936, rated at about 14).",
          "- Researcher names spoken aloud: Quoidbach, Gilbert, Wilson; Brent Roberts; Wendy DelVecchio; "
          "William James; Hal Ersner-Hershfield; Derek Parfit. Pronunciation check during narration review.",
          "", "## Source list", ""]
    for s in D.SOURCES:
        L.append(f"- **{s['id']}**: {s['citation']}" + (f" doi:{s['doi']}" if s.get("doi") else "") + f" <{s['url']}>")
    w("SOURCES_AND_VERIFICATION.md", "\n".join(L))

    # ------------------------------------------------------------------ STORYBOARD.md
    board = json.loads((P / "storyboard.json").read_text())
    L = ["# Cinematic storyboard: The Stranger You Will Become", "",
         f"{len(illus)} painted illustrations, 1 archival portrait (reused, already licensed), {len(D.GRAPHICS)} "
         f"animated graphics and type cards, 6 chapter cards. Estimated runtime {mmss(total)}.", "",
         "Times are estimates from word counts; the final edit plan (`cinematic.json`) cues every shot to a "
         "narration sentence or word, so it retimes itself once the real narration exists.", "",
         "## Rhythm check", "",
         f"- Visual changes: {len(items)} (illustrations, diagrams, the archival portrait, one callback); chapter cards and the title sit on their plates.",
         f"- Average interval: {sum(durs) / len(durs):.1f} s; median {sorted(durs)[len(durs) // 2]:.1f} s.",
         f"- Shorter than 6 s: {sum(d < 6 for d in durs)} (quick accents: match cuts, diagrams handing over to plates, the callback).",
         f"- 6 to 12 s: {sum(6 <= d <= 12 for d in durs)}.",
         f"- Longer than 12 s: {sum(d > 12 for d in durs)}; each is either an intentional hold listed below or "
         "carried by camera movement plus a timed label or caption within the shot.", "",
         "| Est. start | Item | What | Holds for | Why longer than 12 s |", "|---|---|---|---|---|"]
    why = {D.renum_text(k): v for k, v in {
                        "SY-06": "slow forward dolly into the fog under the softened line",
                        "SY-21": "pages pass between the two desks as the challenge and the reply are described",
                        "SY-27": "three labels land in turn on the spoken traits",
                        "SY-28": "slow push on the late-life painter, carrying 'still shifting in middle and old age'",
                        "SY-51": "slow pan along the thinning lanterns, matched to one long sentence",
                        "SY-13": "the signature beat: the 'Predicted change' label lands mid-shot",
                        "SY-14": "lateral truck across three figures, landing on 'young, middle-aged and older'",
                        "G-07": "animated build: each bar lands on its spoken number",
                        "SY-47": "chapter opener: card, then a slow parallax push toward the elder",
                        "SY-50": "push toward the doorway; the source caption lands mid-shot",
                        "SY-56b": "slow push into the room across one long sentence",
                        "SY-59": "intentional 10 s hold under the final philosophical line",
                        "SY-55": "chapter opener: card, then a slow crane up as the fog lifts",
                        "SY-60": "end card, then fade to black"}.items()}
    for (t, code, what, sid), d in zip(items, durs):
        L.append(f"| {mmss(t)} | {code} | {what} | {d:.0f} s | {why.get(code, '') if d > 12 else ''} |")
    L += D.renum_text(["", "## Signature moments", "",
          "- **Signature transition (the film's hinge):** SY-12 → SY-13, a hard match cut on the same hilltop: the "
          "long amber-lit road of the remembered past flips to the short slate road of the predicted future, on "
          "the word 'Others'. The colour flip does the work.",
          "- **Bookend:** SY-01 and SY-57 share an exact frame (the photograph in the hands), lamp-lit at night "
          "then in morning light; the film ends on the three ages walking the golden shore (SY-60).",
          "- **Match cuts:** SY-34 → SY-44 (the full 1947 hall, then the same hall almost empty), SY-41 → SY-42 → "
          "SY-43 (two portraits, frayed threads, the one golden thread), SY-53 → SY-54 (the desk of remembered "
          "letters, then the letter fading into fog), SY-30 → SY-31 (plaster figure, then the glowing crack).",
          "- **Intentional holds:** SY-04 (tenderness, 8 s), SY-09 (title, 10 s), SY-17 (end of chapter 1), "
          "SY-37 ('Then the records waited', silent 6 s), SY-46 (distant relative), SY-54 (8 s), SY-59 (10 s), "
          "SY-60 (end card).",
          "- **Parallax (2.5D):** SY-05 (mirror), SY-47 (concourse), SY-59 (pier); every plate carries a three-depth "
          "layer description so the edit can split foreground and background where ChatGPT separates them cleanly.",
          "", ]) + [ "## Animated graphics and typography (Remotion components already in the engine)", "",
          "| Id | Scene | Cue | Kind | Content |", "|---|---|---|---|---|"]
    for g in D.GRAPHICS:
        what = g.get("what") or json.dumps(g["diagram"], ensure_ascii=False)
        L.append(f"| {g['id']} | {g['scene']} | sentence {g['cue']['sentence']} | {g['kind']} | {what} |")
    L += ["", "Chapter cards use the `kicker` style over the chapter plate (SY-10, 18, 25, 33, 47, 55): "
          + "; ".join(D.CHAPTER_CARDS.values()) + ".", "",
          "## Sound design", "", D.SOUND["bed"], ""]
    L += [f"- **{c['at']}:** {c['what']}" for c in D.SOUND["cues"]]
    L += ["", D.SOUND["note"], "",
          "## Remotion implementation notes (existing engine, no new frameworks)", "",
          "- Shot kinds: `plate` for every illustration, `diagram` (dots, bars) for G-04/06/07/10/11, the existing "
          "archival plate path with `grade: sepia` for the James portrait.",
          "- Transitions used: `filmDissolve` (between ideas), `cut` (match cuts, signature flip), `zoomThrough` "
          "(SY-01 into the photograph, into the title), `maskWipe` (plate to diagram), `fade` (chapter cards).",
          "- Camera: every plate moves (push-in, pull-out, lateral drift, crane emulated by y keyframes); the opening "
          "plate SY-01 uses the channel's pull-out reveal (1.35 → 1.03) per the hook rule.",
          "- Typography: `title`, `kicker`, `label`, `quote`, `source`, `caption` styles; every named study gets a "
          "`source` caption.",
          "- 9:16: `vfocus` per shot on the subject; the compositions keep the main subject near the centre third.",
          "- Music: `music.resolve` on s07·13 and `music.swell` after the last word, as in the previous film.", "",
          "## Shot-by-shot detail", ""]
    sh = {s["code"]: s for s in D.SHOTS}
    for ch in board["chapters"]:
        L += [f"### {ch['chapter']}: {ch['title']} ({ch['scene']})", ""]
        for it in ch["items"]:
            sent = ch["sentences"][it["cue"]["sentence"]]
            head = f"**{it['code']}** · cue `[{ch['scene']}·{it['cue']['sentence']}]` +{it['cue'].get('offset', 0)} s · " \
                   f"≈{mmss(tl[(ch['scene'], it['cue']['sentence'])] + it['cue'].get('offset', 0))}"
            L.append(f"- {head}  ")
            L.append(f"  *on:* \"{sent[:90]}{'…' if len(sent) > 90 else ''}\"  ")
            if it["type"] == "illustration":
                s = sh[it["code"]]
                L.append(f"  *Picture:* {s['purpose']}. {s['scene_prompt']}  ")
                L.append(f"  *Camera:* {it['camera']} · *In:* {it['transition_in']} · *Out:* {it['transition_out']}  ")
                for k in ("match_cut", "hold", "text_space"):
                    if it.get(k):
                        L.append(f"  *{k.replace('_', ' ').capitalize()}:* {it[k]}  ")
                if it.get("parallax"):
                    L.append(f"  *Parallax:* {it['parallax']['layer']} layer at depth {it['parallax']['depth']}  ")
            else:
                L.append(f"  *{it['type']}:* {it.get('what') or json.dumps(it.get('diagram'), ensure_ascii=False)}  ")
        L.append("")
    w("STORYBOARD.md", "\n".join(L))

    # ------------------------------------------------------------------ VISUAL_IDENTITY.md
    I = D.IDENT
    L = ["# Visual identity: " + I["name"], "", I["logline"], "", "## Style", "", I["style"], "",
         "## Palette", "", "| Name | Hex | Use |", "|---|---|---|"]
    L += [f"| {p['name']} | `{p['hex']}` | {p['use']} |" for p in I["palette"]]
    L += ["", "## Characters (one person across a lifetime; the scarf is the continuity)", ""]
    L += [f"- {v}" for v in I["characters"].values()]
    L += ["", "## Motifs", ""] + [f"- {m}" for m in I["motifs"]]
    L += ["", "## Rules in every prompt", ""] + [f"- {r}" for r in I["rules"]]
    L += ["", "## Colour script", "",
          "| Chapter | Dominant light | Emotional temperature |", "|---|---|---|",
          "| Cold open | lamp amber → dusk slate → fog | intimacy, then unease |",
          "| 1 End of history | gold past vs slate future | discovery |",
          "| 2 Trick of memory | darkroom amber, cool dusk | doubt |",
          "| 3 What changes | golden-hour nature, plaster white | steady evidence |",
          "| 4 Sixty-three years | northern classroom light, archive slate, one golden thread | suspense, then quiet revelation |",
          "| 5 Future self | fog, clinical slate, lanterns | strangeness |",
          "| 6 Room for a stranger | dawn, morning, golden shore | release |",
          "", "Consistent with docs/CHANNEL_STYLE_GUIDE.md §2–§3 (palette, matte-painting style, faces never shown, "
          "the CHILD and ADULT reference pair)."]
    w("VISUAL_IDENTITY.md", "\n".join(L))

    # ------------------------------------------------------------------ IMAGE_PRODUCTION_PLAN.md
    batches = {}
    for s in D.SHOTS:
        batches.setdefault(s["batch"], []).append(s)
    L = ["# Image production plan", "",
         f"**{len(illus)} illustrations + 3 thumbnails = {len(D.SHOTS)} images**, generated by ChatGPT in "
         f"{len(batches)} batches of up to 10, from one brief.", "",
         "The full prompts are in `IMAGE_PRODUCTION_BRIEF.md` (this folder), generated from "
         "`image_manifest.json` (this folder, machine-readable: code, file, scene, cue, batch, prompt, "
         "composition, camera, lighting, depth layers, camera move, transitions, text space, parallax, match cuts).", "",
         "**Do not start until the script is approved:** a changed script changes the shot list.", "",
         "## How (owner, about 2–3 hours of mostly waiting)", "",
         "1. Open one new ChatGPT conversation and paste the whole of IMAGE_PRODUCTION_BRIEF.md.",
         "2. ChatGPT generates BATCH 1 (10 images) one at a time. Download them.",
         f"3. Reply **next batch**. Repeat to BATCH {len(batches)} (the thumbnails).",
         "4. Zip all downloads (one ZIP, or one per batch) and send them. No renaming needed: the importer "
         "matches the shot code or the download order and builds a contact sheet for QC.",
         "5. If ChatGPT's usage limit interrupts a batch, continue in the same conversation later with "
         "**continue BATCH n from SY-xx**.", "",
         "## Batches", "", "| Batch | Codes | Chapters | Contents |", "|---|---|---|---|"]
    for b, ss in sorted(batches.items()):
        L.append(f"| {b} | {ss[0]['code']}–{ss[-1]['code']} | {', '.join(sorted({s['scene'] for s in ss}))} | "
                 + "; ".join(s["purpose"] for s in ss) + " |")
    L += ["", "## Not generated by ChatGPT", "",
          "- **William James portrait** (s04): the authentic 1880 Notman photograph (public domain), already licensed "
          "in the studio from the previous film; no new acquisition.",
          "- **Diagrams, counters, chapter cards, title, captions:** rendered by the Remotion engine.",
          "- No other archival imagery: the Scottish study is shown only through clearly fictional painted "
          "reconstructions (no real participants, school names or records).", "",
          "## Files", "", "| Code | File | Scene | Cue | Batch |", "|---|---|---|---|---|"]
    L += [f"| {s['code']} | `{s['file']}` | {s['scene']} | {s['cue']['sentence']} | {s['batch']} |" for s in D.SHOTS]
    w("IMAGE_PRODUCTION_PLAN.md", "\n".join(L))

    # ------------------------------------------------------------------ TITLES_THUMBNAILS.md
    w("TITLES_THUMBNAILS.md", """# Titles and thumbnails

**Selected by the owner: package A, "The Stranger You Will Become"** (B and C are kept as test
alternatives). Thumbnail SY-T1 is the primary; SY-T2 is the second option for YouTube's free "Test & compare".

Three packages; each title is accurate to the evidence (no "you will become a different person"). Thumbnail
text is 2–5 words in the reserved dark space, clear of figures (style guide §12).

## A (selected): The Stranger You Will Become

- **Title:** The Stranger You Will Become
- **Alt title for testing:** Why You Can't Imagine Who You'll Be in 10 Years
- **Thumbnail:** SY-T1, the mirror. THE ADULT from behind; in the fogged glass, the older silhouette with the
  same mustard scarf.
- **Text:** `WHO IS THAT?` in Inter Display Bold, parchment, upper left.
- **Why:** the film's own phrase, an identity hook with a visual mystery; matches the channel's quiet,
  premium tone. It is also the strongest search-neutral brand title.

## B: The 63-year study

- **Title:** They Found Their Teenage Selves 63 Years Later
- **Thumbnail:** SY-T2, two framed portraits (the 1950 pupil, the older self) joined by one golden thread.
- **Text:** `14 → 77` very large, amber.
- **Why:** the most concrete, curiosity-driven hook; the number pair is legible at phone size. The film must pay
  it off honestly (it does: low stability, one surviving thread).

## C: The illusion

- **Title:** The End of History Illusion: Why You Think You're Done Changing
- **Thumbnail:** SY-T3, hands holding an old photograph dissolving into amber particles.
- **Text:** `YOU'RE NOT DONE`
- **Why:** captures search demand for the named effect ("end of history illusion"), which competitors
  already rank for; good as a second-wave title if A underperforms.

## Testing plan

Launch with A. If click-through is below the channel's average after 48 hours, swap to B's thumbnail
first (keeping title A), then title B. YouTube's built-in "Test & compare" for thumbnails is free.
""")

    # ------------------------------------------------------------------ SHORTS.md
    def span(sid, a, b):
        sents = next(c[4] for c in D.CHAPTERS if c[0] == sid)
        txt = " ".join(sents[a:b + 1])
        return txt, len(txt.split()) / WPM * 60
    shorts = [
        ("1 · You think you're done changing", "s02", 1, 7, "Most of us think we're done changing. Are we?",
         "SY-11 → SY-12 → SY-13 (signature flip) → SY-14 → SY-15 (name card)", "Ends on the name of the illusion; end card: 'Full film on the channel'."),
        ("2 · Found 63 years later", "s05", 3, 10, "In 1950 a teacher rated them at 14. In 2012 scientists found them.",
         "SY-35 → SY-36 → SY-37 (hold) → SY-38 → G-11 (174 dots) → SY-40 → SY-39 → SY-41 → SY-42 → SY-43", "Ends on the golden thread; the attrition caveat is in the pinned comment and on screen as a caption: '174 of 1,208 took part'."),
        ("3 · Set like plaster?", "s04", 7, 13, "A famous psychologist said your character sets by 30. Was he right?",
         "G-06 (152 dots) → SY-29a → G-07 (bars) → SY-29b → James portrait → SY-30 → SY-31 → SY-32", "Bars diagram in its vertical layout; ends on 'more room for change'."),
        ("4 · Meet your future self", "s06", 2, 6, "Why future-you can feel like someone else.",
         "SY-48 → SY-48b → SY-49 → SY-50", "Hook text softened from the narration's careful wording; the caption must say 'in some people' and cite both studies."),
    ]
    L = ["# Four Shorts (9:16, each rendered as its own composition)", "",
         "**Production method (owner's direction):** no full-length vertical documentary is rendered. Each Short is "
         "its own small studio project (`the-stranger-you-will-become-short1` … `short4`) whose script holds only "
         "its span of sentences, and whose 9:16 edit plan reuses the main film's plates, graphics and typography "
         "for that span. Each renders with the existing, unchanged engine (`remotion-render --vertical`) and "
         "passes `qc --shorts` on its own. Target 45–60 s each.", "",
         "- **Narration:** each Short's span is narrated by the same Pluto voice for its own project "
         "(about 1,000 characters, a few cents of free credit each), only after the owner authorises narration.",
         "- **Approvals:** each Short project has its own gates; the owner can approve all four in one message.",
         f"- **Machine time:** about {4 * 55 * 7.7 / 60:.0f} min for all four, against about {total * 7.7 / 60:.0f} "
         "min for a full vertical master.", ""]
    for name, sid, a, b, hook, shots_, note in D.renum_text([list(x) for x in shorts]):
        txt, sec = span(sid, a, b)
        L += [f"## {name}", "", f"- **Span:** `[{sid}·{a}]` to `[{sid}·{b}]` ≈ {sec:.0f} s of narration",
              f"- **On-screen hook (first 2 s):** {hook}", f"- **Shots:** {shots_}", f"- **Notes:** {note}", "",
              f"> {txt}", ""]
    w("SHORTS.md", "\n".join(L))

    # ------------------------------------------------------------------ RESOURCES.md
    narr_cost = chars / 1000 * 0.030
    w("RESOURCES.md", f"""# Estimated production resources

All within the zero-additional-spending rule: existing ChatGPT subscription, the free Deepgram credit, the
free Remotion individual licence, and local CPU.

| Item | Estimate | Spend |
|---|---|---|
| Illustrations | {len(illus)} plates + 3 thumbnails in {NB} ChatGPT batches; owner time about 2–3 h (mostly waiting), possibly spread over 2 days if ChatGPT's image limits apply | existing subscription |
| Image QC, retouch notes, placement | about 1–2 h machine time; contact sheet for owner review | none |
| Narration | {chars:,} characters ≈ ${narr_cost:.2f} of the free Deepgram credit at $0.030 per 1k characters; one regeneration of a few sentences adds cents | free credit (only after script approval) |
| Edit plan (`cinematic.json`) | about {len(items)} visual events cued to sentences and words; built from this storyboard | none |
| Stills check (16:9 and 9:16) | about 15 min | none |
| Final render 16:9 | about {total * 7.7 / 60:.0f} min CPU (measured 7.7× real time on the previous film) | none |
| Shorts: four individual 9:16 compositions | about {4 * 55 * 7.7 / 60:.0f} min CPU in total (no full vertical master) | a few cents of free credit for their narration, after authorisation |
| QC, reports, upload pack | about 20 min | none |
| Archival | 1 image, reused (William James, PD, already licensed) | none |
| Music | owned pad already in the project | none |

## Approval gates (the owner's, never recorded on the owner's behalf)

1. **Script** and **sources**: this package (after ChatGPT's independent review).
2. **Assets**: after the images are imported and the contact sheet is reviewed.
3. **Narration**: after Pluto narration and a review copy.
4. **Final**: after QC of the film and the Shorts.

## Risks

- Image consistency across {len(illus)} plates (the scarf and the elder): mitigated by the character sheet in every
  prompt, batches of 10 in one conversation, and retouch or regenerate notes for outliers.
- Runtime: {mmss(total)} estimated; if the real narration runs short of 10 minutes, the holds and chapter
  cards stretch first (no padding of the script).
- Scientific nuance: all claims verified; the two notes in SOURCES_AND_VERIFICATION.md say where wording rests on quotations rather than full texts.
""")

    # ------------------------------------------------------------------ README.md
    w("README.md", f"""# Documentary 01 review package: The Stranger You Will Become

Concept c01 (editorial ranking 8.60). Status: **revision 2.1, script and sources awaiting the owner's explicit approval.**
No narration has been generated and no gate has been approved. Title package A is selected.

## Revision 2 (after ChatGPT's independent review of b922bf6)

1. **Opening softened** (s01·8): "Research suggests that this guess may be less reliable than it feels, though,
   as we will see, the evidence is more complicated than it first appears."
2. **Life-satisfaction dispute** (s03·5–6): now says the argument is unresolved "partly because it turns on how
   change is measured: the 2013 study counted how much people changed, in any direction, not which way their
   lives were heading."
3. **Future-self experiments** (s06·5–6): "four studies … through immersive virtual reality and interactive
   decision aids", matching the abstract word for word.
4. **Secondary claims resolved:** the 2013 design, the dispute and Parfit are all now `verified` with verbatim
   quotes (new sources: Foad et al. 2021, O'Brien 2026, the 2020 comment and reply, and Parfit's own words as
   quoted in Heilmann 2017 and Wagner & Northoff 2014). The studio's claim check reports no problems.
5. **Chapter 3 rewritten in plain language:** traits named in everyday words (technical terms on screen), the
   correlation explained as a 0-to-1 "keeping your place" score, and a new plate (runners keeping or losing
   their place in a race) before the chart.
6. **Shorts:** four individual 9:16 compositions, no full vertical render (see SHORTS.md).
7. **Storyboard re-synchronised:** Chapter 3 cues moved, plates added ({len(illus)} plates + 3 thumbnails).

## Revision 2.1 (owner's wording corrections; nothing else changed)

- s04·3: personality change is described as an average ("The averages show people growing more self-assured…"),
  not as something most individuals experience.
- s04·8 and the chart note: a score of zero is "no consistent relationship between earlier and later rankings".

| File | What |
|---|---|
| `SCRIPT.md` | full narration ({words} words, est. {mmss(total)}), chapter structure, sentence cue numbers |
| `SOURCES_AND_VERIFICATION.md` | {len(D.CLAIMS)} claims, verbatim evidence, status, limitations, items to check |
| `STORYBOARD.md` | shot-by-shot plan with estimated times, transitions, match cuts, parallax, graphics, sound |
| `VISUAL_IDENTITY.md` | style, palette, characters, motifs, colour script |
| `IMAGE_PRODUCTION_PLAN.md` | {len(D.SHOTS)} images in {NB} batches, filenames, how to generate |
| `IMAGE_PRODUCTION_BRIEF.md` | the ChatGPT brief with every prompt (paste after approval) |
| `image_manifest.json` | machine-readable manifest used by the importer |
| `TITLES_THUMBNAILS.md` | three title and thumbnail packages |
| `SHORTS.md` | four Shorts, each its own composition |
| `BATCH_01_PROMPTS.md` | the first 10 ChatGPT image prompts, ready to paste |
| `RESOURCES.md` | time, credit and machine estimates; gates; risks |
| `script.json`, `sources.json`, `storyboard.json` | the project files the pipeline uses |

## Executive summary

- **Hook:** the viewer's own photograph from ten years ago, then the 1950 Scottish ledgers as a promised mystery.
- **Spine:** end-of-history illusion (2013) → its critics → 152 + 92 longitudinal studies → the 63-year
  Scottish follow-up → why the future self feels like someone else → a philosophical close.
- **Honesty:** the film states the 2013 design limit, the unresolved dispute, the attrition and rater problems,
  and refuses the "complete strangers" headline: "Not a stranger, then, but something like a distant relative."
- **Look:** amber past, slate fog future; one person across four ages tied by the mustard scarf; {len(illus)} painted plates.

## Decisions for the owner

1. Approve the script and sources (revision 2.1).
2. Start image BATCH 1 in ChatGPT with `BATCH_01_PROMPTS.md` (its shots are in the cold open, which this
   revision changed only in wording, not in pictures).
""")

    brief = (P / "IMAGE_PRODUCTION_BRIEF.md").read_text(encoding="utf-8")
    b1 = brief[brief.index("## BATCH 1 of"):brief.index("## BATCH 2 of")].rstrip()
    b1_codes = [s["code"] for s in D.SHOTS if s["batch"] == 1]
    w("BATCH_01_PROMPTS.md", f"""# BATCH 1 of {NB}: ChatGPT image prompts ({b1_codes[0]} to {b1_codes[-1]})

The Stranger You Will Become · cold open and the Chapter 1 plate. Each prompt below is complete on its own
(style, palette, character sheet and rules are repeated inside it).

**How:** open one new ChatGPT conversation (keep using the same one for later batches) and send:

> Please generate the following {len(b1_codes)} images one at a time, in order, following each prompt exactly.
> Do not add any text to the images. After each image, continue with the next one without waiting for me.

Then paste everything below the line. Download the {len(b1_codes)} images and zip them; no renaming needed.
If one comes out wrong, reply **redo SY-0n**. Check each image for: no faces, no readable text, the mustard
scarf on the right character, and nothing important in the top or bottom 80 px.

---

{b1}
""")
    for f in ("script.json", "sources.json", "storyboard.json", "image_manifest.json", "IMAGE_PRODUCTION_BRIEF.md"):
        shutil.copy2(P / f, OUT / f)
    from studio.project import Project, claim_problems
    probs = claim_problems(Project(P.name), json.loads((P / "script.json").read_text()))
    print("claim problems:", probs or "none")
    sums = []
    for f in sorted(OUT.iterdir()):
        if f.name != "SHA256SUMS":
            sums.append(f"{hashlib.sha256(f.read_bytes()).hexdigest()}  {f.name}")
    (OUT / "SHA256SUMS").write_text("\n".join(sums) + "\n")
    print(f"{words} words, est {mmss(total)}, {len(items)} visual events, "
          f"median {sorted(durs)[len(durs) // 2]:.1f}s, >12s: {sum(d > 12 for d in durs)}, <6s: {sum(d < 6 for d in durs)}")


if __name__ == "__main__":
    main()
