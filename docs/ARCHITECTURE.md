# Architecture, blockers and roadmap

## 1. Environment findings

| Item | Finding |
|---|---|
| Where Milestone 1 was built | A Linux cloud container (4 cores, Python 3.13, FFmpeg 6.1), **not your laptop**. The laptop has not been inspected yet. Run `python -m studio doctor` on it. |
| FFmpeg | Has everything the pipeline needs: `zoompan`, `xfade`, `subtitles` (libass), `sidechaincompress`, `loudnorm`, libx264, and the `flite` voice. On Windows, `winget install Gyan.FFmpeg` is the expected route. Whether that build includes `flite` is unverified; `doctor` reports it. |
| Render cost | Final 1080p30 render of 62 s took 64 s wall-clock on 4 cores; preview took 13 s. A laptop may be 1.5–3× slower, so a 15-minute documentary should take roughly 30–60 minutes, best run overnight. Scene clips are cached, so re-renders after small edits are much faster. |
| Python dependencies | Pipeline: standard library only. Sample generator: Pillow and numpy. |
| ChatGPT Plus / Claude subscriptions | Neither includes API access, and automating their web UIs is not supported, so this design does not do it. The supported route is the subscriptions' own coding agents, **Claude Code** (orchestrator) and **Codex** (implementer). Both run on the laptop and read and write the project files directly. That is how scripts, sources and code get into the pipeline, with no paid API involved. |

## 2. Blockers and decisions needed from the owner

1. **Narration voice (main blocker).** No free narration option is natural-sounding, cleared for commercial use, and uses neither AI nor an API.
   * `flite` (working now): permissive licence, but robotic. Fine for drafts and timing, weak for a channel.
   * Windows built-in voices (`sapi` provider, written but untested here): somewhat better. The licence for commercial YouTube use is unclear, so treat them as drafts until confirmed.
   * **Recommended: owner-recorded narration** (`provider: "file"`): best quality and no licensing risk. It means reading a 150-word script per minute of video into a USB microphone. This is recording, not editing; the pipeline handles timing, subtitles and the mix.
   * Alternative: relax the "no local generative AI" rule for one permissively licensed local neural TTS voice. Each voice's licence must be checked.
2. **Visual sourcing has a manual step.** There is no free image API, so visuals come from:
   * images the owner generates in ChatGPT (OpenAI's terms assign output rights to the user);
   * public-domain archives (NASA, Library of Congress, Wikimedia Commons), checked per file;
   * in-house procedural graphics, as in the proof of concept.

   Each file is registered in `assets.json` with its source and licence. The QC check and the `assets` approval stage enforce this.
3. **YouTube monetisation policy.** Mass-produced, templated "faceless" videos risk being judged *inauthentic content*. Each video needs real editorial value: original research, a point of view, and varied visuals. Realistic AI-generated imagery may also need YouTube's altered/synthetic content disclosure. Both belong in the `final` approval checklist.
4. **Publishing.** The YouTube Data API is free (no billing account needed, about 6 uploads/day under the default quota). Uploads from an unaudited API project are locked to *private*, which fits a human "publish" click in YouTube Studio as the last approval step.

## 3. Architecture (simplest viable)

```
 Owner ─ approvals (CLI now, web UI later) ─────────────────────────────┐
                                                                         │
 Claude Code (orchestrator) ── writes ─▶ script.json, sources.json,      │
                                         image prompts, task specs       │
 Codex (implementer) ───────── builds ─▶ studio/ code + tests            │
 ChatGPT UI / archives (owner) ────────▶ assets/ + assets.json register  │
                                                                         ▼
 projects/<id>/ ─▶ narrate ─▶ timeline ─▶ scene clips ─▶ compose ─▶ QC ─▶ final MP4 + SRT
                    (tts.py)  (render.py)  (cached)       (xfade, subs,   (qc.py)
                                                           music ducking,
                                                           loudnorm)
 studio.db (SQLite, WAL): series · projects · approvals (+content hash) · renders
```

* **One folder per project**, holding script, sources, assets, narration, build cache and output separately. Projects share no state apart from rows in SQLite, so any number can progress independently. A per-project lock file prevents two renders of the same project.
* **Format-agnostic.** `format` sets width, height and fps, so Shorts (1080×1920) and long-form share one code path.
* **Deterministic and auditable.** `render.json` records the exact timeline, voice, music and FFmpeg version for every output.

## 4. Roadmap

| Milestone | Scope |
|---|---|
| **M1 (done)** | Script → MP4 with Ken Burns motion, transitions, subtitles, ducked music, loudness normalisation; approval gates; QC; parallel projects; Shorts format. |
| M2: real inputs | Run `doctor` on the laptop. Owner-recorded narration flow (per-scene WAVs or one long WAV split at markers). Asset intake helper (drop images into an inbox → register licence). Royalty-free music library with a licence register. |
| M3: long-form | Chapters (`chapters/*.json`), rendered per chapter then joined with stream copy to keep memory flat. Title/lower-third overlays. Optional forced alignment for word-accurate subtitles. |
| M4: packaging | Thumbnail generator (Pillow templates), Shorts cut from long-form scenes, extended QC (subtitle overflow, repeated visuals, minimum shot variety). |
| M5: publishing | YouTube Data API upload as *private* with title, description, chapters and captions from the script. A human publishes. |
| M6: operations | Job queue table plus N worker processes for overnight batches. **Only then** a small local web dashboard (approvals, previews, QC). |

## 5. Agent roles

* **Claude (orchestrator)** researches and writes `script.json` and `sources.json`, drafts ChatGPT image prompts, reviews QC reports, splits work into task specs for Codex, and checks Codex's changes.
* **Codex (implementer)** implements one task spec at a time against [AGENTS.md](../AGENTS.md), with tests.
* **Owner** generates images in ChatGPT, records narration (if chosen), approves each gate, and clicks Publish.
