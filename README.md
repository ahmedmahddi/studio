# doc-studio

An automated faceless-documentary pipeline for a modest Windows laptop. It turns a researched
script into a finished MP4 and SRT. Visuals come licence-checked from public archives, narration
from a natural voice, and the composition is layered and animated. Every input is hash-bound,
QC runs fail-closed, and the owner signs off at approval gates. It costs nothing to run.

**Status: Milestone 2.** See [docs/MILESTONE2.md](docs/MILESTONE2.md) for results, test
evidence and owner actions, [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) for design, decisions
and blockers, and [docs/TTS.md](docs/TTS.md) for narration providers and key setup.

## Setup (Windows, one time, all free)

```powershell
winget install Python.Python.3.12
winget install Gyan.FFmpeg
pip install -r requirements.txt
python -m studio doctor
```

For natural narration, set `DEEPGRAM_API_KEY`. The account is free and needs no card; see
[docs/TTS.md](docs/TTS.md). Without a key, only watermarked preview and draft renders are possible.

## Workflow

The owner reviews and approves. Everything else is automated.

```powershell
python -m studio new my-film --title "..." --series my-series     # orchestrator writes script.json + sources.json
python -m studio acquire my-film                 # archive visuals + licence register + provenance
python -m studio render my-film --preview        # low-res, watermarked, ungated technical preview
python -m studio approve my-film script          # owner: after reading the narration
python -m studio approve my-film sources         # owner: after checking claim -> evidence
python -m studio approve my-film assets          # owner: after reviewing visuals + licensing
python -m studio render my-film --draft          # full-res, preview voice, watermarked
python -m studio narrate my-film                 # production voice (needs key; never falls back)
python -m studio approve my-film narration       # owner: after listening
python -m studio render my-film                  # final
python -m studio qc my-film                      # fail-closed; bound to output + input hashes
python -m studio approve my-film final           # owner: after watching; requires passing QC
python -m studio report my-film                  # licensing, research, production, storyboard
python -m studio credits                         # metered spend vs caps (never billed)
python -m studio image-brief my-film             # ChatGPT prompt package from image_manifest.json
python -m studio import-images my-film images.zip   # owner's ChatGPT downloads, any filenames
python -m studio remotion-render my-film --preview-voice   # optional cinematic backend (docs/REMOTION.md)
python -m studio remotion-render my-film --review          # natural voice, watermarked, before narration approval
python -m studio remotion-render my-film --vertical        # 9:16 Shorts adaptation of the same plan; then: qc my-film --shorts
python -m studio audition my-film --voices aura-2-draco-en,aura-2-pluto-en --scene s1
```

### Unattended runs: the job queue

```powershell
python -m studio enqueue my-film                       # acquire -> narrate(preview) -> draft -> qc
python -m studio enqueue my-film render -- --preview   # any single command, with args after --
python -m studio enqueue my-film qc --after 12 -- --preview
python -m studio worker --concurrency 2 --max-cpu 85 --min-free-gb 5
python -m studio jobs            # status; also: retry <id> [--cascade], cancel <id>, recover
```

The worker runs one job per project at a time and several projects in parallel. Failed jobs
retry with backoff. Jobs waiting on an approval re-check every minute instead of failing. Renders
are held while CPU or disk is short. After a crash or power loss, `python -m studio recover`
re-queues interrupted work and clears stale locks.

## Project anatomy

```
projects/<id>/
  script.json    format, voice, music, scenes (narration, claims, background, layers, look)
  sources.json   sources + claims with quoted evidence (status must be "verified")
  assets.json    licence register with provenance and sha256 for every file
  assets/        visuals/, music/, provenance/ (search logs incl. rejections)   [not in git]
  narration/     production WAV + timing JSON per scene; preview/ for the draft voice
  build/         cached scene clips (safe to delete)
  output/        MP4, SRT, render_*.json, qc_*.json, reports
```

### Scene schema

```jsonc
{
  "id": "s5", "narration": "...", "claims": ["c-james"],
  "background": {
    "type": "image",                     // image | video | color | chart (bar, fraction, counter, dots, ...)
    "fit": "contain_blur",               // auto | cover | contain_blur
    "motion": "auto",                    // zoom_in|zoom_out|pan_*|drift_tl|drift_br|push_*|static|auto
    "acquire": {"query": "William James", "sources": ["commons", "loc", "nasa"],
                "commons_category": "Portraits of William James",   // optional
                "id": "commons:File:...",                           // optional: pin a candidate
                "clip": {"start": 1200, "duration": 20}}            // video: fetch a segment only
  },
  "layers": [
    {"type": "text", "text": "William James, 1890", "style": "label", "position": "upper_left",
     "animate": "slide_left", "start": 0.6, "end": 5, "panel": true},
    {"type": "image", "acquire": {"query": "bathing beach"}, "position": {"x": 0.72, "y": 0.42}, "width": 0.4},
    {"type": "chart", "box": {"x": 0.6, "y": 0.1, "w": 0.34, "h": 0.36}, "start": 2.3,
     "chart": {"kind": "counter", "to": 1865, "label": "adults surveyed", "duration": 2.0}}
  ],
  "look": {"grade": "sepia", "vignette": true, "grain": 0.3, "letterbox": false},
  "transition": "smoothleft"             // transition into this scene; default from script.transition
}
```

A full worked example is [projects/why-life-feels-shorter/script.json](projects/why-life-feels-shorter/script.json).

The other options:

- **Text styles:** `title`, `kicker`, `caption`, `quote`, `stat`, `label`, `source`.
- **Charts:** `bar`, `line`, `fraction`, `timeline`, `counter`.
- **Grades:** `warm`, `cool`, `mono`, `sepia`, `teal_orange`, `faded`.

## Approval gates

| Stage | The owner approves after | Unlocks |
|---|---|---|
| `script` | reading the narration and on-screen text | production `narrate` |
| `sources` | checking every claim against its quoted evidence | `render --draft`, final |
| `assets` | reviewing visuals and the licensing report | `render --draft`, final |
| `narration` | listening to the production voice | final `render` |
| `final` | watching the MP4, with QC passed for exactly this file and these inputs | ready to publish |

An approval is a fingerprint. Any later change voids it, and gated commands then exit with
code 3 until it is approved again.

## Tests

```powershell
python -m unittest discover tests
```
