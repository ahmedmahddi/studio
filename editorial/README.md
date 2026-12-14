# Editorial intelligence

This folder answers one question before any new film is produced: **which ideas have already proven that
people care about them, and which of those can we turn into an original, well-sourced 8–12 minute documentary?**

Substack articles are used as *demand signals and inspiration only*. Every concept here is researched
independently from primary and peer-reviewed sources, and the scenarios are our own.

## Files

| File | What it holds |
|---|---|
| `data/substack_all.json` | Every scanned post (9,590, de-duplicated; raw scan files are not committed) with public engagement and its lift over the publication's own baseline |
| `data/substack_baselines.json` | Per-publication baselines (median engagement of recent free posts) |
| `SUBSTACK_SIGNALS.md` | The shortlisted articles (30+), grouped by underlying idea, with engagement and lift |
| `YOUTUBE_COMPETITION.md` | Existing YouTube coverage and demand for each idea |
| `CONCEPTS.md` | Ten original documentary concepts with independent research and key sources |
| `RANKING.md` | Scoring matrix across six criteria, with the weights used |
| `RECOMMENDATIONS.md` | The three strongest candidates for 8–12 minute documentaries |
| `research/*.json` | Independent research per concept: verified quotes, caveats, story beats, YouTube searches |

Regenerate the reports: `python tools/editorial_signals.py` and `python tools/editorial_report.py`.

## Method

1. **Scan.** `tools/substack_scan.py` reads Substack's public category leaderboards (Science, Philosophy,
   History, Health & Wellness, Culture) and, for each publication, its author's recent free posts.
   Only public numbers are used: likes (reactions), comments and restacks.
2. **Normalise.** A big newsletter gets big numbers on everything, so raw counts mislead. Each post is
   compared with the **median engagement of the same publication's recent free posts** (its baseline).
   *Lift* = post engagement / baseline. A lift of 3 means three times that publication's typical post.
3. **Shortlist.** Posts in psychology, philosophy, neuroscience, science, history and human behaviour
   with high lift *and* meaningful absolute engagement are kept; news, politics, product and medical-advice
   posts are dropped because they don't make evergreen documentaries.
4. **Group by idea.** Articles are clustered by the underlying idea, not the headline.
5. **Check YouTube.** For each idea, existing videos and their reach are found through web search
   (titles, channels and the view counts that search results show). The YouTube Data API was not used:
   its key cannot be supplied through this environment's secure credential form, so view counts are
   approximate and incomplete. Treat competition notes as directional.
6. **Research independently.** Each concept is checked against primary or peer-reviewed sources;
   contested or weak findings are flagged, as in our other films.
7. **Score and rank.** See `RANKING.md`.

## Limits

- Substack's leaderboards favour paid-subscriber counts, so very large newsletters dominate; the lift
  measure corrects for size but only within the posts the public API returns (about the latest 50–100 per author).
- Engagement is not views. Likes, comments and restacks are the only public signals Substack exposes.
- Re-run the scan any time: `python tools/substack_scan.py --categories 134 114 18 355 96 --pages 3 --post-pages 2`.
