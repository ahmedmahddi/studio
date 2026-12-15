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

Shorts (`the-stranger-you-will-become-short1` to `short4`): script, sources and assets approved; narration and final pending.

Pending: narration approval (Pluto narration generated 2026-12-15; the owner judges it in the review renders), final.
