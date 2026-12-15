# Approval log: the-stranger-you-will-become

Approvals are enforced by `studio.db`, which is local and not in git. This file keeps the durable record.
On a fresh machine they must be re-recorded from the owner's words below; they are never invented.

| Date | Gate | Given by | Owner's words | Recorded as |
|---|---|---|---|---|
| 2026-12-14 | title package | owner (chat) | "Use title package A: The Stranger You Will Become." | selection only (not a gate) |
| 2026-12-14 | script, sources (revision 2.1, commit 6ad139f) | owner (chat) | "Yes I apporve" (answering "Do you approve the script and sources … at commit 6ad139f?") | `approve script` and `approve sources --by owner`, note quoting the message |
| 2026-12-15 | assets (all 75 images, commit 388e869) | owner (chat) | "approved for all of them you can start" (answering "Do you approve the 75 images, and may I start the edit plan and the Shorts setup?") | `approve assets --by owner`, note quoting the message |
| 2026-12-15 | assets re-confirmed (incl. James portrait); Shorts 1–4 script, sources, assets; narration authorised | owner (chat) | "yes approved all, start the narration" | `approve assets` (main) and `approve script/sources/assets` ×4 `--by owner`, note quoting the message; narration generated (not approved) |

**Note, 2026-12-15:** the edit plan adds the public-domain William James portrait (Notman, 1880; the same file and
register entry as in why-life-feels-shorter) to this project's licence register. Its storyboard item is G-08. The change to
`assets.json` marks the assets approval as changed. Re-confirmed by the owner (row above).

Shorts (`the-stranger-you-will-become-short1` to `short4`): script, sources, assets, narration and final approved (see below).

Owner rejected the Pluto narration and the pad music (2026-12-15): "it feels like a monologue or someone reading not speaking no emotions, and the song is irritating, there is a lot of pauses". Chosen fixes: spoken-style rewrite, voice audition (owner picked Sienna: "sienna and adapt to the emotions"), pace first, new music.

| 2026-12-15 | script (revision 2.2, spoken style) for the film and Shorts 1-4 | owner | "approved, start the narration with sienna and the music also, and add sound effects" |

Narrated with Sienna (Flux, paragraph takes, per-paragraph expressivity; ending at speed 0.9). The pad music was removed (owner: "the song is irritating") and 8 in-house synthesised sound effects were registered; this changes the assets fingerprint, so review renders wait for the owner's assets re-approval.

| 2026-12-15 | assets (pad removed, 8 sound effects added) for the film and Shorts 1-4 | owner | "approved, render the review videos" |

| 2026-12-15 | narration (Sienna, Flux) for the film and Shorts 1-4 | owner | "approved, fix short 3 and search for alternative for music" |

Music: score cut from Kevin MacLeod's "On the Passing of Time", "Clean Soul" and "Meditation Impromptu 02" (CC BY 4.0, archive.org item incompetech-music-archive-2022-a), registered with attribution; Shorts use excerpts of the same score. Short 3 now opens on a plain plate under its hook (the chart wipes in after it).

| 2026-12-15 | assets re-approval (main documentary score + four Shorts excerpts; Kevin MacLeod tracks, CC BY 4.0, attribution required) | owner (chat) | "no i approve of music" | approval explicitly given; GitHub durable record updated. Claude must sync this approval into the active local `studio.db` gate before rendering. |

Remotion licence: free licence for individuals, confirmed by the owner on 2026-12-14 ("3 c and its just me remotion", see projects/why-life-feels-shorter/APPROVALS.md). No licence key; no paid licence.

Owner in chat, 2026-12-15: "okay start the publishable files" (clean Remotion finals of the film and Shorts 1-4, then QC).

QC passed for all five publishable files on 2026-12-15: the film (`output/the-stranger-you-will-become.mp4`, 9:18, -14.3 LUFS, -1.9 dBTP) and Shorts 1-4 (`*_shorts.mp4`, checked with `qc --shorts`).

Final approved by the owner in chat, 2026-12-15: "approved, record the final approval". Recorded with `--by owner` for the film and Shorts 1-4; all five are ready_to_publish.

Description credit required on every upload (CC BY 4.0): see `deliverables/doc01-script-review/MUSIC_CREDITS.md`.
