# M3 creative production upgrade: review package

"Why Life Feels Shorter as You Get Older". Prepared 2026-12-14 for the owner and an independent
review. **No approval gate has been recorded.** The M2.1 decisions are still open:
- narrator A, B or C;
- script, sources and assets.

## What to look at

| File | What it is |
|---|---|
| `remotion_demo_15s.mp4` | **15-second Remotion motion-design demo**, 1080p, placeholder voice. Shows: graded archival plate with a 2.5D camera and dust parallax; a zoom-through with speed blur into a title that rises out of a mask on a defocused plate; a sound-synced light accent; a film dissolve into an animated "ribbon of years" that lights up on Janet's words. It uses only assets already licensed in the project; the ChatGPT plates are not generated yet. |
| `compare_side_by_side_15s.mp4`, `compare_stills.jpg` | The same 15 s rendered by the current FFmpeg compositor (left) and by Remotion (right) |
| `benchmark.json` (summary below) | Render time, CPU, peak memory, size, held frames |
| `CINEMATIC_STORYBOARD.md` | Revised shot-by-shot storyboard: 13 shots, transitions, sync points, colour logic, bookend structure |
| `IMAGE_PRODUCTION_BRIEF.md` | **The ChatGPT prompt package**: paste it whole into one ChatGPT chat. Visual identity, palette, recurring subjects, shot overview, and 16 self-contained prompts (14 shots, including 3 transparent parallax layers, plus 2 thumbnail concepts). |
| `image_manifest.json` | Machine-readable version: file names, codes, cue anchors, intended times, aspect, layers, camera moves, parallax, transitions, full prompts |
| `plans/cinematic.json` | The full edit plan, ready to render as soon as the images are imported |
| `plans/cinematic_demo.json` | The 15 s demo plan |
| `frames/` | Stills from the demo |

## 1. Reused, not rebuilt

**Adopted: official Remotion, pinned 4.0.550**
- Installed with `npm ci` and install scripts disabled, from a committed lockfile.
- Its transitions library (fade, slide, wipe, iris, none) is used.
- The official Remotion agent skills guided the code.

Nine repositories were reviewed for licence, code, dependencies, maintenance and security
(`docs/REMOTION.md` §1). In short:

| Repositories | Decision | Reason |
|---|---|---|
| HyperFrames | Not installed | Overlaps Remotion; telemetry on by default |
| Manim | Not installed | Kept for future equation inserts |
| digitalsamba, charlie947, iamaanahmad | Ideas only | Overlap the official skills; some push paid or cloud services |
| claude-video-studio | **Avoided** | Auto-installs unpinned code and lists a non-commercial dependency |
| Barty-Bart | Candidate later | CC0 sound-effects library, for cue sounds |

**Built on top (only what Remotion doesn't provide):**
- **About 900 lines of components:**
  - eased camera with 2.5D parallax;
  - film dissolve, zoom-through with selective speed blur, feathered mask wipe;
  - animated typography;
  - grain, vignette, light leak and dust;
  - ribbon, dot and bar diagrams;
  - subtitles;
  - sound-synced cues.
- **A Python bridge** that feeds Remotion the existing narration timing, subtitles and audio mix.

**Preserved unchanged:**
- Python orchestration, SQLite and the job queue;
- Deepgram and the credit safeguards;
- research, licensing and approval gates;
- FFmpeg audio and QC.

The FFmpeg compositor remains the default and the fallback.

## 2. ChatGPT image workflow

- `image-brief` turns the manifest into the brief.
- `import-images` takes a ZIP of ChatGPT downloads with their default names. It:
  - matches files by shot code, or by download time and slot shape and transparency;
  - rejects wrong or too-small files and unsafe ZIP entries;
  - optimises the images;
  - records provenance (prompt and hashes);
  - registers them as owned, commercial-use assets;
  - writes a labelled contact sheet.

**Tested end to end** with a ZIP of 16 placeholder images: import, then the full 66.6 s edit plan
rendered successfully at half resolution in 79 s.

## 3. Benchmark (same 15 s, 1080p30, cold, 4 vCPU cloud box)

| | FFmpeg compositor | Remotion |
|---|---|---|
| Render time | **39 s** | 84 s |
| CPU time | 117 s (3 cores busy) | 87 s (about 1 core busy on average) |
| Peak memory | **0.98 GB** | 1.78 GB |
| File size | **13.1 MB** | 19.4 MB |
| Held frames | 22 % | 0 % |
| Look | slideshow-like | cinematic |

A 10-minute video projects to about 50–55 minutes with Remotion, against about 25 with FFmpeg,
unattended in the queue. Remotion is about twice as slow but clearly better looking.

**Recommendation:**
- Use Remotion for the final cut (if the licence condition below holds).
- Use FFmpeg for quick previews and as the fallback.

## 4. Decisions for the owner

1. **Remotion licence (required before publishing with it).** Remotion is free for an individual
   or a company with **3 or fewer people in total**. At 4 or more people it costs at least
   $100/month, which breaks the zero budget, and we would stay on FFmpeg. Please confirm which
   applies.
2. **Images.** Paste `IMAGE_PRODUCTION_BRIEF.md` into one ChatGPT conversation and download the
   16 images (reply "next" if it pauses). Send the ZIP. Nothing needs renaming.
3. **Still open from M2.1:**
   - narrator A (Draco), B (Athena) or C (Pluto);
   - approval of script, sources and assets.

**After those:**
- import the images;
- render the cinematic draft for review;
- record the natural narration with the chosen voice;
- render the final;
- QC;
- your final approval.
