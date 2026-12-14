# Milestone 2.1 review package: "Why Life Feels Shorter as You Get Older"

Prepared 2026-12-14 for the owner (executive producer) and for an independent review.
**No approval gate has been recorded.** Every gate (script, sources, assets, narration, final)
is still open and waits for the owner's explicit decision.

## What to review, in order

| # | File | What it is |
|---|---|---|
| 1 | this file | Summary of changes and the decisions needed |
| 2 | `why-life-feels-shorter_preview.mp4` | 66.6 s watermarked preview with the robotic **placeholder** voice (Flite). Pictures, timing, text and music are final candidates; the voice is not. |
| 3 | `storyboard.md` + `storyboard/` | One frame per scene with timing, narration, claims, visual direction and the licence of each picture |
| 4 | `narration-samples/` | The same passage read by three candidate narrators |
| 5 | `research_report.md` | Every claim, the scenes that use it, and quoted evidence with sources |
| 6 | `licensing_report.md/.json` | Every asset: source, licence, documented rights basis, SHA-256, credits block |
| 7 | `credits.txt`, `production_report.md`, `qc_preview.json` | Credit spend, machine time, automated checks |
| 8 | `project/` | The exact `script.json`, `sources.json`, `assets.json` the preview was built from |
| - | `SHA256SUMS` | Checksums of every file in this folder |

## 1. Licensing: concerns resolved

**Policy change (code: `studio/licensing.py`).** "Public domain" is now accepted only with a
documented *rights basis*:

- created more than 120 years ago (1905 or earlier), or
- the author died more than 70 years ago (Commons PD-old tag), or
- the work of a US federal agency (NASA).

The Library of Congress label "No known restrictions on publication" is **no longer accepted on
its own**: it says LoC knows of no restriction, not that none exists. Commons files tagged
public domain in the US only are rejected. On top of the licence check, pictures with
identifiable modern people (personality rights) or visible modern trademarks are excluded.
Stereograph cards are rejected as unusable.

**Assets replaced or removed:**

| Scene | Before (M2) | Concern | Now |
|---|---|---|---|
| s1 | LoC photo, c1919–20 | under 120 years; only "no known restrictions" | LoC *Children's bathing beach, Lincoln Park, Chicago*, 1905 |
| s3 | LoC street crowd, 1915 | under 120 years; modern crowd photos considered instead were rejected (identifiable people, trademarks) | Procedural chart: 1,865 dots, one per survey participant (owned) |
| s6 | LoC Bain News photo, undated | no date, no basis | Plain graphic panel (owned) + LoC beach postcard, 1905 |

**Assets kept**, each now with a recorded basis: William James portrait by Notman, 1880
(Commons, PD-old, photographer died 1891); NASA *Earth Views* clip (US federal work, no
third-party credit, no NASA insignia shown); LoC beach postcard 1905; in-house music bed.

**Honest notes for the reviewer:**

- The s1 photo is LoC's 1024-px service JPEG, scaled up for 1080p, so it is slightly soft. The
  code now prefers LoC's TIFF masters, but LoC's API was rate-limiting this environment
  (HTTP 429) during the session. The full-resolution master will be fetched automatically
  before final rendering if LoC allows it; the licence is the same.
- For the same reason, the 1905 postcard's rights basis was derived from the LoC item record
  saved when the file was first downloaded (`assets/provenance/s6_layer1.json`, date "1905."),
  not from a fresh request. The file's SHA-256 was re-verified.
- The planned s6 picture (a 1902 typing room, LoC) could not be fetched for the same reason, so
  s6 uses a plain graphic panel for "routine" instead. It can be restored later if wanted.

## 2. Credit safeguards (code: `studio/credits.py`)

- Every Deepgram/Cloudflare request is estimated and checked **before** it is sent.
- Caps:
  - never touch the last $20 of the $200 free credit;
  - $2 per video project;
  - $5 per day;
  - 2,000 characters per request.
- A request over a cap is refused and the job **fails without retrying** (exit code 4).
- If Deepgram answers 402 (credit exhausted) or 401/403, the provider is halted until the owner
  clears it. Nothing can drain the credit in a retry loop.
- No payment method is on file, so nothing can be billed in any case.
- Spend so far: **$0.0341** of $200 free credit (see `credits.txt`); cash spent: **$0.00**.
- A full production narration of this script (839 characters plus word alignment) is estimated at
  about **$0.03**.

## 3. Script, hook and visual direction

**Hook.** M2 opened on an abstract statement ("Ask almost anyone…") followed straight away by a
citation. M2.1 opens cold on a felt memory: *"A childhood summer could feel endless. Now whole
years seem to vanish."* over a 1905 beach full of children, with the title held back until
the line lands (5 s).

**Story shape.** Promise (s1) → the classic answer, Janet 1877 (s2) → the twist: big data says
age barely matters (s3) → what does matter: feeling rushed (s4) → memory, William James (s5)
→ experimental evidence: routine vs novelty (s6) → a speculative physics idea clearly labelled
as such, and a practical takeaway, *"fill your years with firsts"* (s7).

**Tightened narration**: 149 words, about 66 s. Every sentence maps to a verified claim.

| Scene | Narration | Claims |
|---|---|---|
| s1 | A childhood summer could feel endless. Now whole years seem to vanish. Ask almost anyone: time speeds up as we age. | c-common |
| s2 | In 1877, the philosopher Paul Janet offered a simple answer. At ten, a year is a tenth of your life. At fifty, just a fiftieth. | c-janet |
| s3 | But when researchers asked 1,865 adults, age barely changed how fast time felt, except when they looked back over the last decade. | c-surveys |
| s4 | So what did predict it? Feeling busy and rushed. | c-pressure |
| s5 | Memory may explain the rest. In 1890, William James wrote that routine makes the years "grow hollow and collapse" when we look back. | c-james |
| s6 | Experiments agree: routine tasks are remembered as shorter than varied ones, and a holiday that flies by feels long in hindsight. | c-routine |
| s7 | One physicist even proposes that ageing minds take in fewer new images each day. Either way: fill your years with firsts, and they may stretch out behind you. | c-bejan, c-routine |

Each scene's visual direction is in `storyboard.md` and in `project/script.json` (`direction`).

## 4. Narrator samples (`narration-samples/`)

All three read the same passage (scenes s1, s2, s5; 369 characters) with Deepgram Aura-2, the
production engine. Cost: about $0.011 each.

| Option | Voice | Character | Sample length |
|---|---|---|---|
| **A** | `aura-2-draco-en` | British male, warm baritone, storytelling | 31.9 s (slowest, most deliberate) |
| **B** | `aura-2-athena-en` | American female, mature and calm, storytelling | 26.2 s |
| **C** | `aura-2-pluto-en` | American male, calm baritone, storytelling | 26.0 s |

The samples were recorded before a small wording edit in s5 ("in hindsight" became "when we look
back"). This does not affect the choice of voice.

## 5. Research evidence

All seven claims are marked verified, with quoted evidence (`research_report.md`). The one
speculative idea (Bejan 2019) is labelled on screen: *"a proposal, not a proven fact"*.

## 6. Automated checks (`qc_preview.json`)

All technical, subtitle, licensing and evidence checks pass. Two checks fail **by design**
until the owner acts:

- **production (natural) voice:** the preview uses the placeholder voice;
- **upstream approvals:** the script, sources, assets and narration gates are not yet approved.

## 7. Decisions for the owner

Please reply in chat with your decisions, for example *"Narrator B. I approve the script,
sources and assets."* Agents never record approvals on their own.

1. **Narrator:** A (Draco), B (Athena) or C (Pluto). This becomes the channel's permanent voice.
2. **Script:** approve, or request changes.
3. **Sources and claims:** approve, or request changes.
4. **Assets and licensing:** approve, or request changes. Optionally, ask for the s6 typing-room
   photo to be restored once LoC is reachable.

After that, the automated run is:
- production narration with the chosen voice (about $0.03 of free credit);
- a full-resolution render;
- QC.

The narration and final cut then come back to you for the last two approvals.
