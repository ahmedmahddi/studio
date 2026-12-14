# Instructions for coding agents (Codex, Claude Code)

* **Stack:** Python ≥3.10 using the standard library, plus FFmpeg/ffprobe through `studio/util.run_ffmpeg`.
  Do not add a dependency to the core pipeline without asking. Pillow and numpy are allowed only in generators.
* **Target machine:** a modest Windows laptop.
  * Use `pathlib` everywhere.
  * Run FFmpeg with `cwd=` and relative filenames whenever a path goes inside a filter graph. Windows drive letters break filter escaping.
  * Keep memory flat: work per scene or per chapter, and cache by content hash (`util.sha1`).
* **No paid services, no automatic charges, no automation of the ChatGPT or Claude web UIs.**
  Every external asset must be registered in `assets.json` with its source and licence, and `commercial_use: true`.
* **Never bypass approval gates** (`cli.GATES`). New stages go in `db.STAGES`, with a fingerprint in `Project.stage_hash`.
* **Project isolation:** a command touches only `projects/<id>/` and its own rows in `studio.db`.
* **Tests:** `python -m unittest discover tests` must pass. Add unit tests for timing and logic.
  For rendering changes, run the sample end to end:
  `python -m studio sample && python -m studio render voyager-golden-record --preview`
* Keep each change small and confined to one task spec, and update the README when you change the CLI.
