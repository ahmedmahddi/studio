# Channel style guide

This guide covers the visual identity and animation craft for every documentary on the channel.
It was established on "Why Life Feels Shorter as You Get Older", the reference film, under the identity
"Lantern of Memory". Treat it as the default: a new film inherits all of it and changes only what its
subject needs, such as a new pair of recurring characters or a new motif. Its own `image_manifest.json`
records that choice.

> Engine: Python orchestrates; Remotion 4.0.550 draws (pinned, no licence key, telemetry off); FFmpeg mixes the
> audio and is the fallback compositor. Every look below is a field in the edit plan (`cinematic.json`) or a
> component in `remotion/src`, never a one-off edit. See docs/REMOTION.md and docs/IMAGES.md.

---

## 1. Point of view

- **The emotional core.** Time and memory, told through one recurring person at two ages.
  New experiences glow warm amber; routine fades to cool slate. Every film needs this kind of human throughline,
  however abstract the science.
- **Calm, contemplative, premium.** Never hype. The sound of a museum at golden hour, not a trailer.
- **Honest before beautiful.** A visual must never claim more than the narration and its sources.
  The reference film dropped a bar chart for this reason; see §8.

## 2. Palette

| Name | Hex | Role |
|---|---|---|
| Lantern amber | `#E8A33D` | new experiences, lasting memories, the single accent (one amber idea per frame) |
| Ember | `#B5532E` | deep warm shadows, sunsets, calendar-page headers |
| Parchment | `#F2E6CF` | highlights, paper, all on-screen type |
| Routine slate | `#5B6B7A` | routine, repetition, fading time; colour washes over "cold" plates |
| Fog | `#A9B4BE` | haze, distance, secondary type (diagram titles) |
| Night ink | `#0E1116` | backgrounds, vignettes, diagram stage |

**Colour logic:**
- Warm, amber-lit shots mean memory or novelty. Cool, slate shots mean routine or rush.
- Monochrome (`grade: mono`) is the most extreme routine.
- The amber accent sits in the same frame position across a match cut (the child's hat becomes the adult's
  scarf).
- Grades available: `warm`, `cool`, `mono`, `sepia` (archival), `faded`. For plates that came out the wrong
  temperature, use `tint` (a colour wash with `mix-blend: color`, 0.2–0.4).

## 3. Illustration identity (ChatGPT plates)

- **Style:** a cinematic painted illustration, like a hand-painted film matte painting. Soft gouache and oil
  textures, fine visible brushwork, gentle grain, shallow depth of field, soft anamorphic highlights.
  Restrained realism: not cartoon, not anime, not photoreal.
- **Rules, in every prompt:**
  - no text, numbers, logos or watermarks;
  - no real or recognisable people, brands or copyrighted characters;
  - no named-artist styles;
  - **faces are never shown**: people appear from behind, in silhouette or very small.
- **Recurring characters:** defined once per film in the manifest, by colour-anchored costume. The reference
  pair is THE CHILD (yellow sun hat) and THE ADULT (charcoal coat, mustard scarf, `#E8A33D`).
- **Bookends:** the film opens and closes in the same place (the golden-hour shore). The closing shot puts
  the older self on the younger self's mark.
- **Framing for delivery:**
  - Images are 1536x1024. The 16:9 cut uses the central band, so nothing important goes in the top or
    bottom 80 px.
  - Keep the subject within the central third horizontally when possible; the 9:16 Shorts crop uses
    about 37 % of the width.
- **Cut-out layers:** PNGs with a transparent background, the same size as their plate, with the figure
  painted at its intended spot. If the size or position comes out wrong, fix it in the plan (`x`, `y`,
  `scale` about `origin`, all in image percentages); do not regenerate.
- **Accuracy:** check each plate for anachronisms and landmarks (the 1877 study came back with an
  Eiffel-Tower-like landmark). Fix it with a documented `retouch` in the manifest.

## 4. Typography

The typeface is Inter and Inter Display (SIL OFL, bundled). **Mobile first:** a 1080p frame shown on a phone
is about 20 % of its size, so nothing below 30 px.

| Style | 16:9 size / weight | Use |
|---|---|---|
| `title` | 120 px Display Bold, −1.5 tracking | film title, closing line; rises out of a mask, line by line (spring) |
| `quote` | 76 px Display Bold | a primary-source quotation, revealed word by word with a slight de-blur |
| `stat` | 88 px Display Bold, amber | one number |
| `label` | 46 px Bold, caps, 2.5 tracking, amber bar | names and dates ("PAUL JANET, 1877"), the finding of a graphic |
| `kicker` | 38 px Bold, caps, 7 tracking, amber | a line above a title |
| `source` | 32 px SemiBold, 92 % parchment, soft shadow | a citation on screen whenever a study is named |
| Subtitles | 58 px Bold (62 px in 9:16), white, three-layer shadow | burned in, also exported as `.srt` |

- **Placement:** labels go top-left (x 0.07–0.08, y 0.10–0.22). Titles and quotes are centred in the upper third.
  Nothing goes below y 0.76 in 16:9 (the subtitle zone) or below y 0.60 in 9:16 (captions plus the Shorts UI).
- **Two-beat captions:** when narration delivers a finding in two parts, reveal it as two labels on the
  matching words ("Age effect: very small", then "except for the last ten years").
- **Cue every text to a narration word** (`{"scene", "word": n}`), never to a time in seconds.

## 5. Camera grammar

Every plate moves. The camera is eased with a cubic-bezier (0.45, 0, 0.2, 1): a slow start and a long settle.

| Move | Typical keyframes | Meaning |
|---|---|---|
| Push-in | scale 1.0 → 1.08–1.15 over the shot | attention, a thought arriving |
| Pull-out reveal | scale 1.3–1.5 centred on the subject → 1.03 | scale, "endless"; **the hook** |
| Lateral drift | x ±0.8–1.5 % | calm passage of time |
| Whip | 1.12 / x 2 % → 1.06 in 1.2 s, then a slow settle | rush, interruption |
| Locked + slow push | 1.02 → 1.04 | routine, sameness |

- **Centring a point:** to start tight on a subject at frame position (px, py) in %, set
  x = (50 − px)·s and y = (50 − py)·s at scale s. The auto-cover guard keeps the edges hidden.
- **2.5D parallax:**
  - layers move by the camera move × `depth`: 0 is far, 1 is the plate, more than 1 is in front;
  - figures use 1.05–1.1 when the camera moves a lot, and up to 2.4 for slow moves;
  - dust motes sit at 1.4–3.0;
  - add `shadow` (0.3–0.4) to ground a cut-out figure, and `drift` for a walking figure (≈0.4 %/s).
- **Tall archival portraits:** set `focus` on the face, usually [0.5, 0.3]. Push gently toward the eyes, and
  crop the card margins with scale (in 9:16, about 1.3).

## 6. Transitions

| Kind | When |
|---|---|
| `cut` | match cuts and hard contrasts, such as child to adult on the same frame position |
| `filmDissolve` (0.6–0.8 s, bloom) | a change of era or idea, or moving into a memory |
| `zoomThrough` (0.8 s, speed blur) | into a title, or the final return; the camera "travels" |
| `maskWipe` (0.7 s, feathered) | into a diagram, from image to explanation |
| `slide` (0.35 s) | the rush beat; energy |
| `fade` | sparingly, for a soft beat inside the same idea |

**Protect the signature transition.** The cut from routine (mono office) to novelty (amber harbour) on the
narration's turn is the film's emotional hinge; the colour flip does the work. Plan one per film.

## 7. Atmosphere (`atmosphere` per shot)

| Element | Default | Notes |
|---|---|---|
| `grain` | 0.25–0.35 | changes every 2nd frame at soft-light; more than that makes files balloon |
| `vignette` | 0.7–0.9 | stronger on archival and night shots |
| `leak` | 0.6–0.8 | warm light leak; only on golden-hour and memory shots |
| `dust` | 8–36 motes | sparse inside, dense on the closing shore |
| `pages` | 16–22 | tumbling calendar pages for "years vanishing"; keep them clear of the subject |

## 8. Information graphics

- **One idea per graphic, shown rather than read:** the ribbon of years re-divides from 10 to 50 cells,
  and the dots count one per participant.
- **Never compare numbers that measure different things.** Example: 4 % of variance in how fast the last
  decade felt, against 10 % of variance in the felt speed of time generally. If the narration doesn't make
  the comparison, the screen doesn't either.
- **Keep diagrams short.** Hand over to a painted plate after about 5 s; let the plate and a two-beat label
  carry the finding. A counter fills on the spoken number (about 1.7 s), not before.
- **Every named study gets a `source` caption** (author, year, journal). Proposals are labelled as proposals
  ("a proposal, not a proven fact").

## 9. Pacing

- **Hook:**
  - the first word comes within 0.35 s (`lead_in`);
  - the music is present from the first frame (`fade_in` 0.25 s);
  - the first shot moves boldly (a pull-out reveal);
  - the visual contrast lands within 3 s (child to adult).
- No shot is static. Most last 2–6 s; diagrams last at most about 6 s; a held closing title runs 4 s
  past the last word.
- **Cut on narration words** (`word` cues): titles land on the noun, labels on the turn ("except"),
  whips on the answer.

## 10. Sound

- **Narration:**
  - Deepgram Aura-2 **Pluto** (`aura-2-pluto-en`) is the channel voice;
  - word timings drive the subtitles and the cut;
  - disclose it as an AI voice.
- **Music bed:**
  - the owned ambient pad (Am–F–C–G, 6 s per chord);
  - ducked under the voice by sidechain (ratio 6);
  - −14 LUFS integrated, true peak ≤ −1.5 dBTP.
- **Resolve on the last line:** the plan's `music.resolve` crossfades into the bed's F→C passage, so C
  blooms on the final phrase (a plagal "amen" cadence). `music.swell` lifts the bed +3.5 dB once the voice
  ends. Pick `start_offset` so the crossfade meets a chord boundary.

## 11. The 9:16 Shorts adaptation

The Shorts version comes from the same plan, so there is no second edit: `remotion-render --vertical`, then
`qc --shorts`.

- Per shot, `vfocus` is the image point to keep central; `vcamera` overrides the moves (smaller pans, since
  the crop is narrow).
- Per text, `v` sets a new {x, y}; `false` drops the text in the vertical cut.
- Captions sit at 27 % from the bottom and clear the right-hand buttons. Labels go top-left, titles in the
  top quarter.
- Diagrams switch to a vertical layout automatically (a wider ribbon, a squarer dot grid).

## 12. Delivery and compliance (per film)

- **QC must pass:**
  - integrity hashes of the output and all inputs;
  - H.264 yuv420p with BT.709 TV range (`--color-space=bt709`);
  - AAC 48 kHz;
  - loudness and true peak;
  - no dead air or black frames;
  - subtitles;
  - licences and claims;
  - visual variety;
  - current approvals.
- **Description credits:** paste the licensing report's block (AI-voice and AI-illustration disclosures plus
  archival credits). In YouTube Studio, answer **Yes** to "altered or synthetic content".
- **Thumbnails:** two options from the WL-T plates, a 4–6-word question or claim in the reserved dark space,
  kept clear of faces and heads.

## 13. Starting a new film (checklist)

1. Script with claims and evidence (owner approves the script and sources).
2. `image_manifest.json`: reuse §2–§3, define the characters and motifs, write 12–16 shots with cues, layers
   and text space. Then `image-brief`.
3. The owner generates the images in one ChatGPT conversation and sends the ZIP. Then `import-images`, and
   handle the QC notes with retouch and placement.
4. `cinematic.json` from the §5–§9 grammar. Check with `tools/remotion_stills.py`, in 16:9 and `--vertical`.
5. Draft with the preview voice, then owner approval of assets; narrate (Pluto); review copy; narration approval.
6. Final with QC, the Shorts version with `qc --shorts`, the reports, the thumbnails and `UPLOAD.md`; then
   final approval.
