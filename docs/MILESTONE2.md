# Milestone 2: automated production and technical review

**Status: the pipeline is demonstrated end to end with a preview voice. Two owner actions
remain before a publishable final.**

1. Create a free Deepgram key. No card is needed; see [TTS.md](TTS.md#owner-setup-about-5-minutes-one-time-free).
2. Review the material, then approve the gates for the demo project.

No agent can or will do either.

The demo deliverables are committed in [`deliverables/m2-demo/`](../deliverables/m2-demo/), with SHA-256 checksums. GitHub releases could not be created from the build session.
The folder holds:

- preview MP4 and SRT
- licensing, research, QC and production reports
- render manifest
- frame sheet

## Task results

| Task | Result | Evidence |
|---|---|---|
| **T1 Natural narration** | 9 providers evaluated against the brief. **Azure F0 rejected**: commercial use of output is paid-tier only, and it needs a card. **Deepgram Aura-2 chosen**, with Cloudflare Workers AI aura-1 as a second adapter. Both adapters are implemented with sentence and word timing. Flite is preview-only, watermarked and QC-blocked, with no fallback. | [TTS.md](TTS.md); `tests/test_units.py` ProviderAdapterTest, AlignmentTest; integration `test_preview_voice_cannot_be_final`, `test_ungated_preview_with_real_preview_voice` |
| **T2 Visual acquisition** | LoC, Wikimedia Commons and NASA searchers, plus a licence filter. Every file carries provenance (source, licence evidence, author, attribution, URLs, retrieval time, SHA-256, derivative). Each search writes a log of every rejection and its reason. ChatGPT images are optional, never required. | `studio/acquire.py`, `studio/licensing.py`; demo `assets.json`; unit AcquisitionTest, LicensingTest |
| **T3 Fixes** | See the next table. | |
| **T4 Visual production** | A per-scene compositor:<br>- Backgrounds: archive video, photos (cover or contain-with-blur), gradients, animated charts (bar, line, fraction, timeline, counter).<br>- Layers: animated text cards (fade, slide), picture-in-picture, chart overlays.<br>- Look: grades, vignette, grain, letterbox.<br>- Motion: 10 eased camera moves plus `auto`, which never repeats a move back to back.<br>- QC checks visual variety. | `studio/scene.py`, `studio/graphics.py`; demo frame sheet |
| **T5 Parallel production** | SQLite job queue:<br>- per-project states, one running job per project, configurable concurrency<br>- dependencies, retries with exponential backoff, cascade cancel and retry<br>- leases with heartbeat, crash recovery, checkpoints<br>- CPU and disk limits that hold heavy jobs | `studio/jobs.py`; integration JobQueueTest (4 tests) |
| **T6 Validation** | Demo "Why Life Feels Shorter as You Get Older": original script, 9 sources, 7 claims (each with quoted evidence), 6 archive visuals including one video segment, 7 scenes. Produced through the job queue. | [`deliverables/m2-demo/`](../deliverables/m2-demo/); section "Demo run" below |

### T3 fixes in detail

| # | Fix | Where | Test |
|---|---|---|---|
| 1 | QC bound to SHA-256 of the output, the SRT and every input. `approve final` re-checks all of them. | `qc.py`, `cli._check_final` | `test_final_approval_rejects_tampered_output_and_inputs` |
| 2 | Upstream approval fingerprints re-checked at QC and at final approval | `qc.py`, `project.stage_hash` | `test_approval_invalidated_by_edit` |
| 3 | Fail closed on unparsable loudness or FFmpeg measurement errors | `qc.py` | `test_qc_fails_closed_when_measurement_unparsable` |
| 4 | ID allow-lists and `safe_path` (POSIX and Windows traversal) | `util.py` | `test_path_traversal_and_bad_ids_rejected`, PathSafetyTest |
| 5 | Subtitles timed from narration timestamps (words, else sentences), never estimated for a final | `subtitles.py`, `tts.py` | SubtitleTimingTest; the full-flow test asserts the "words" source |
| 6 | Structured claim → source evidence (quote, locator, status, verifier); QC and the `sources` gate enforce it | `project.claim_problems` | full flow |
| 7 | Integration tests: rendering, QC, approval invalidation, error recovery | `tests/test_integration.py` | 12 tests |
| 8 | Recovery of failed jobs and stale locks (dead PID or age), plus interrupted renders and jobs | `util.FileLock`, `jobs.recover`, `cli recover` | `test_stale_lock_is_recovered`, `test_interrupted_job_is_recovered_and_resumed` |

## Test results (actual)

Run on the Linux build container (4 vCPU, Python 3.13, FFmpeg 6.1), 2026-12-14:

```
python -m unittest discover tests
Ran 32 tests in 59.3s
OK
```

- 5 core tests: timeline and subtitle chunking.
- 15 unit tests: licensing, path safety, alignment, subtitle timing, provider adapters, acquisition.
- 12 integration tests: these run the real CLI through FFmpeg.

`pyflakes` is clean apart from one intentional import side effect.

Bugs found while doing this milestone, all fixed:

- Preview font size of 0 at tiny resolutions.
- The worker idle check was too slow: the suite took 404 s, now 57 s.
- Raw TTS files had a `.audio` extension, which broke FFmpeg with Flite. The tests had missed it,
  and a regression test now covers it.
- Commons "too busy" errors arrived inside HTTP 200 responses and were not detected.
- NASA URLs containing spaces were rejected.

## Demo run (actual)

The demo ran through the queue: `acquire → narrate --preview-voice → render --preview → qc
--preview`, plus `report --preview`.

| Item | Result |
|---|---|
| Acquisition | 6 visuals: 4 Library of Congress ("No known restrictions"), 1 Commons (public domain), 1 NASA video (US Gov). The NASA clip was fetched as a 20 s segment (12 MB) instead of the 1.7 GB file. |
| Rejected during curation | A clock with a store trademark; an off-topic manuscript page; a NASA promo with burned-in titles; a stereo card. These were replaced, and the replacement retired the old files and register entries automatically. |
| Preview narration | Flite, 7 scenes, about 57 s of speech, sentence-timed |
| Preview render | 640×360, 68.3 s, 7 distinct motions, 25 subtitle cues, -14.1 LUFS, -4.2 dBTP. The first render took 33.5 s; re-rendering after the s1/s6 layout fixes rebuilt only those two scenes. |
| QC (preview) | **Fails, as designed, on exactly 2 checks**: *production (natural) voice* (it is a preview voice) and *upstream approvals* (script, sources, assets, narration not yet approved by the owner). Every technical check passes. |
| Cost | **$0.00**. Free public archive APIs; local CPU. |

**Length:** 68 s against the 60 s target. Neural voices usually speak faster than Flite, so the
production take should be shorter. If it is not, trim the script before approving `script`.

### Not demonstrated, and why

- **A natural production voice:** blocked on B1 (no key).
- **A full-resolution draft and final:** gated on the owner's approvals. Agents never approve.
- **Running on the Windows laptop:** not yet done (B5).

## Owner actions, in order

```powershell
git pull
pip install -r requirements.txt
python -m studio doctor
```

1. Watch `deliverables/m2-demo/why-life-feels-shorter_preview.mp4` and read `licensing_report.md` and `research_report.md`.
2. If they are acceptable:
   `python -m studio approve why-life-feels-shorter script`, then `sources`, then `assets`.
3. Optional, and possible without a key:
   `python -m studio render why-life-feels-shorter --draft` gives a full-resolution watermarked draft.
4. Set up `DEEPGRAM_API_KEY` ([TTS.md](TTS.md)). Then run
   `python -m studio narrate why-life-feels-shorter`, listen, and run
   `python -m studio approve why-life-feels-shorter narration`.
5. Run `python -m studio render why-life-feels-shorter`, then `qc`, then watch, then
   `approve ... final`, then `report`.

Or let the queue do steps 3–5 overnight:
`python -m studio enqueue why-life-feels-shorter` followed by `python -m studio worker`.
Gated jobs wait for approvals (exit 3) instead of failing.

## Orchestration note

The brief asked for Codex to implement where a supported integration exists, and for that to be
verified, not assumed. **No Codex integration was available in the build environment**: there was
no `codex` CLI and no configuration. All code was therefore written by Claude Code and reviewed
before each commit. On the laptop, Codex can take task specs against [AGENTS.md](../AGENTS.md).
