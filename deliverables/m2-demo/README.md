# Milestone 2 demo

Milestone 2 demonstration: **"Why Life Feels Shorter as You Get Older"**.

> ⚠️ **This is a technical preview, not a publishable video.** It uses the Flite preview voice. The burned-in watermark reads "DRAFT VOICE - NOT FOR PUBLISHING", and QC fails it by design.
>
> A natural production voice needs the owner's free Deepgram key (no card; see [docs/TTS.md](../../docs/TTS.md)). The full-resolution and final renders need the owner's approvals.

**Pipeline run.** Produced unattended through the job queue: `acquire → narrate --preview-voice → render --preview → qc --preview`, then `report --preview`.

**Visuals.** All six visuals were acquired automatically and licence-checked:
- 4 from the Library of Congress (no known restrictions)
- 1 from Wikimedia Commons (public domain)
- 1 NASA video segment (US Government work)

Charts and text cards were generated.

**Result.** The video is 68.3 s at 640×360, -14.1 LUFS, with 25 subtitle cues. QC passed every technical check. It failed only on *production voice* and *owner approvals*, both expected.

**Cost.** $0.00.

| File | What it is |
|---|---|
| `why-life-feels-shorter_preview.mp4` | Watermarked low-res preview with burned-in subtitles |
| `why-life-feels-shorter_preview.srt` | Subtitles timed from narration sentence timings |
| `why-life-feels-shorter_frames.jpg` | 10-frame contact sheet |
| `licensing_report.md` / `.json` | Per-file source, licence evidence, SHA-256 check and a paste-ready credits block |
| `research_report.md` | Each claim with quoted evidence and sources |
| `qc_preview.json` | Full QC report, bound to the output and input hashes |
| `render_preview.json` | Exact timeline, motions, inputs manifest |
| `production_report.md` / `.json` | Machine time per stage and cost |

Read [docs/MILESTONE2.md](../../docs/MILESTONE2.md) for task results, actual test results (32/32 passing), blockers and the owner's next steps.
