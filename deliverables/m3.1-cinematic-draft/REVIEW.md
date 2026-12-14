# M3.1: cinematic draft with your ChatGPT images

"Why Life Feels Shorter as You Get Older", 66.6 s, 1080p30. Rendered with Remotion on 2026-12-14.

**This is a draft.** It uses the robotic preview voice and carries a "DRAFT VOICE - NOT FOR PUBLISHING"
watermark. No approval gate is recorded, and no Deepgram credit was used.

## What to look at

| File | What it is |
|---|---|
| `why-life-feels-shorter_remotion_draft.mp4` | **The full cinematic cut** (74 MB). Everything is synced to the narration sentences. |
| `draft_contact_sheet.jpg` | One frame every 4.2 s of the draft |
| `thumbnail_A.jpg`, `thumbnail_B.jpg` | Two YouTube thumbnails (1280x720) made from WL-T1 and WL-T2 |
| `image_import_contact_sheet.jpg`, `image_import.json` | All 16 images imported and matched by their file names; no renaming was needed |
| `wl05_retouch_before_after.jpg` | WL-05 window, before and after removing the Eiffel-Tower-like landmark |
| `CINEMATIC_STORYBOARD.md`, `cinematic.json` | The storyboard (now with a table of how each QC note was handled) and the exact edit plan |

## Quality-control notes from README_ASSET_NOTES.md: all addressed, no images regenerated

| Note | Fix |
|---|---|
| WL-03 is warmer than specified and has no calendar pages | A cool slate colour wash keeps the mustard scarf readable. Soft, motion-blurred calendar pages tumble through the train streak and fade before they reach the adult. |
| WL-02 is a small figure | It sits where the brief asked. It is enlarged slightly about the feet, given a contact shadow and a slow walking drift. |
| WL-14 is too large, with feet too low | Scaled to 0.56 about the feet and moved to the child's mark, so the ending mirrors the opening. The closing title is raised to clear the head. |
| WL-06 and WL-14 have soft glows | Kept: they read as candle and sunset bloom |
| WL-05 shows an anachronistic landmark | Removed with a documented, repeatable retouch (cloned neighbouring rain and rooftops). It is recorded in the image's provenance. |

**Your images are saved in the repo** as `projects/why-life-feels-shorter/inputs/Lantern_of_Memory_Parts_1-2.zip`
(the two ZIPs merged, images only, pixels untouched), together with your notes. A fresh machine can re-import
them with one command. Each image is registered as owned by the channel (generated with ChatGPT; OpenAI Terms of
Use) and has a provenance file with its prompt and hashes.

## Technical check of the draft

- 1920x1080, 30 fps, H.264 at 8.9 Mbps, AAC stereo.
- Loudness −14.0 LUFS integrated, true peak −3.7 dBFS (YouTube target).
- No black frames.
- Render time about 12 min on the 4-core cloud machine, including bundling.

## What happens next: your approvals are needed

The narrator is chosen: C (Aura-2 Pluto). The Remotion licence is fine for a sole creator.

To finish, reply with your approvals, for example: *"I approve the script, sources and assets."*
1. I record the natural narration with Pluto. This uses a small amount of free Deepgram credit, and the
   credit guard checks it before every call.
2. The cut re-times itself automatically to the real voice.
3. I render the final without a watermark and run QC.
4. You get the final package to approve before publishing.
