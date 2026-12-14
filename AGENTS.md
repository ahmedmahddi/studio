# Instructions for coding agents (Codex, Claude Code)

* **Stack:** Python ≥3.10 with the standard library, Pillow (text cards/charts) and FFmpeg/ffprobe via
  `studio/util.run_ffmpeg`. numpy is allowed only in the sample generator. Ask before adding any other dependency.
  Network access goes through `studio/http.py` only (HTTPS, generic User-Agent, pacing, retries); the one
  exception is the TLS-verified FFmpeg segment fetch in `acquire._download_clip`.
* **Target machine:** a modest Windows laptop.
  * Use `pathlib` everywhere.
  * Run FFmpeg with `cwd=` and relative filenames whenever a path goes inside a filter graph. Windows drive letters break filter escaping.
  * Keep memory flat: work per scene or per chapter, and cache by content hash (`util.sha1`).
* **No paid services, no automatic charges, no automation of the ChatGPT or Claude web UIs.**
  Every external asset must be registered in `assets.json` with its source and licence, and `commercial_use: true`.
* **Never bypass or perform approval gates** (`cli.GATES`). Agents prepare; only the owner runs `approve`.
* **Never fall back to a preview voice for production** and never add a provider that can bill automatically
  (see docs/TTS.md). Secrets come from environment variables only, never files in the repo.
* **Licences:** only the categories in `studio/licensing.py` are accepted, and public-domain claims need a
  documented `rights_basis` (120-year creation date, author dead 70+ years, or US federal work). When unsure, reject.
  No identifiable modern people and no visible trademarks.
* **Credits:** every metered API call goes through `credits.guard()` before and `credits.record()` after.
  Never raise the caps in `credits.DEFAULTS` or `budget.json` without the owner's instruction.
* **Node is allowed only in `remotion/`** (optional backend). Every package is pinned exactly, `npm ci` with
  `ignore-scripts`; never `@latest`, never `npx create-*`, never a Remotion licence checkout or licence key.
  Python remains the orchestrator; Remotion only draws pictures (see docs/REMOTION.md).
* **Images:** conceptual visuals come from the owner's ChatGPT via `image_manifest.json` → brief → ZIP import.
  Never automate the ChatGPT interface.
* New stages go in `db.STAGES`, with a fingerprint in `Project.stage_hash`.
* **Project isolation:** a command touches only `projects/<id>/` and its own rows in `studio.db`.
* **Tests:** `python -m unittest discover tests` must pass. Add unit tests for timing and logic.
  For rendering changes, run the sample end to end:
  `python -m studio sample && python -m studio render voyager-golden-record --preview`
* Keep each change small and confined to one task spec, and update the README when you change the CLI.
