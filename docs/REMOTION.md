# Remotion backend: review, licence, setup and benchmark (M3)

Remotion is an **optional** composition backend. Python still orchestrates everything:
- research and claims;
- the licensing register;
- approval gates;
- Deepgram narration and credit safeguards;
- the job queue;
- FFmpeg audio mixing;
- QC.

Remotion only draws the picture. The FFmpeg compositor (`render.py`) stays the default and the
fallback.

## 1. Repositories reviewed (2026-12-14)

Read-only review: shallow clones and npm tarballs, nothing executed. GitHub API access and
remotion.dev were blocked from the cloud environment, so the review used git clones and the npm
registry.

| Repository | Licence | What it is | Decision |
|---|---|---|---|
| remotion-dev/remotion | Remotion License (source-available; see §2) | React → video renderer, very active (4.0.550, 2026-12-14) | **Adopted**, pinned 4.0.550 |
| remotion-dev/skills | No LICENSE file; generated from the monorepo | Official agent skills (markdown) | Used for guidance through the plugin. Never installed with `npx skills add` |
| remotion-dev/claude-code-plugin | Declared MIT, no LICENSE file | The same skills; no hooks, no MCP server, no telemetry | Used read-only. Its `remotion-license` skill can open a paid checkout, so **never run a checkout** |
| digitalsamba/agent-video-toolkit | MIT | Large workspace; pushes cloud GPUs, ElevenLabs, R2 | Ideas only; overlaps the official skills |
| charlie947/motion-graphics-skills | MIT | Marketing-style recipes rendered with HyperFrames | Ideas only |
| Barty-Bart/motion-graphics | MIT (SFX CC0) | Own Playwright renderer; CC0 sound effects; local SAM models | Its **CC0 SFX library** is a candidate for cue sounds. Its renderer and local models are not used (no local AI models) |
| iamaanahmad/agents-video-editing-skills | MIT | Thin summary of other skills | Not used |
| github774/claude-video-studio | MIT | Router that lets the agent clone unpinned third-party skills; lists a **non-commercial** dependency (onetake) and an unlicensed one | **Avoided** (supply-chain and licence risk) |
| heygen-com/hyperframes | Apache-2.0 | HTML/GSAP → video; telemetry on by default | Not installed: overlaps Remotion. Revisit only if Remotion falls short |
| ManimCommunity/manim | MIT | Python maths animation | Not installed yet. Best for future equation/graph inserts; pure Python, works on Windows |

## 2. Licence: the one condition to confirm

Remotion License (LICENSE.md, quoted): free use is granted to *"an individual; a for-profit
organization with up to 3 employees; a non-profit…"*, *"non-commercially or commercially for the
purpose of creating videos"*.

From the Terms: *"A Company License is required when the combined total headcount of all involved
parties … is 4 or more … regardless of whether they use the Remotion Software."* Automated
rendering (code calling `renderMedia`/the CLI, as this studio does) then falls under "Remotion for
Automators": $0.01 per render, minimum $100 per month.

- **Solo owner, or a company of 3 or fewer people in total:** free, including monetised YouTube
  and automation. No licence key is needed.
- **4 or more people:** paid. That conflicts with the zero-budget rule, so keep the FFmpeg
  compositor.
- **Evaluating** (this milestone) is free in either case.

The owner must confirm which case applies before Remotion renders anything published.

## 3. Security and supply chain

**Pinning and installation:**
- Every Remotion package is pinned to exactly **4.0.550**, alongside React 19.2.0 and TypeScript
  5.9.3. `package-lock.json` is committed.
- `.npmrc` sets `ignore-scripts=true`. The only install script skipped is esbuild's binary
  self-check; its binary arrives as a normal optional package.
- Install with `npm ci` (never `npx create-video@latest` or any `@latest`).

**Browser:**
- Headless Chrome is reused from the machine when available (`STUDIO_CHROME`, or the
  pre-installed Playwright headless shell).
- Otherwise Remotion downloads its own once (`npx remotion browser ensure`).

**Network and telemetry:**
- No licence key is passed, so 4.0.550 makes **no usage or telemetry call** when rendering
  (checked in `render-media.js`).
- Not used: Lambda, Cloud Run, `@remotion/web-renderer`, and the Remotion MCP/checkout tools.
- Unused client libraries come in through `@remotion/cli` (for example ElevenLabs and Whisper
  helpers). They are never called and need no key.

**Remotion 5.x** changes the licence terms: do not upgrade without a fresh review.

## 4. How it fits

```
script.json + narration timings ──► remotion_bridge.build_props ──► props.json
cinematic.json (shots anchored to sentences)                        │
image_manifest.json (WL-xx → assets/generated/…)                    ▼
                                         npx remotion render (silent picture, pinned 4.0.550)
                                                                    │
narration + music + sfx ──► FFmpeg mix (same chain as render.py) ──► mux ─┴─► output/<id>_remotion_*.mp4
```

- **Shared timing:** it uses the same timeline (`render.build_timeline`), subtitle cues and audio
  chain as the FFmpeg compositor, so the two engines are interchangeable.
- **Approval gates:**
  - `remotion-render --preview-voice` renders a watermarked draft;
  - without that flag (natural voice) the same gates as `render` are enforced.
- **Reusable components** (`remotion/src/`):

  | Component | File | What it does |
  |---|---|---|
  | Camera | `components/Camera.tsx` | Eased camera keyframes; 2.5D parallax layers by depth; auto-cover so edges never show |
  | Typography | `components/Typography.tsx` | Animated typography with spring mask reveal, word cascade and fade, eased exits; kept clear of subtitles |
  | Atmosphere | `components/Atmosphere.tsx` | Film grain (pre-rendered tile, 12 fps cadence), vignette, drifting light leak, parallax dust motes |
  | Diagrams | `components/Diagrams.tsx` | Animated scientific diagrams and charts: ribbon of years, dot population chart (SVG), bar chart |
  | Transitions | `transitions/cinematic.tsx` | Film dissolve (optical bloom), zoom-through with selective speed blur, feathered mask wipe |
  | Library transitions | `@remotion/transitions` | fade, slide, wipe, iris; hard and match cuts via `none` |
  | Subtitles | `components/Subtitles.tsx` | Burned in from the narration timings |

- **Sound-synchronised events:** sentence cues plus `hits` drive text, diagram steps and light
  accents.
- **Static blur** is baked once with Pillow instead of a per-frame CSS blur.
- **Not used, deliberately:**
  - `@remotion/motion-blur` and the shader transitions (dissolve, film-burn, cross-zoom) need
    HTML-in-canvas/WebGL. Their `motionBlur` prop refuses custom DOM presentations. Multi-sample
    blur multiplies render time.
  - The zoom-through instead blurs in proportion to its own speed.

## 5. Benchmark: same 15-second sequence, both engines

**Setup:**
- Opening hook, title card and Janet diagram.
- 1920×1080 at 30 fps, preview narration and music.
- Cold start: no cached clips and no webpack cache.
- Cloud container with 4 vCPU and 15.7 GB RAM.
- Measured by `tools/bench_render.py`, which samples every process in the render's session.

| | FFmpeg compositor | Remotion 4.0.550 (concurrency 4) |
|---|---|---|
| Render time | **39.3 s** | 83.9 s (incl. about 10 s bundling) |
| CPU time | 117 s (3.0 cores busy) | 87 s (1.0 core busy on average) |
| Peak memory (whole tree) | **0.98 GB** | 1.78 GB |
| Output size / bitrate | **13.1 MB** / 7.3 Mbit/s | 19.4 MB / 10.9 Mbit/s |
| Held (identical) frames | 22 % (static holds) | 0 % (continuous motion) |
| Visual quality | Bordered archival scan on blurred bars; boxed title panel; static pie charts | Full-bleed graded plate with depth; title rises out of a defocused plate; diagram animates on the spoken words |

**Notes:**
- Remotion's parallelism is limited on this machine. One section measured 31.8 s with 1 worker,
  21.0 s with 2 and 17.3 s with 4; 6 workers fail on 4 cores. The GL backend (angle or swangle)
  made no difference.
- A first Remotion run with full-frame grain changing every frame produced **106 MB**. Grain is
  now subtle and changes every second frame.
- **Projected full video:** a 10-minute video takes about 50–55 min with Remotion and about
  25 min with FFmpeg on this box. A modest 4-core laptop is likely similar to slower. Both run
  unattended in the job queue.
- **Full-length check:** the entire 66.6 s edit plan, with placeholder images, rendered end to end
  at half resolution in 79 s.

**Recommendation:**
- Use Remotion for the finished cinematic cut when the licence condition in §2 is met.
- Keep FFmpeg for fast previews and as the fallback.

## 6. Setup on the Windows laptop (one time, free)

1. Install Node.js 22 LTS.
2. In `remotion\`, run `npm ci`.
3. Run `npx remotion browser ensure`. This downloads Chrome Headless Shell (about 100 MB) from
   Google or Remotion.

Everything else runs from the studio as before.

## 7. Next

- Optional CC0 cue sounds (whooshes on zoom-throughs, a page flutter) from a vetted CC0 library,
  registered in `assets.json`.
- Manim inserts for equation-heavy topics in future videos.
- Cache the webpack bundle between renders (saves about 10 s per render).

## Producing a final with Remotion

1. `remotion-render <project> --preview-voice`: a watermarked draft. No gates.
2. `remotion-render <project> --review`: the natural voice, watermarked. Needs the script, sources and assets
   approvals. It is for judging the recorded narration.
3. `remotion-render <project>`: the clean final. Needs every gate up to narration.
   - It writes `output/<project>.mp4`, `.srt` and `render_final.json`, the same names as the FFmpeg final.
   - The metadata lists every extra input (edit plan, image manifest, images) in `extra_inputs`, hashed in `inputs`.
   - So `qc` and `approve final` work unchanged, and they refuse if any of those files changes afterwards.
   - The visual-variety QC check is judged per shot (camera move, transition, kind).

## Sound effects

A plan may carry `"sfx": [{"file": "assets/sfx/whoosh.wav", "cue": {...}, "db": -14}]`. Each clip is
placed on its cue (any cue form the plan uses, plus an optional `offset`), mixed after the music
ducking and before loudness normalisation. Every file must be registered in `assets.json` with an
accepted licence and an unchanged sha256, or the render stops. `tools/make_sfx.py` synthesises the
studio's own effects with FFmpeg (no samples), registered as "Owned (generated in-house)".

## Animated (drawn) style: `AnimatedHook` (prototype)

A second composition, separate from `Documentary` (which is unchanged). Everything is drawn in code:
rough.js shapes draw themselves on with a pencil tip, with a slight wobble redrawn every 4 frames;
characters are our own (`remotion/src/animated/Characters.tsx`, yellow-scarf motif); kinetic
word-by-word subtitles; fast whip/punch/drop cuts; sound effects on each beat. Scene beats are read
from the narration's word timings, so re-narrating moves the animation with it.

Inputs (props): `{words: [{w, start, end, para}], duration, music?}`; public dir holds
`narration.wav`, `music.mp3`, `sfx/*`, and `fonts/` (Inter, Kalam).

Licences: rough.js MIT; Kalam font OFL 1.1 (@fontsource/kalam); sound effects from
soundza/soundkit, audio CC0 1.0 per its LICENSE-AUDIO (no per-sound creator named; keep that file
with the register entry); pencil scribble synthesised in-house; characters and drawings owned.
Rejected: ctskool/chase-animations (no licence); whiteboard tools needing AI line art or GPU models.
