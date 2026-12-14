# doc-studio

Turns a structured documentary script, visual assets and narration into a finished
MP4: Ken Burns motion, transitions, burned-in subtitles plus an `.srt`, and music that
ducks under the voice. Loudness is normalised to YouTube's -14 LUFS. Human approval
gates control each stage, and each run ends with an automated QC report.

Status: **Milestone 1 done.** A 60-second proof of concept renders end to end and passes QC.
See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) for the architecture, open blockers and roadmap.

## Windows setup (one time, all free)

```powershell
winget install Python.Python.3.12
winget install Gyan.FFmpeg
```

Then open a new terminal in this folder:

```powershell
pip install -r requirements.txt
python -m studio doctor
```

`doctor` checks Python, FFmpeg and its filters, which voices are available, and disk space.
If it reports that `flite` is missing, set `"voice": {"provider": "sapi"}` in the script.

## Proof of concept

```powershell
python -m studio sample                                # build "The Golden Record" project
python -m studio render voyager-golden-record --preview   # fast low-res check, no approvals needed
python -m studio approve voyager-golden-record script
python -m studio approve voyager-golden-record sources
python -m studio approve voyager-golden-record assets
python -m studio narrate voyager-golden-record
python -m studio approve voyager-golden-record narration
python -m studio render  voyager-golden-record          # final 1080p render
python -m studio qc      voyager-golden-record
python -m studio approve voyager-golden-record final    # only allowed if QC passed
python -m studio list
```

The output goes to `projects/voyager-golden-record/output/`: the MP4, the `.srt`, `render.json`
(the exact timeline and settings) and `qc.json`.

## Project anatomy

```
projects/<id>/
  script.json    scenes: id, visual, narration, motion, transition (+ format, voice, music)
  sources.json   sources + per-claim verification (QC fails on unverified claims)
  assets.json    licence register; every visual/music file needs source, licence, commercial_use=true
  assets/        visuals/ and music/
  narration/     one WAV per scene (generated, or your own recordings with provider "file")
  build/         cached intermediate clips (safe to delete)
  output/        deliverables
```

Scene options: `motion` = `zoom_in | zoom_out | pan_left | pan_right | static`;
`transition` = `fade | fadeblack | dissolve | wipeleft | slideleft | smoothleft | circleopen | radial | cut`;
`min_duration` (seconds) holds a scene with little or no narration.
Use `python -m studio new <id> --title "..." --series <series> --kind long|short` to start a project.
`short` gives a vertical 1080×1920 video.

## Approval gates

| Stage | Approve after reviewing | Blocks |
|---|---|---|
| `script` | narration text | `narrate` |
| `sources` | every claim checked against its source | final `render` |
| `assets` | visuals and music; licence register must be complete | final `render` |
| `narration` | listening to `narration/*.wav` | final `render` |
| `final` | watching the MP4; QC must have passed | marks the video ready to publish |

Each approval stores a fingerprint of what was approved. If the content changes afterwards,
the approval no longer counts and must be given again.

## Tests

```powershell
python -m unittest discover tests
```
