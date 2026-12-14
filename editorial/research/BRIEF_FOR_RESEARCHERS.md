# Research brief (shared by all research agents)

Goal: independently research a documentary concept for a faceless, cinematic, science-and-ideas YouTube
channel (8–12 minute films; painted illustrations; amber/slate palette; a recurring yellow-scarf character
seen only from behind). Substack articles only showed that people care about the idea; do NOT use them as
sources and do not copy their framing. Build the film from primary and peer-reviewed research.

For each concept write `editorial/research/<concept_id>.json` with exactly these keys:

{
  "concept_id": "...", "working_title": "...", "logline": "one sentence",
  "core_question": "...",
  "claims": [ {"text": "...", "citation": "Author (year). Title. Journal.", "doi_or_url": "...",
               "quote": "verbatim from the abstract/page you actually opened", "locator": "abstract / p. X",
               "status": "verified | secondary | unverified", "note": "sample size, replication status, caveats"} ],
  "replication_and_controversy": "what is contested, what failed to replicate, what must NOT be claimed",
  "story_beats": ["8-10 beats of an ORIGINAL 8-12 min narrative: hook, turns, payoff"],
  "visual_ideas": ["painted-illustration and info-graphic ideas; archival public-domain material if any (with Commons/LoC links)"],
  "youtube": {
    "queries": ["the searches you ran"],
    "videos": [{"title": "...", "channel": "...", "views": "as shown in search results, or 'unknown'",
                "published": "...", "url": "...", "angle": "how it covers the idea"}],
    "saturation": "low | medium | high",
    "gap": "what existing videos miss that our film could own"
  },
  "risks": ["scientific, legal, sensitivity or production risks"]
}

Rules:
- At least 6 claims per concept; at least 4 must be "verified" (the quote is from a page you opened:
  PubMed, Europe PMC, Crossref, PLOS, publisher abstract, psychclassics, archive.org, Wikimedia Commons).
  Allowed hosts in this sandbox include pubmed.ncbi.nlm.nih.gov, eutils.ncbi.nlm.nih.gov, www.ebi.ac.uk
  (Europe PMC REST: https://www.ebi.ac.uk/europepmc/webservices/rest/search?query=...&resultType=core&format=json),
  europepmc.org, journals.plos.org, api.crossref.org, archive.org, commons.wikimedia.org. substack.com and
  youtube.com cannot be fetched; for YouTube use WebSearch (e.g. queries with "youtube") and record what
  results show. Do not test other hosts or try to work around the network policy.
- Never invent numbers, quotes or view counts. If you could not confirm something, mark it.
- Flag famous findings that failed to replicate (e.g. ego depletion, power posing, Stanford Prison
  Experiment problems) rather than repeating them.
- No living private individuals as subjects; public scientists may be cited.
- Use a generic User-Agent; never include any personal information in requests.
- Write only inside editorial/research/. Do not touch any other file. Do not commit.
