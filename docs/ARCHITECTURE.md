# Architecture, decisions and blockers

Last updated: Milestone 2. For the milestone's results and test evidence, see
[MILESTONE2.md](MILESTONE2.md). For the narration provider research, see [TTS.md](TTS.md).

## 1. Pipeline

```
 Owner (executive producer): approves gates, reviews drafts, clicks Publish
   │ approve script / sources / assets / narration / final
   ▼
 projects/<id>/script.json, sources.json ── written by the orchestrator agent (Claude Code)
   │
   ├─ acquire   LoC · Wikimedia Commons · NASA → licence filter → assets/ + assets.json (provenance, sha256)
   ├─ narrate   deepgram | cloudflare (production)   flite | sapi (preview only, never final)
   │            per-sentence synthesis → sentence timings; STT alignment → word timings
   ├─ render    per-scene compositor (scene.py, cached by content hash)
   │              background: photo (cover/contain_blur, eased motion) | archive video | gradient | chart
   │              layers: animated text cards, picture-in-picture, animated charts (alpha .mov)
   │              look: grade, vignette, grain, letterbox
   │            → xfade transitions → narration + ducked music → subtitles (from timings) → loudnorm -14
   ├─ qc        fail-closed checks, bound to sha256 of output + every input
   └─ report    licensing (credits block), research (claim → evidence), production (time + cost)

 studio.db (SQLite, WAL): series · projects · approvals(+fingerprints) · renders · jobs
 worker: N processes, per-project serialisation, dependencies, retries, leases, CPU/disk limits
```

### Integrity model

- **Approvals are fingerprints.** `Project.stage_hash` hashes exactly what each gate covers:
  - script: narration, claims and on-screen text
  - sources: the file
  - assets: the register, the files, the visual spec and the music
  - narration: the WAV/JSON hashes and the voice
  - final: the output and the QC hashes

  Any edit makes the approval stale. Gated commands exit with code 3 ("waiting for approval").
- **QC is bound to content.** `qc_<kind>.json` records the SHA-256 of the output and an inputs
  manifest covering every file used. QC re-hashes them before it trusts the render. `approve
  final` checks four things:
  - QC passed
  - the output hash equals QC's
  - the inputs digest equals QC's
  - every upstream approval is still current
- **Fail-closed.** These all count as failures:
  - an unparsable loudness measurement
  - FFmpeg exiting non-zero during a measurement
  - a missing timing file
  - a licence entry without a source URL
- **Path safety.** Project and scene IDs are allow-listed. Every file reference passes through
  `util.safe_path`, which rejects absolute paths, drive letters, `..`, and resolved escapes on both
  POSIX and Windows.

### Visual acquisition

- **Sources** and how each is accessed:
  - Library of Congress (`/pictures/search` JSON plus the item's `rights_information`; a pinned
    `loc:<id>` costs one request; TIFF masters under 60 MB are preferred over the ~1024 px service
    JPEGs; stereographs are rejected)
  - Wikimedia Commons (search, or `commons_category` listing; `extmetadata` licence and
    restrictions)
  - NASA Image and Video Library (third-party credit and logo exclusion)
- **Licence policy** (`licensing.py`, tightened in M2.1):
  - Accepted: CC0, CC BY 1.0–4.0, Owned, and Public domain / US Government work **only with a
    documented `rights_basis`**: created more than 120 years ago, author dead more than 70 years
    (Commons PD-old tag), or a work of a US federal agency (NASA).
  - LoC "No known restrictions on publication" alone is **no longer accepted**: it is LoC's
    statement that it knows of no restriction, not a licence. Commons files tagged only PD-US
    are rejected (public domain in the US is not enough for worldwide commercial use).
  - Rejected: BY-SA, NC, ND, GFDL, anything with restrictions, anything unrecognised.
  - Editorial screen on top: no identifiable modern people (personality rights) and no visible
    modern trademarks. These are checked on a contact sheet before the assets gate.
  - `acquire` prunes files and register entries the script no longer uses, so the licensing
    report lists exactly what is in the video.
- **Provenance.** Every accepted file records source, source and file URLs, licence plus the raw
  licence evidence, author, attribution, retrieval time, SHA-256 and any derivative step. The
  full search log, including every rejection and its reason, goes to `assets/provenance/`.
- **Courtesy and robustness.**
  - A generic User-Agent and per-host pacing.
  - Retries on 429/5xx, with Retry-After capped at 60 s.
  - Wikimedia gets standard-width thumbnails, which Wikimedia requires of automated clients.
  - Long NASA videos are fetched as a **segment only**: an FFmpeg range request with TLS
    verification.
  - If every download from one source fails, acquisition falls through to the next source.
- **ChatGPT images** stay optional. A file the owner drops in is registered with
  `source: "generated"` and `license: "Owned (generated in-house)"`.

### Job queue

- `enqueue` adds a single job, or the default pipeline: acquire → narrate (preview voice) →
  draft render → draft QC. `--after` adds dependencies.
- The worker claims jobs atomically and allows **one running job per project**.
- Heavy jobs (render) are held while CPU is above `--max-cpu` or free disk is below
  `--min-free-gb`.
- Every job holds a 120 s lease renewed by heartbeat. A crashed worker's jobs are re-queued by
  `recover`, without counting an attempt.
- **Exit codes:**
  - 0: done
  - 1: retried with exponential backoff
  - 2: QC failed; not retried
  - 3: waiting for approval; re-checked every 60 s
- When a job finally fails, its dependants are cancelled. `retry --cascade` revives them.
- `checkpoint()` lets long jobs (acquisition) resume where they stopped.

## 2. Decisions

| Decision | Why |
|---|---|
| Deepgram Aura-2 for production narration, Cloudflare aura-1 as the second adapter | The only options that are neural, card-free and hard-stopping, with commercial output rights. Azure F0 output is paid-tier only for commercial use. See [TTS.md](TTS.md). |
| Per-sentence synthesis plus STT alignment for timings | Neither candidate TTS returns timestamps. Sentence timings are exact by construction, and word timings come from STT aligned back to the script. |
| Preview voice watermarked and QC-blocked, never a fallback | The brief forbids a silent robotic production voice. |
| Pillow is a core dependency | Text cards and charts need anti-aliased typography with alpha. drawtext was too limited, and Pillow is pure-pip on Windows. |
| Inter (OFL) bundled | Consistent typography on every machine, and the licence permits commercial video. |
| One FFmpeg pass per scene, cached | Keeps memory flat on a laptop, and a re-render after an edit only rebuilds the changed scenes. |
| Charts drawn as qtrle alpha `.mov` | Animated, CPU-light, and composited like any other layer. |
| Owner-only approvals | Agents may prepare everything but never approve a gate. This is enforced in code and was also blocked by the agent harness when attempted. |
| Media kept out of git | Assets are large and reproducible from the register. `assets.json`, with full provenance, is committed. |

### M3 decisions

- **Remotion as an optional picture backend.** It is not a rewrite: Python keeps orchestration,
  gates, licensing, credits, the queue, audio and QC. It is pinned to 4.0.550 and free only for
  individuals and companies of 3 or fewer people (docs/REMOTION.md). FFmpeg stays the default
  and the fallback.
- **ChatGPT illustrations by default for conceptual imagery**, with archival material where
  accuracy needs it. One manifest drives the prompt brief, the ZIP import and the edit plan
  (docs/IMAGES.md).
- **Edit plans are anchored to narration sentences, not seconds**, so the natural voice re-times
  the cut automatically.

## 3. Blockers

| # | Blocker | Impact | Who can resolve it |
|---|---|---|---|
| B1 | **No Deepgram/Cloudflare key** was supplied (the credential request was declined in-session) | No production voice has run, so the demo is a watermarked preview. Full-res draft and final renders cannot be produced. | Owner: free signup, about 5 minutes ([TTS.md](TTS.md#owner-setup-about-5-minutes-one-time-free)) |
| B2 | **Approvals pending** for the demo: script, sources, assets (then narration and final) | The full-resolution draft and final render are gated. | Owner: `python -m studio approve why-life-feels-shorter <stage>` after review |
| B3 | Tunisia availability of Deepgram and Cloudflare is **unverified** | Signup could fail. | Owner: try the signup; report the result |
| B4 | **Codex was not reachable** from the build environment (no CLI, no config) | All Milestone 2 code was written and reviewed by Claude Code. | Owner: run Codex on the laptop against [AGENTS.md](../AGENTS.md) task specs if wanted |
| B5 | Windows laptop **not yet tested**: all runs so far were in a Linux container | Windows-specific paths (SAPI preview voice, `GetSystemTimes`, process liveness) are covered by code but not exercised | Owner: `python -m studio doctor` and `python -m unittest discover tests` on the laptop |
| B6 | Wikimedia throttles shared cloud IPs (search "too busy", 429 on originals) | Mitigated: retries, category listing, standard thumbnails and source fall-through. A run can still need a retry. | Nobody; it resolves on retry |

## 4. Roadmap

| Milestone | Scope |
|---|---|
| M1 (done) | Script to MP4: motion, transitions, subtitles, music, loudness, gates, QC |
| **M2 (this)** | Natural-voice adapters; archive acquisition with provenance; hash-bound QC; layered compositor; job queue; demo |
| M3 | First production run on the laptop with a real key; chapters for long-form (render per chapter, stream-copy join); thumbnail generator |
| M4 | YouTube Data API upload as *private* (free quota), with title, description, chapters and captions from the script; the owner publishes |
| M5 | Small local review page (approvals, previews, QC) only if the CLI proves limiting |
