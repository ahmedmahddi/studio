# Cinematic storyboard: Why Life Feels Shorter as You Get Older

Revised for the Remotion backend and ChatGPT illustration plates (M3). The narration and claims
are unchanged from the M2.1 script still awaiting approval. Only the pictures, motion and editing
change.

- **Times** come from the current preview voice. Every shot is anchored to a narration sentence
  (`cinematic.json`), so the cut re-times itself to the natural voice.
- **Shot codes** WL-xx are the images in `IMAGE_PRODUCTION_BRIEF.md`.

## Directing idea: "Lantern of Memory"

Time is measured by the memories we keep.

- **Colour carries the argument:**
  - *Lantern amber* means a new experience, a memory that lasts.
  - *Routine slate* means repetition, years that fold away.
- **One recurring person** links the film, always seen from behind: a child in a yellow sun hat
  becomes an adult in a mustard scarf. The yellow sits in the same place in the frame, so the age
  change is a single match cut.
- **The film is a bookend:** it opens and closes on the same golden shoreline. The camera pushes
  in at the start and pulls back at the end.

**Pacing rules:**
- One idea per shot.
- Motion is slow, except at three deliberate accents (title, "rushed", closing title).
- Diagrams appear on the words that need them.
- No transition is used twice in a row.
- Text appears only for names, numbers, quotes and the title.

## Shot list

| # | Time (s) | Shot (code) | What we see | Camera / motion | In | Sync point |
|---|---|---|---|---|---|---|
| 1 | 0.0–3.0 | Endless summer (WL-01 + WL-02 layer) | Child at a golden shoreline, from behind | 2.5D push-in: the child layer moves 2.4× faster than the sea; dust motes and a warm light leak | fade from black | "A childhood summer could feel endless." |
| 2 | 3.0–4.9 | Years vanish (WL-03) | The adult, still, on a platform; commuters and calendar pages streak past | Near-static drift, cool grade | **match cut** on the yellow hat/scarf | "Now whole years seem to vanish." |
| 3 | 4.9–8.8 | Title (WL-04) | Pocket watch in sand, hands blurred | Zoom-through arrival with speed blur; title rises out of a mask | **zoom-through** | Title lands with a light hit on "time speeds up as we age" (6.5 s) |
| 4 | 8.8–14.0 | Janet's study, 1877 (WL-05 + WL-06 layer) | Lamp-lit desk, notebook with a circle drawn in slices | Lateral truck; candle and chair foreground pass 3× faster | **film dissolve** | Label "Paul Janet, 1877" |
| 5 | 14.0–19.3 | Ribbon of years (animated) | A life drawn as 10 cells, then 50; the first year glows amber | Cells spring in; the ribbon re-divides on "fifty" | **mask wipe** (the notebook circle hands over to the diagram) | "At ten…" → 10 cells; "At fifty…" → 50 cells |
| 6 | 19.3–31.6 | 1,865 adults (WL-07 + dot chart) | Field of lantern lights; one dot per participant appears with a counter | Very slow rise; dots reveal in a shuffled order | **film dissolve** | Count runs as "1,865 adults" is spoken; result label at "except when…" |
| 7 | 31.6–33.3 | Rushed (WL-08) | The adult hurrying through a blurred crowd | Whip-in with motion, settles | **slide** (whip) on "rushed" | Hit on "Feeling busy and rushed." |
| 7b | 33.3–36.0 | What predicted it (WL-08 defocused + bars) | Age 4% vs feeling rushed 10% | Bars grow; the rushed bar is amber | fade | Holds through the scene end |
| 8 | 36.0–39.9 | William James (archival 1880 portrait) | Authentic photograph, sepia | Slow push towards the eyes | **film dissolve** | Label "William James, 1890" |
| 9 | 39.9–45.5 | Hollow years (WL-09) | Tower of grey calendar pages collapsing inward | Slow push; drifting pages in front | **mask wipe** | The quote reveals word by word on "grow hollow and collapse" |
| 10 | 45.5–49.9 | Routine (WL-10) | Endless identical grey desks; the adult among them | Locked off, almost no motion: routine | **match cut**: grey pages become grey desks | "Routine tasks are remembered as shorter" |
| 11 | 49.9–54.4 | Novelty (WL-11) | The adult enters a lantern-lit harbour town at dusk | Forward dolly, lantern bokeh, warm leak | **mask wipe** (warm sweeps away grey) | "…a holiday that flies by feels long in hindsight" |
| 12 | 54.4–60.0 | Fewer images (WL-12) | A gallery corridor whose frames thin out into mist | Slow push down the corridor | **film dissolve** | Source line "Bejan (2019): a proposal, not a proven fact" |
| 13 | 60.0–66.6 | Return to the shore (WL-13 + WL-14 layer) | The adult where the child stood, holding the old sun hat; amber lights rise | 2.5D pull-back (the mirror of shot 1) | **zoom-through** out of the corridor | Closing title "Fill your years with firsts" (61.5 s), music fades to black |

## Sound

- The existing in-house music bed ducks under the voice. The mix is loudness-normalised to −14 LUFS.
- The three accent "hits" (title, "rushed", closing title) are marked in `cinematic.json`. A short
  exposure lift is synced to each.
- Cue sounds (a soft whoosh on the zoom-throughs, a page flutter on shot 9) can be added from a
  CC0 library. That is not done yet: see `docs/REMOTION.md`, "Next".

## Image QC notes and how each was handled (images imported 2026-12-14)

| Note (README_ASSET_NOTES.md) | Handling |
|---|---|
| WL-03 is 1672x941, warmer than specified, no flying calendar pages | Cover-fit to 16:9 (it already is about 16:9). A cool slate colour wash (`tint`, 0.22) keeps the mustard scarf readable. Procedural tumbling calendar pages (`atmosphere.pages`) fly through the train streak, soft and motion-blurred, and dissolve before they reach the adult |
| WL-02 is a small figure | It is in the intended place (38% from the left, feet on the lower-third line). It is scaled 1.1x about the feet and set slightly lower on the wet sand, with a soft contact shadow and a slow walking drift |
| WL-14 is much larger, feet lower than intended | Scaled 0.56x about the feet and moved to the child's mark (38% from the left), so the closing shot rhymes with the opening. The closing title is raised to clear the head |
| WL-06 and WL-14 have soft glow around the subjects | Kept: it reads as candle and sunset bloom over the warm plates |
| WL-05 shows an Eiffel-Tower-like landmark (wrong for 1877) | Removed with a documented, reproducible retouch in `image_manifest.json` (`retouch`: mirrored clone of the neighbouring rain-on-glass and rooftops). It is re-applied on every import and recorded in the image's provenance file |

## What still needs a decision or an input

- **Approvals:** script, sources and assets. The narrator is chosen: C, Aura-2 Pluto. Natural narration and the final render wait for these approvals.
