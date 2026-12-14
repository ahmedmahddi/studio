"""Documentary 01 preproduction: The Stranger You Will Become.

Writes, for projects/the-stranger-you-will-become:
  script.json          narration (by scene), claims per scene, fallback backgrounds
  sources.json         sources and claims with verbatim quotes and verification status
  storyboard.json      shot-by-shot plan (illustrations, archival, animated graphics, type, sound)
  image_manifest.json  ChatGPT image manifest (63 images in 7 batches of up to 10)

Re-run after editing; the owner approves script.json / sources.json, not this file.
"""
from __future__ import annotations

import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
P = ROOT / "projects" / "the-stranger-you-will-become"
RESEARCH = ROOT / "editorial" / "research" / "c01-person-you-become.json"
JAMES = "projects/why-life-feels-shorter/assets/visuals/s5_commons-file-houghton-2002m-44-james-by-notman-1880-jpg.jpg"


def dump(path: Path, obj) -> None:
    path.write_text(json.dumps(obj, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


# ============================================================================ SCRIPT ==
# One list of sentences per scene. Sentence indices are the cue points for shots below.
CHAPTERS = [
    ("s01", "Cold open", "The photograph", [], [
        "Find a photograph of yourself from ten years ago.",
        "Look closely at the face.",
        "You know that person completely: the songs they played too loud, the friend they were sure they would never lose, the future they had already decided on.",
        "And you know, with a strange kind of tenderness, how much of it turned out differently.",
        "Now try something harder.",
        "Picture yourself ten years from now.",
        "Most of us see someone familiar: the same tastes, the same values, the same self, only a little older.",
        "It feels like a reasonable guess.",
        "Research suggests that this guess may be less reliable than it feels, though, as we will see, the evidence is more complicated than it first appears.",
        "Around 1950, teachers in schools across Scotland rated some twelve hundred fourteen-year-olds on six qualities of character.",
        "More than sixty years later, researchers went looking for those children.",
        "What they found, and what they could not find, is the story of this film: the story of the stranger you will become.",
    ]),
    ("s02", "Chapter 1", "The end of history", ["c-eohi", "c-eohi-cost"], [
        "In 2013, three psychologists, Jordi Quoidbach, Daniel Gilbert and Timothy Wilson, published a short paper in the journal Science.",
        "They had asked more than nineteen thousand people, aged eighteen to sixty-eight, about change.",
        "Some described how much their personality, their values and their preferences had changed over the past ten years.",
        "Others predicted how much those same things would change over the next ten.",
        "Then the researchers lined the answers up, comparing what people of one age predicted with what people ten years older remembered.",
        "The pattern was the same at every age.",
        "Young, middle-aged and older people all believed they had changed a lot in the past, but would change relatively little in the future.",
        "The researchers gave it a name: the end of history illusion.",
        "Each of us, it seems, is standing at the moment when the story finally settles down.",
        "And the belief has a price.",
        "In the same paper, people were willing to overpay for future chances to indulge the tastes they held right now, as if the person collecting the reward would be exactly who they are today.",
        "History, in other words, always seems to end today.",
    ]),
    ("s03", "Chapter 2", "A trick of memory?", ["c-eohi-design", "c-eohi-dispute", "c-eohi-children", "c-eohi-culture"], [
        "But an honest film has to stop here and ask a hard question.",
        "Is it really an illusion?",
        "The 2013 study did not follow the same people for ten years.",
        "It compared one group's predictions with another group's memories, and memory is a storyteller.",
        "It may exaggerate how far we have travelled, just as surely as we underestimate the road ahead.",
        "Other researchers then surveyed the same people on three separate occasions, asking about their satisfaction with life, and challenged the original conclusion.",
        "The original authors replied, and the argument is still unresolved, partly because it turns on how change is measured: the 2013 study counted how much people changed, in any direction, not which way their lives were heading.",
        "Yet the basic pattern keeps reappearing.",
        "In 2024, a team found it in children as young as four, though, intriguingly, not when those children were asked about other people.",
        "It shows up across cultures, too, but its size varies: in one comparison it was larger among Americans than among Japanese participants.",
        "So the feeling is real, and widespread.",
        "What remains open is how wrong it is.",
        "To answer that, we need people who were actually followed, for years, and sometimes for decades.",
    ]),
    ("s04", "Chapter 3", "What actually changes", ["c-meanlevel", "c-rankorder", "c-james"], [
        "So psychologists did something slower: they followed the same people for years.",
        "In 2006, Brent Roberts and his colleagues brought together ninety-two of these long-running studies.",
        "On average, people did change, and in a surprisingly consistent direction.",
        "The averages show people growing more self-assured with other people, more organised and dependable, and less easily shaken, especially between twenty and forty.",
        "And it does not stop at forty: four of the six broad kinds of traits they tracked were still shifting in middle and old age.",
        "But averages can hide individual stories.",
        "So here is a second question: if you were more anxious than your friends at twenty, will you still be more anxious than them at sixty?",
        "In 2000, Roberts and Wendy DelVecchio brought together a hundred and fifty-two studies to find out.",
        "Picture a score that runs from zero, where there is no consistent relationship between earlier and later rankings, to one, where everyone keeps exactly the same place.",
        "Measured over gaps of about seven years, that score climbed from about 0.3 in childhood, to 0.5 at college age, to 0.6 at thirty.",
        "Then it levelled off, at roughly 0.7, between fifty and seventy: steadier, but never fixed.",
        "In 1890, the philosopher William James wrote that by the age of thirty, the character has set like plaster, and will never soften again.",
        "He was half right.",
        "We do settle as the years pass, but we never set completely, and the longer the gap, the more room there is to change.",
    ]),
    ("s05", "Chapter 4", "Sixty-three years", ["c-sms1947", "c-sixday", "c-harris2016", "c-harris-limits"], [
        "Which brings us back to Scotland.",
        "In 1947, more than seventy thousand Scottish schoolchildren, all born in 1936, sat the same test of mental ability.",
        "From them, researchers later drew a representative sample of one thousand two hundred and eight.",
        "Around the age of fourteen, their teachers rated each of them on six characteristics, including the stability of their moods and their conscientiousness.",
        "Then the records waited.",
        "In 2012, a team of psychologists traced as many of those pupils as they could.",
        "One hundred and seventy-four of them, now around seventy-seven years old, agreed to take part.",
        "They rated themselves on the same six characteristics, and each asked someone who knew them well to rate them too.",
        "Then the researchers laid the two portraits side by side: the teenager, as a teacher saw them, and the older adult, as they and someone close to them saw them now.",
        "In simple correlations, there was no significant stability, not for any of the six characteristics, across sixty-three years.",
        "Only a more careful model, one that allowed for the different people doing the rating, found a thread: stability of moods had held, and conscientiousness nearly had.",
        "It is tempting to say these people became strangers to their younger selves.",
        "The evidence does not go that far.",
        "Most of the original group could not be found, or did not take part.",
        "And a teacher's view of a fourteen-year-old is not the same instrument as an older person's view of themselves.",
        "The authors' own conclusion was careful: across a lifetime, personality stability seems generally quite low, but some parts of who we are in old age may still connect to who we were as children.",
        "Not a stranger, then, but something like a distant relative.",
    ]),
    ("s06", "Chapter 5", "Meeting the future self", ["c-fmri2009", "c-vr2011", "c-parfit", "c-continuity"], [
        "If the self drifts this much, why does the future version feel so fixed?",
        "Part of the answer may be that we hardly experience our future self as ourselves at all.",
        "In 2009, Hal Ersner-Hershfield and his colleagues scanned people's brains while they rated their present selves and their future selves.",
        "In some people, brain activity for the future self differed sharply from activity for the present self, in a region earlier research had linked to telling self from other.",
        "A week later, those were the people more likely to prefer smaller rewards now over larger rewards later.",
        "In a later set of four studies, people interacted with realistic, age-progressed renderings of their future selves, through immersive virtual reality and interactive decision aids.",
        "In every study, those who met their future selves became more willing to accept later rewards over immediate ones.",
        "Decades earlier, the philosopher Derek Parfit had argued that what links us to our future selves is psychological connection, which is a matter of degree, and which is nearly always weaker over long periods of time.",
        "Research on self-continuity echoes him: people feel less connected to selves that are further away in time, although that sense of continuity tends to be stronger in older age.",
        "So the end of history illusion may not be arrogance.",
        "It may be a failure of imagination.",
        "We can remember, in detail, the person we used to be.",
        "We cannot yet meet the person we will become.",
    ]),
    ("s07", "Chapter 6", "Room for a stranger", ["c-harris2016", "c-meanlevel"], [
        "Here is what the evidence, read carefully, seems to say.",
        "You are likely to change more than you expect, though perhaps less dramatically than the boldest headlines suggest.",
        "Some threads may run all the way through, like the weather of your moods.",
        "Others will fray, and be rewoven by years you cannot see from here.",
        "That is a quietly unsettling thought.",
        "The opinions you would defend tonight, the things you are certain you could never want, may one day belong to someone you would struggle to recognise.",
        "But it is also a kind of permission.",
        "The person in that photograph from ten years ago did not know you were coming.",
        "They made choices for a future they could not picture, and somehow, here you are.",
        "Someone is coming for you, too.",
        "They will inherit your promises and your mistakes, your habits and your half-finished plans.",
        "You cannot know them yet.",
        "But you can leave them room.",
        "Perhaps that is what the end of history illusion really hides: not that we stop changing, but that we are never quite finished being introduced to ourselves.",
        "Look at the photograph one more time.",
        "Then look ahead, into the fog, at the stranger who will one day look back at you.",
    ]),
]

INK, SLATE, EMBER = "#0e1116", "#1f2a36", "#2a1d18"

# ============================================================================ CLAIMS ==
RCLAIMS = json.loads(RESEARCH.read_text())["claims"]


def rc(prefix: str, n: int = 0) -> dict:
    return [c for c in RCLAIMS if c["citation"].startswith(prefix)][n]


def ev(c: dict, source: str) -> dict:
    return {"source": source, "quote": c["quote"], "locator": c.get("locator", "")}


SOURCES = [
    {"id": "quoidbach2013", "citation": "Quoidbach, J., Gilbert, D. T., & Wilson, T. D. (2013). The end of history illusion. Science, 339(6115), 96-98.", "doi": "10.1126/science.1229294", "url": "https://pubmed.ncbi.nlm.nih.gov/23288539/"},
    {"id": "harrisbusseri2019", "citation": "Harris, M. A., & Busseri, M. A. (2019). Is there an 'end of history illusion' for life satisfaction? Evidence from a three-wave longitudinal study. Journal of Research in Personality, 83, 103869.", "doi": "10.1016/j.jrp.2019.103869", "url": "https://doi.org/10.1016/j.jrp.2019.103869"},
    {"id": "sacchi2024", "citation": "Sacchi, A., Sah, J., Finlay, M., & Starmans, C. (2024). Forever young: The end of history illusion in children. Cognition, 105867.", "doi": "10.1016/j.cognition.2024.105867", "url": "https://pubmed.ncbi.nlm.nih.gov/38954903/"},
    {"id": "haas2022", "citation": "Haas, B. W., & Omura, K. (2022). Cultural differences in susceptibility to the end of history illusion. Personality and Social Psychology Bulletin.", "doi": "10.1177/01461672211036873", "url": "https://pubmed.ncbi.nlm.nih.gov/34384297/"},
    {"id": "roberts2006", "citation": "Roberts, B. W., Walton, K. E., & Viechtbauer, W. (2006). Patterns of mean-level change in personality traits across the life course: a meta-analysis of longitudinal studies. Psychological Bulletin, 132(1), 1-25.", "doi": "10.1037/0033-2909.132.1.1", "url": "https://pubmed.ncbi.nlm.nih.gov/16435954/"},
    {"id": "roberts2000", "citation": "Roberts, B. W., & DelVecchio, W. F. (2000). The rank-order consistency of personality traits from childhood to old age: a quantitative review of longitudinal studies. Psychological Bulletin, 126(1), 3-25.", "doi": "10.1037/0033-2909.126.1.3", "url": "https://pubmed.ncbi.nlm.nih.gov/10668348/"},
    {"id": "james1890", "citation": "James, W. (1890). The Principles of Psychology, Chapter IV 'Habit'. Classics in the History of Psychology edition (public domain).", "url": "https://psychclassics.yorku.ca/James/Principles/prin4.htm"},
    {"id": "harris2016", "citation": "Harris, M. A., Brett, C. E., Johnson, W., & Deary, I. J. (2016). Personality stability from age 14 to age 77 years. Psychology and Aging, 31(8), 862-874.", "doi": "10.1037/pag0000133", "url": "https://pubmed.ncbi.nlm.nih.gov/27929341/"},
    {"id": "sixday2018", "citation": "A study of the 6-Day Sample of the Scottish Mental Survey 1947 (2018). Educational and Psychological Measurement (abstract describes the sample).", "doi": "10.1177/0013164417736092", "url": "https://doi.org/10.1177/0013164417736092"},
    {"id": "hershfield2009", "citation": "Ersner-Hershfield, H., Wimmer, G. E., & Knutson, B. (2009). Saving for the future self: neural measures of future self-continuity predict temporal discounting. Social Cognitive and Affective Neuroscience, 4(1), 85-92.", "doi": "10.1093/scan/nsn042", "url": "https://doi.org/10.1093/scan/nsn042"},
    {"id": "hershfield2011", "citation": "Hershfield, H. E., Goldstein, D. G., Sharpe, W. F., Fox, J., Yeykelis, L., Carstensen, L. L., & Bailenson, J. N. (2011). Increasing saving behavior through age-progressed renderings of the future self. Journal of Marketing Research, 48(SPL), S23-S37.", "doi": "10.1509/jmkr.48.spl.s23", "url": "https://doi.org/10.1509/jmkr.48.spl.s23"},
    {"id": "parfit1971", "citation": "Parfit, D. (1971). Personal Identity. The Philosophical Review, 80(1), 3-27.", "doi": "10.2307/2184309", "url": "https://doi.org/10.2307/2184309"},
    {"id": "parfit1984", "citation": "Parfit, D. (1984). Reasons and Persons. Oxford University Press. Quoted verbatim in Heilmann, C. (2017). Values in time discounting. Science and Engineering Ethics, 23(5), 1333-1349.", "doi": "10.1007/s11948-017-9950-y", "url": "https://europepmc.org/article/PMC/PMC5636865"},
    {"id": "parfit2007", "citation": "Parfit, D. (2007). Quoted verbatim in Wagner, N. F., & Northoff, G. (2014). Habits: bridging the gap between personhood and personal identity. Frontiers in Human Neuroscience, 8, 330.", "doi": "10.3389/fnhum.2014.00330", "url": "https://europepmc.org/article/PMC/PMC4033202"},
    {"id": "foad2021", "citation": "Foad, C. M. G., Maio, G. R., & Hanel, P. H. P. (2021). Perceptions of values over time and why they matter. Journal of Personality, 89(4), 689-705.", "doi": "10.1111/jopy.12608", "url": "https://europepmc.org/article/PMC/PMC8518993"},
    {"id": "obrien2026", "citation": "O'Brien, E. (2026). One's actions 'aging poorly': An integrative egocentric framework for understanding impression management errors and the challenge of temporal impression management. Personality and Social Psychology Review, 30(2), 216-246.", "doi": "10.1177/10888683251362280", "url": "https://europepmc.org/article/PMC/PMC13018263"},
    {"id": "quoidbach2020", "citation": "Quoidbach, J., Gilbert, D. T., & Wilson, T. D. (2020). Your life satisfaction will change more than you think: A comment on Harris and Busseri (2019). Journal of Research in Personality.", "doi": "10.1016/j.jrp.2020.103937", "url": "https://doi.org/10.1016/j.jrp.2020.103937"},
    {"id": "busseriharris2020", "citation": "Busseri, M. A., & Harris, M. A. (2020). Life satisfaction and the 'end of history illusion': A reply to Quoidbach, Gilbert, and Wilson (2020). Journal of Research in Personality, 88, 104013.", "doi": "10.1016/j.jrp.2020.104013", "url": "https://doi.org/10.1016/j.jrp.2020.104013"},
    {"id": "lu2023", "citation": "Lu, Y., Gerstorf, D., & Löckenhoff, C. E. (2023). Age differences in self-continuity in Germany and the United States. Journals of Gerontology: Series B.", "doi": "10.1093/geronb/gbad002", "url": "https://pubmed.ncbi.nlm.nih.gov/36617791/"},
]

ORCH = "orchestrator (Claude) re-read the abstract or page; see verified_by"
SUB = "research subagent (Claude) matched the quote against the opened abstract (editorial/research/c01-person-you-become.json)"
CLAIMS = [
    {"id": "c-eohi", "text": "In a 2013 study of more than 19,000 people aged 18 to 68, people of all ages reported large past change but predicted relatively little future change: the end of history illusion.",
     "evidence": [ev(rc("Quoidbach, J., Gilbert, D. T., & Wilson, T. D. (2013)", 0), "quoidbach2013")], "status": "verified", "verified_by": SUB,
     "caveat": "Narrate as reported/predicted change; no effect sizes are narrated."},
    {"id": "c-eohi-cost", "text": "The same paper reports that people overpaid for future opportunities to indulge their current preferences.",
     "evidence": [ev(rc("Quoidbach, J., Gilbert, D. T., & Wilson, T. D. (2013)", 1), "quoidbach2013")], "status": "verified", "verified_by": SUB,
     "caveat": "The often-retold concert-ticket dollar amounts were NOT verified and are not narrated."},
    {"id": "c-eohi-design", "text": "The 2013 study asked people either to report past change or to predict future change (no one did both across past, present and future) and compared predicted change with the change recalled by people who had already reached that point.",
     "evidence": [{"source": "quoidbach2013", "quote": "asked them to report how much they had changed in the past decade and/or to predict how much they would change in the next decade.", "locator": "abstract"},
                  {"source": "foad2021", "quote": "(no participants assessed past, present, and future simultaneously)", "locator": "section 1.2, describing Quoidbach et al. (2013)"},
                  {"source": "obrien2026", "quote": "people underestimate how much more their personalities could still change over time, relative to how much they recall their personalities having changed to the same point.", "locator": "section on actors over-assuming present-future similarity"}],
     "status": "verified", "verified_by": "orchestrator (Claude) matched each sentence in the Europe PMC abstract or open-access full text",
     "caveat": "Narrated as 'did not follow the same people for ten years' and 'compared one group's predictions with another group's memories'."},
    {"id": "c-eohi-dispute", "text": "A three-wave longitudinal study of life satisfaction asked whether there is an end-of-history illusion for life satisfaction; the original authors replied that life satisfaction will change more than people think; the first authors replied again. The 2013 analyses used absolute (direction-free) change.",
     "evidence": [{"source": "harrisbusseri2019", "quote": "Is there an 'end of history illusion' for life satisfaction? Evidence from a three-wave longitudinal study", "locator": "article title (Crossref)"},
                  {"source": "quoidbach2020", "quote": "Your life satisfaction will change more than you think: A comment on Harris and Busseri (2019)", "locator": "article title (Crossref)"},
                  {"source": "busseriharris2020", "quote": "Life satisfaction and the 'end of history illusion': A reply to Quoidbach, Gilbert, and Wilson (2020)", "locator": "article title (Crossref)"},
                  {"source": "foad2021", "quote": "because only absolute changes between past-present or present-future were analyzed, this research offers an interesting overview of how people view aspects of their selves as temporally fluid, but it does not provide detail on how those values interact over time, the direction of change", "locator": "section 1.2"}],
     "status": "verified", "verified_by": "orchestrator (Claude): titles from Crossref; the method sentence matched in the open-access full text of Foad, Maio & Hanel (2021)",
     "caveat": "The full text of the 2019-2020 exchange is paywalled and was not read. The narration therefore says only that the argument is unresolved and 'partly' turns on measurement, which the exchange's framing (magnitude of change) and the 2013 method (absolute change only) support; it does not summarise either side's statistics."},
    {"id": "c-eohi-children", "text": "The pattern appears in children aged 4 to 11, but not when they judge other people.",
     "evidence": [ev(rc("Sacchi"), "sacchi2024")], "status": "verified", "verified_by": SUB},
    {"id": "c-eohi-culture", "text": "The size of the illusion varies across cultures: larger among U.S. than Japanese participants in one comparison.",
     "evidence": [ev(rc("Haas"), "haas2022")], "status": "verified", "verified_by": SUB},
    {"id": "c-meanlevel", "text": "A meta-analysis of 92 longitudinal samples found people on average become more socially dominant, conscientious and emotionally stable, especially from 20 to 40, and 4 of 6 trait categories changed in middle and old age.",
     "evidence": [ev(rc("Roberts, B. W., Walton"), "roberts2006"),
                  {"source": "roberts2006", "quote": "Of the 6 trait categories, 4 demonstrated significant change in middle and old age.", "locator": "abstract"}],
     "status": "verified", "verified_by": SUB, "caveat": "Average (mean-level) change, not every individual. Plain-language mapping used in narration: social dominance = more self-assured with other people; conscientiousness = more organised and dependable; emotional stability = less easily shaken. The technical terms appear on screen."},
    {"id": "c-rankorder", "text": "Across 152 longitudinal studies, rank-order consistency of traits rose from .31 in childhood to .54 in college and .64 at 30, plateauing near .74 between 50 and 70 (interval held at 6.7 years).",
     "evidence": [ev(rc("Roberts, B. W., & DelVecchio"), "roberts2000")], "status": "verified", "verified_by": SUB,
     "caveat": "Narration rounds to 0.3, 0.5, 0.6 and roughly 0.7; the on-screen chart shows the exact values. The zero-to-one description is a plain-language gloss of a rank-order correlation (0 = no consistent relationship between earlier and later rankings; 1 = identical order)."},
    {"id": "c-james", "text": "William James wrote in 1890 that by thirty the character has set like plaster.",
     "evidence": [{"source": "james1890", "quote": "It is well for the world that in most of us, by the age of thirty, the character has set like plaster, and will never soften again.", "locator": "Ch. IV, p. 121"}],
     "status": "verified", "verified_by": "orchestrator (Claude) fetched the page and matched the sentence"},
    {"id": "c-sms1947", "text": "The Scottish Mental Survey 1947 tested 70,805 Scottish schoolchildren born in 1936; the 6-Day Sample is a representative subsample of 1,208.",
     "evidence": [{"source": "sixday2018", "quote": "the 6-Day Sample, a representative subsample of 1,208 from the Scottish Mental Survey 1947 of cognitive ability in 1936-born Scottish schoolchildren (70,805).", "locator": "abstract"}],
     "status": "verified", "verified_by": "orchestrator (Claude) matched the sentence in the Europe PMC abstract"},
    {"id": "c-sixday", "text": "The 6-Day Sample were rated by their teachers on six personality characteristics at around age 14; in 2012 the researchers traced as many as possible and 174 took part at about 77, rating themselves and asking someone who knew them well to rate them.",
     "evidence": [{"source": "harris2016", "quote": "The 6-Day Sample (N = 1,208) were rated on six personality characteristics by their teachers at around age 14. In 2012, the authors traced as many of these participants as possible and invited them to take part in a follow-up study. Those who agreed (N = 174) completed a questionnaire booklet at age 77 years, which included rating themselves and asking someone who knew them well to rate them on the same 6 characteristics on which they were rated in adolescence.", "locator": "abstract"}],
     "status": "verified", "verified_by": "orchestrator (Claude) re-read the Europe PMC abstract",
     "caveat": "'Around 1950' in the cold open is inferred: born 1936, rated at about 14."},
    {"id": "c-harris2016", "text": "Simple correlations showed no significant 63-year stability for any of the six characteristics; a rater-controlled model found significant stability for Stability of Moods and near-significant stability for Conscientiousness; the authors conclude lifelong stability is generally quite low but some aspects may relate.",
     "evidence": [ev(rc("Harris, M. A., Brett"), "harris2016"),
                  {"source": "harris2016", "quote": "Results suggest that lifelong differential stability of personality is generally quite low, but that some aspects of personality in older age may relate to personality in childhood.", "locator": "abstract"}],
     "status": "verified", "verified_by": "orchestrator (Claude) re-read the Europe PMC abstract"},
    {"id": "c-harris-limits", "text": "Limits: 174 of 1,208 took part at follow-up; teachers rated at 14 while the participant and someone close rated at 77.",
     "evidence": [{"source": "harris2016", "quote": "Those who agreed (N = 174) completed a questionnaire booklet at age 77 years, which included rating themselves and asking someone who knew them well to rate them", "locator": "abstract"}],
     "status": "verified", "verified_by": "orchestrator (Claude) re-read the Europe PMC abstract"},
    {"id": "c-fmri2009", "text": "In an fMRI study, individual differences in rostral anterior cingulate activation when rating the current versus the future self predicted temporal discounting measured a week later; prior work links this region to self-versus-other judgements.",
     "evidence": [{"source": "hershfield2009", "quote": "we predicted and found not only individual differences in rACC activation while rating the current vs future self, but also that individual differences in current vs future self activation predicted temporal discounting assessed behaviorally a week after scanning.", "locator": "abstract"},
                  {"source": "hershfield2009", "quote": "previous research indicates that self- vs other-judgments elicit activation in the rostral anterior cingulate (rACC).", "locator": "abstract"}],
     "status": "verified", "verified_by": "orchestrator (Claude) matched both sentences in the Europe PMC abstract",
     "caveat": "Small neuroimaging study; narrated as 'in some people', with no claim that the future self 'is' a stranger to the brain."},
    {"id": "c-vr2011", "text": "In four studies, participants interacted with realistic age-progressed renderings of their future selves using immersive virtual reality hardware and interactive decision aids; in all cases they became more likely to accept later monetary rewards over immediate ones.",
     "evidence": [{"source": "hershfield2011", "quote": "In four studies, participants interacted with realistic computer renderings of their future selves using immersive virtual reality hardware and interactive decision aids.", "locator": "abstract"},
                  {"source": "hershfield2011", "quote": "In all cases, those who interacted with virtual future selves exhibited an increased tendency to accept later monetary rewards over immediate ones.", "locator": "abstract"}],
     "status": "verified", "verified_by": "orchestrator (Claude) matched both sentences in the Europe PMC abstract"},
    {"id": "c-parfit", "text": "Derek Parfit argued that psychological connectedness is a matter of degree and is nearly always weaker over long periods; he developed the view from 'Personal Identity' (1971) to 'Reasons and Persons' (1984).",
     "evidence": [{"source": "parfit1984", "quote": "My concern for my future may correspond to the degree of connectedness between me now and myself in the future ... since connectedness is nearly always weaker over long periods, I can rationally care less about my further future.", "locator": "Reasons and Persons (1984), quoted verbatim in Heilmann (2017), Science and Engineering Ethics"},
                  {"source": "parfit2007", "quote": "These relations together constitute what I call psychological connectedness, which is a matter of degree.", "locator": "Parfit (2007, p. 6), quoted verbatim in Wagner & Northoff (2014), Frontiers in Human Neuroscience"},
                  {"source": "hershfield2011", "quote": "In line with thinkers who have suggested that people may fail, through a lack of belief or imagination, to identify with their future selves (Parfit 1971; Schelling 1984)", "locator": "abstract"}],
     "status": "verified", "verified_by": "orchestrator (Claude) matched Parfit's own words as quoted in two open-access peer-reviewed articles (Europe PMC full text)",
     "caveat": "Parfit's words are taken from verbatim quotations in peer-reviewed articles, not from the books themselves. The narration paraphrases them closely ('a matter of degree', 'nearly always weaker over long periods')."},
    {"id": "c-continuity", "text": "Self-continuity is higher in older age and decreases with distance from the present.",
     "evidence": [ev(rc("Lu, Y."), "lu2023")], "status": "verified", "verified_by": SUB},
]

# ======================================================================== CHARACTERS ==
IDENT = {
    "name": "Lantern of Memory: The Stranger You Will Become",
    "logline": "A life seen as one long walk into fog: the past is lit in warm amber and crowded with detail; the future is soft slate-grey mist with a single figure waiting in it.",
    "style": "Cinematic painted illustration in the manner of a hand-painted film matte painting: soft gouache and oil textures, visible but fine brushwork, gentle film grain, shallow depth of field, anamorphic-style soft highlights, restrained realism (not cartoon, not anime, not photoreal). Calm, contemplative, premium documentary mood.",
    "palette": [
        {"name": "Lantern amber", "hex": "#E8A33D", "use": "the remembered past, warmth, the scarf, the one golden thread"},
        {"name": "Ember", "hex": "#B5532E", "use": "deep warm shadows, lamplight interiors"},
        {"name": "Parchment", "hex": "#F2E6CF", "use": "paper, photographs, highlights"},
        {"name": "Routine slate", "hex": "#5B6B7A", "use": "the imagined future, institutions, records"},
        {"name": "Fog", "hex": "#A9B4BE", "use": "the future, distance, mist"},
        {"name": "Night ink", "hex": "#0E1116", "use": "deep backgrounds, vignettes"},
    ],
    "characters": {
        "adult": "THE ADULT: the channel's recurring figure, about forty-five, seen only from behind, in silhouette or in three-quarter rear view; average build, short dark hair, charcoal wool coat, and a mustard-yellow scarf (colour #E8A33D). Face never visible. When described as 'ten years younger', the same person at about thirty-five with fuller dark hair, a lighter brown jacket and the same mustard scarf.",
        "elder": "THE ELDER: the same person at about seventy-five, seen only from behind or as a soft silhouette in mist; slightly stooped, silver hair, long grey coat, and the same mustard-yellow scarf, now faded towards #C9A25A. Face never visible.",
        "child": "THE CHILD: the same person at about nine, seen only from behind or far away, wearing a faded yellow sun hat (#E8A33D) and a white summer shirt. Face never visible.",
        "pupil": "THE PUPIL: a fictional Scottish fourteen-year-old in about 1950, seen only from behind or as a small figure; grey wool school blazer, short hair, and a hand-knitted mustard-yellow scarf (#E8A33D). A dramatised stand-in, not any real person. Face never visible.",
    },
    "motifs": [
        "Amber = the remembered past (detailed, warm, crowded); slate fog = the imagined future (smooth, sparse).",
        "The mustard scarf links the pupil, the child, the adult and the elder: the same yellow in every era.",
        "Threads: a single golden thread for what persists (stability of moods); frayed grey threads for what does not.",
        "The photograph from ten years ago opens and closes the film (bookend, same hands, same angle).",
        "Fog always lies ahead of a walking figure, never behind.",
    ],
    "rules": [
        "No text, letters, numbers, logos, signatures or watermarks anywhere in the image (papers, ledgers, screens, signs and tickets are blank or show only illegible marks).",
        "No real or recognisable people, no celebrities, no brand names or trademarks, no copyrighted characters.",
        "Do not imitate the style of any named living artist or studio.",
        "Faces are never shown in detail: people are seen from behind, in silhouette, or too small to identify.",
        "Keep the main subject inside the central 16:9 band (leave the top and bottom 80 px free of anything important).",
        "Leave calm negative space where the shot notes say text will be placed.",
        "Historical scenes are fictional reconstructions: no real school names, uniform crests, forms or records.",
    ],
}

CAM = {"eye35": "Eye level, 35 mm lens feel.", "behind35": "Behind and slightly above the figure, 35 mm lens feel.",
       "wide24": "Wide, eye level, 24 mm lens feel.", "macro": "Close-up, 85 mm macro feel, shallow depth of field.",
       "high": "High angle looking down, 35 mm lens feel.", "low": "Low angle looking up, 28 mm lens feel."}
LIGHT = {"lamp": "A single warm lamp; deep ember shadows; dust in the light.",
         "dusk": "Cool blue-slate dusk from the window with one small warm practical light; the scarf is the only strong yellow.",
         "gold": "Low golden-hour sun, long shadows, warm amber highlights, cool blue-grey shadows.",
         "fog": "Soft diffuse fog light, slate and pale grey; any warmth comes only from the scarf.",
         "class": "Pale northern daylight through tall windows; chalk dust in the air; muted slate and parchment tones.",
         "archive": "Cool overhead light, slate shelving, a single shaft of warm light across the dust."}


def shot(code, scene, sent, purpose, prompt, comp, cam, light, depth, move, t_in, t_out, *, text=None, offset=0.0,
         role="plate", transparent=False, parallax=None, match=None, hold=None):
    slug = re.sub(r"[^a-z0-9]+", "_", purpose.split(":")[0].lower()).strip("_")[:28].rstrip("_")
    s = {"code": code, "file": f"{code.lower().replace('-', '')}_{slug}.png",
         "scene": scene, "cue": {"sentence": sent, "offset": offset}, "role": role, "transparent": transparent,
         "aspect": "3:2 landscape", "size": "1536x1024", "required": role != "thumbnail", "purpose": purpose,
         "scene_prompt": prompt, "composition": comp, "camera_angle": CAM.get(cam, cam), "lighting": LIGHT.get(light, light),
         "layers": dict(zip(("foreground", "midground", "background"), depth)), "camera_move": move,
         "transition": {"in": t_in, "out": t_out}}
    if text:
        s["text_space"] = text
    if parallax:
        s["parallax"] = parallax
    if match:
        s["match_cut"] = match
    if hold:
        s["hold"] = hold
    return s


SHOTS = [
    # ---------------------------------------------------------------- s01 cold open
    shot("SY-01", "s01", 0, "Photograph in hands: the hook", "Close-up of THE ADULT's hands, seen over the shoulder, holding a slightly creased photograph at a wooden table. The photograph shows THE ADULT ten years younger, from behind, laughing with friends at a summer evening gathering strung with warm lights. A cup of tea and reading glasses beside it.",
         "The photograph fills the centre third; the hands enter from lower left and lower right; the table edge along the bottom.", "macro", "lamp",
         ("hands and photograph", "table, cup, glasses", "dark room"), "Pull-out reveal: from tight on the photograph (1.35) to the hands and table (1.03), then hold.", "first frame, music present from frame one", "push into the photograph: zoom-through to SY-02",
         match="SY-57 repeats this exact framing in morning light"),
    shot("SY-02", "s01", 2, "Inside the photograph: songs too loud", "THE ADULT ten years younger, seen from behind, in a small crowd of friends at an open-air summer concert at dusk, arms raised, a warm stage glow far ahead, festoon lights overhead. The image has the soft edges and faint grain of a printed photograph come to life.",
         "The younger adult is left of centre, friends around; stage glow upper right.", "behind35", "gold",
         ("raised arms, festoon lights", "friends and the younger adult", "stage glow and evening sky"), "Slow drift right (2% of width) with the lights moving faster (2.5D).", "zoom-through from SY-01", "film dissolve to SY-03"),
    shot("SY-03", "s01", 2, "The friend you would never lose", "THE ADULT ten years younger on a railway platform at golden hour, seen from behind, hugging a friend goodbye beside an old green train; luggage at their feet.",
         "The two figures right of centre; the train recedes to the left vanishing point.", "eye35", "gold",
         ("luggage", "the two figures", "train and platform canopy"), "Slow push-in (1.00 to 1.06).", "film dissolve", "film dissolve to SY-04", offset=5.5),
    shot("SY-04", "s01", 3, "Back to the present: tenderness", "THE ADULT now, standing at a tall window at dusk, seen from behind, the photograph resting face-up on the windowsill. Outside, a quiet terraced street with a few lit windows.",
         "The adult left third, window frame centre, the photograph a small bright rectangle on the sill.", "behind35", "dusk",
         ("windowsill and photograph", "the adult", "street at dusk"), "Locked with a 1% drift: a deliberate 8 s hold.", "film dissolve", "cut to SY-05", hold="8 s intentional hold on 'tenderness'"),
    shot("SY-05", "s01", 4, "The fogged mirror: the future self", "THE ADULT seen from behind standing before a tall antique mirror in a dim hallway. The mirror glass is fogged; in it stands a soft, older silhouette, THE ELDER, barely readable, wearing the same scarf. No faces anywhere.",
         "Mirror centre; the adult's back lower left, out of focus; the silhouette inside the mirror at the same height.", "behind35", "fog",
         ("the adult's shoulder (soft)", "mirror frame", "the fogged silhouette inside the glass"), "Slow push into the mirror (1.00 to 1.10).", "cut on 'Now try something harder'", "film dissolve to SY-06",
         parallax={"layer": "foreground", "depth": 0.6, "pairs_with": "mirror plate"}),
    shot("SY-06", "s01", 7, "The road ahead looks like today", "THE ADULT walking away from camera along a straight country road that runs into thick pale fog; the verges and trees nearest the camera are rich with detail and warm light, the road ahead is smooth, featureless and grey.",
         "Road from bottom centre to the vanishing point; the figure small, a third of the way up.", "behind35", "fog",
         ("detailed verge and wildflowers", "the adult on the road", "fog bank"), "Slow forward dolly (1.00 to 1.12).", "film dissolve", "film dissolve to SY-07",
         text="The fog above the road can hold a caption."),
    shot("SY-07", "s01", 9, "Scotland, around 1950", "A plain stone-built Scottish secondary-school classroom around 1950: rows of wooden desks with inkwells, pupils seen only from behind in grey wool blazers, tall windows, a blackboard wiped blank. One pupil in the third row, THE PUPIL, wears a hand-knitted mustard-yellow scarf.",
         "Rows recede towards the blackboard; THE PUPIL centre-right in the third row; teacher's desk at the front left.", "wide24", "class",
         ("back-row desk edges", "pupils", "blackboard and windows"), "Slow lateral truck right (3% of width).", "film dissolve", "cut to SY-08"),
    shot("SY-08", "s01", 10, "The teacher's ledger", "Close-up of a teacher's hand in a tweed sleeve holding a fountain pen over a large ruled ledger: six narrow columns of small ink ticks and marks beside blank name lines; an inkwell and blotting paper. No legible writing at all.",
         "Ledger diagonal across the frame; pen nib at the centre; the six columns visible.", "macro", "class",
         ("pen and hand", "ledger columns", "desk surface"), "Very slow push-in on the nib (1.00 to 1.05).", "cut from SY-07", "film dissolve to SY-09"),
    shot("SY-09", "s01", 11, "The records wait: title card plate", "An archive room: a single cardboard box on a long slate-grey metal shelf, lit by one shaft of warm light through a high window; dust drifting; rows of identical boxes receding into shadow.",
         "The lit box centre; shelves recede to the right; calm dark space upper half for the title.", "eye35", "archive",
         ("dust motes", "the lit box", "receding shelves"), "Slow pull-back (1.10 to 1.00) as the title lands; 10 s hold.", "film dissolve", "fade to black, then chapter card",
         text="Upper half holds the film title 'THE STRANGER YOU WILL BECOME'.", hold="title hold 4 s after the last sentence"),
    # ---------------------------------------------------------------- s02 chapter 1
    shot("SY-10", "s02", 0, "Chapter 1 plate: the last empty frame", "A long, quiet museum gallery of painted portraits receding in a row; every frame holds a softly lit landscape of a different era of a life (childhood shore, school, city, family table), and the very last frame at the end of the gallery is empty, lit by a warm spot. No people, no faces in the paintings.",
         "One-point perspective down the gallery; the empty frame at the vanishing point.", "wide24", "lamp",
         ("gallery bench", "frames on the walls", "the empty last frame"), "Slow forward dolly toward the empty frame.", "fade up from black", "film dissolve to SY-11",
         text="The centre of the floor holds the chapter title."),
    shot("SY-11", "s02", 1, "Nineteen thousand people", "A wide night view over a sprawling city from a hill: thousands of tiny lit windows, each a small amber point, spreading to the horizon under a slate sky.",
         "City fills the lower two-thirds; sky upper third for a counter.", "high", "dusk",
         ("dark hilltop grass", "city lights", "horizon and sky"), "Slow pan left to right.", "film dissolve", "cut to SY-12",
         text="Upper third holds '19,000+ people · ages 18 to 68'."),
    shot("SY-12", "s02", 2, "Looking back: a long lit road", "THE ADULT standing on a hilltop at dusk, seen from behind but turned to look back over the shoulder at the way they came: a long winding path behind them crowded with dozens of warm lanterns, small scenes of a life glowing along it (a school, a first flat, a wedding table, a hospital window).",
         "The adult right third; the lit path winds from far left into the distance.", "behind35", "gold",
         ("grass tufts", "the adult", "the long lit path"), "Slow pan left along the path.", "cut", "match cut to SY-13 (same hilltop, reversed)",
         match="SY-13: same hilltop and figure position, facing the other way", text="Lower left holds the label 'Remembered change'."),
    shot("SY-13", "s02", 3, "Looking forward: a short grey road", "The same hilltop and THE ADULT in the same position, now facing forward: ahead, a short straight path with only two or three dim lanterns before it disappears into flat slate-grey mist.",
         "Mirror of SY-12: the adult in the left third, the short path running right into fog.", "behind35", "fog",
         ("grass tufts", "the adult", "short path into mist"), "Locked, 1% drift.", "match cut from SY-12", "film dissolve to SY-14",
         match="SY-12", text="Lower right holds the label 'Predicted change'."),
    shot("SY-14", "s02", 5, "Every age looks back", "Three figures of different ages seen from behind on a long ridge at sunset: a man of about twenty, a woman of about forty-five, a man of about seventy with a cane, each standing apart and each looking back over a long, bright valley behind them.",
         "The three spaced across the ridge on the lower third; the bright valley fills the left.", "wide24", "gold",
         ("ridge grass", "three figures", "valley and sunset"), "Slow lateral truck from right to left.", "film dissolve", "film dissolve to SY-15"),
    shot("SY-15", "s02", 7, "The story settles down", "An old theatre just after the final curtain: the heavy red-brown curtain down, house lights coming up warm, rows of empty seats, a single small figure, THE ADULT, still seated in the stalls, seen from behind.",
         "Curtain fills the top half; the adult small, centre, in the stalls.", "behind35", "lamp",
         ("seat backs", "the adult", "curtain and stage"), "Slow push-in (1.00 to 1.06).", "film dissolve", "cut to SY-16"),
    shot("SY-16", "s02", 9, "Paying for the future", "A small old-fashioned ticket kiosk at night on a rainy street, warm light inside; THE ADULT at the window from behind, sliding coins across the counter for a blank ticket; reflections in the wet pavement.",
         "Kiosk window centre-right; the adult left of it; wet street reflections across the bottom.", "eye35", "dusk",
         ("wet pavement reflections", "the adult and kiosk", "dark street"), "Slow push-in (1.00 to 1.07).", "cut", "film dissolve to SY-17"),
    shot("SY-17", "s02", 11, "You are here: the map ends today", "A large hand-drawn map on a wooden table under lamplight: a winding road drawn in rich detail from the lower left, ending at a single brass pin; beyond the pin the paper is blank. A compass and dividers rest nearby. No writing on the map.",
         "Top-down; road enters lower left, pin at centre; blank paper fills the upper right.", "high", "lamp",
         ("dividers and compass", "map road and pin", "blank paper"), "Slow push towards the pin (1.00 to 1.10); 8 s hold.", "film dissolve", "fade through black to chapter 2",
         hold="end-of-chapter hold"),
    # ---------------------------------------------------------------- s03 chapter 2
    shot("SY-18", "s03", 0, "Chapter 2 plate: the darkroom", "A small photographic darkroom lit by an amber safelight: prints hanging on a line, one print in a developing tray only half-developed, its image still emerging. No people, no faces in the prints (landscapes only).",
         "The tray lower centre; hanging prints across the upper third.", "eye35", "lamp",
         ("developing tray", "hanging prints", "dark walls"), "Slow push-in towards the tray.", "fade up from black", "cut to SY-19",
         text="The dark wall left of centre holds the chapter title."),
    shot("SY-19", "s03", 2, "Different people, compared", "Two trains passing on parallel tracks at dusk, seen from the side: in the nearer train a row of passengers sits facing backwards, in the farther train passengers face forwards. Figures are small silhouettes in warm-lit windows.",
         "The two trains fill the middle band; motion blur on the wheels.", "eye35", "dusk",
         ("track ballast", "near train windows", "far train and sky"), "Fast lateral drift (4%) to sell motion.", "cut", "film dissolve to SY-20"),
    shot("SY-20", "s03", 3, "Memory is a storyteller", "A lamplit attic where an old magic lantern projects an enlarged, glowing scene onto a sheet: a winding road behind a small figure, painted far larger and brighter than life; the lantern's beam full of dust.",
         "Lantern lower left; projected scene fills the right two-thirds.", "eye35", "lamp",
         ("magic lantern", "beam of light", "the projected scene"), "Slow pan from the lantern along the beam to the projection.", "film dissolve", "film dissolve to SY-21", offset=2.0),
    shot("SY-21", "s03", 5, "A dispute in print", "Two scholars' desks facing each other across a book-lined study, both chairs empty; stacks of journals and annotated pages on each; a few loose pages caught mid-air between the desks as if passed back and forth. No legible text.",
         "Symmetrical: one desk left, one right; floating pages centre.", "wide24", "lamp",
         ("floating pages", "two desks", "bookshelves"), "Slow push-in to the centre.", "film dissolve", "film dissolve to SY-22"),
    shot("SY-22", "s03", 8, "Children see it too", "THE CHILD and three other children aged about four to eleven, seen from behind, drawing in coloured chalk on a long garden wall: behind each child the chalk drawings of their earlier selves grow larger and more detailed; ahead of each, the wall is almost blank.",
         "Children spaced along the wall from left to right; the drawings stretch left.", "eye35", "gold",
         ("chalk box on the ground", "children", "the long wall"), "Slow truck left along the wall.", "film dissolve", "film dissolve to SY-23", offset=2.5),
    shot("SY-23", "s03", 9, "Across cultures", "A twilight split by a river: on the near bank a small American main street with a lit diner and parked cars, on the far bank a quiet Japanese residential street with paper lanterns and a small shrine gate. A footbridge joins them. No signs with text, no people close up.",
         "River diagonal from lower left to upper right; bridge centre.", "high", "dusk",
         ("near bank street", "river and bridge", "far bank street"), "Slow crane up (1.00 to 1.08).", "film dissolve", "film dissolve to SY-24"),
    shot("SY-24", "s03", 12, "People actually followed", "A long corridor of wooden filing cabinets receding into darkness, a few drawers pulled open, each holding thick bundles of yellowed record cards; a single ladder; light from a high window.",
         "One-point perspective; open drawers near the camera on the right.", "eye35", "archive",
         ("open drawer with cards", "corridor of cabinets", "dark far end"), "Slow forward dolly.", "film dissolve", "fade through black to chapter 3"),
    # ---------------------------------------------------------------- s04 chapter 3
    shot("SY-25", "s04", 0, "Chapter 3 plate: the braided river", "A vast braided river delta seen from high above at golden hour: dozens of channels splitting, rejoining and drifting across a wide sandy plain towards the sea.",
         "Channels flow from the top of the frame to the bottom; calm sand at centre for the title.", "high", "gold",
         ("nearest channels", "the braided plain", "sea haze"), "Slow drift downstream (tilt down 3%).", "fade up from black", "cut to diagram (92 studies)",
         text="Centre sand holds the chapter title."),
    shot("SY-26", "s04", 2, "A consistent direction", "One old oak tree on a gentle hill painted as a single panorama that moves through four seasons from left to right (bare winter, spring blossom, full summer, golden autumn) in one continuous landscape.",
         "The tree repeated four times across the width, seasons blending into each other.", "wide24", "gold",
         ("grass", "four trees", "sky shifting colour"), "Slow pan left to right across the seasons.", "film dissolve", "film dissolve to SY-27"),
    shot("SY-27", "s04", 3, "Twenty to forty", "THE ADULT climbing a long outdoor stone staircase on a hillside, seen from behind: the lower steps are scattered with clutter (a broken umbrella, loose papers, an overturned crate), the upper steps are clean, swept and lined with neat potted plants and warm lamps.",
         "Staircase rises from lower left to upper right; the adult two-thirds up.", "low", "gold",
         ("clutter on lower steps", "the adult", "tidy upper steps and sky"), "Slow tilt up the staircase.", "film dissolve", "film dissolve to SY-28",
         text="The sky upper left holds three labels: more assertive · more conscientious · more emotionally stable."),
    shot("SY-28", "s04", 4, "Change after forty", "A woman in her sixties seen from behind at an easel by a large window, learning to paint, a half-finished watercolour of the sea in front of her, art books open on a stool.",
         "The woman right of centre; window and sea light on the left.", "behind35", "gold",
         ("paint jars", "woman and easel", "window light"), "Slow push-in (1.00 to 1.06).", "film dissolve", "cut to SY-29"),
    shot("SY-29", "s04", 6, "Will you still rank the same?", "A park bench beside a still pond in spring: two young friends of about twenty sit on it, seen from behind; in the pond's reflection the same two friends appear about forty years older on the same bench, in autumn colours. No faces.",
         "Bench and friends upper half; the reflection fills the lower half.", "eye35", "gold",
         ("pond edge", "bench and friends", "trees"), "Slow tilt down from the friends to the reflection.", "film dissolve", "cut to diagram (152 studies)"),
    shot("SY-30", "s04", 11, "Set like plaster", "A sculptor's studio: a white plaster cast of a seated figure drying on a turntable, a bowl of plaster, tools and dust on a workbench; light through a skylight.",
         "The cast centre-left; tools lower right; calm wall upper right for a quote.", "eye35", "archive",
         ("tools and plaster bowl", "the plaster figure", "studio wall"), "Very slow push-in (1.00 to 1.05).", "cut after the James portrait", "cut to SY-31", offset=4.0,
         text="Upper right holds the James quotation."),
    shot("SY-31", "s04", 12, "But never completely", "Close-up of the same plaster figure's shoulder: a fine crack runs across it and warm amber light glows through the crack from inside.",
         "Crack runs diagonally through centre.", "macro", "lamp",
         ("plaster surface", "the glowing crack", "dark background"), "Slow push into the crack.", "cut", "film dissolve to SY-32",
         match="SY-30 (same figure, closer)"),
    shot("SY-32", "s04", 13, "The longer the gap", "Two small rowing boats leaving the same wooden jetty at dawn on a wide estuary: near the jetty they are side by side, further out their wakes diverge widely, one heading towards a lit lighthouse, one into soft fog.",
         "Jetty lower centre; the two wakes spread in a V to the horizon.", "high", "gold",
         ("jetty planks", "two boats and wakes", "estuary horizon"), "Slow crane up and forward.", "film dissolve", "fade through black to chapter 4"),
    # ---------------------------------------------------------------- s05 chapter 4
    shot("SY-33", "s05", 0, "Chapter 4 plate: the schoolhouse", "A small grey stone Scottish schoolhouse at dawn on a hillside road, mist in the glen below, a bell cote on the roof, a dry-stone wall leading to the door.",
         "Schoolhouse right of centre; the road and wall lead in from lower left.", "wide24", "fog",
         ("dry-stone wall", "schoolhouse", "glen and mist"), "Slow push-in (1.00 to 1.08).", "fade up from black", "film dissolve to SY-34",
         text="The misty glen on the left holds the chapter title."),
    shot("SY-34", "s05", 1, "1947: the same test", "A large 1940s school hall: rows and rows of eleven-year-olds seen from behind at small desks, heads bent over blank test papers, a teacher walking slowly between the rows, tall windows with pale light.",
         "Rows recede towards the windows; the walking teacher small, centre.", "high", "class",
         ("nearest desks", "rows of children", "windows"), "Slow lateral truck right.", "film dissolve", "cut to diagram (1,208 dots)",
         text="Upper band holds '70,805 children · born 1936'."),
    shot("SY-35", "s05", 3, "The pupil", "THE PUPIL at about fourteen standing at a classroom window in about 1950, seen from behind, looking out at rain on a slate-roofed town; in the soft background a teacher sits writing at a desk.",
         "The pupil in the left third, window centre; teacher blurred on the right.", "behind35", "class",
         ("window frame", "the pupil", "town in rain"), "Slow push-in (1.00 to 1.06).", "film dissolve", "cut to SY-36"),
    shot("SY-36", "s05", 3, "Six columns", "Macro of a ledger page: six ruled columns of small hand-made ink marks (dots, short strokes, ticks) beside blank lines, a fountain pen resting across the page, wet ink catching the light. No legible writing.",
         "Columns run vertically; the pen diagonally across the lower third.", "macro", "class",
         ("pen", "ink marks", "page edge"), "Slow pan across the six columns.", "cut", "film dissolve to SY-37", offset=5.0),
    shot("SY-37", "s05", 4, "Then the records waited", "The same ledger now closed and tied with string inside an archive box on a shelf; through a small window beside the shelf the same tree is seen in several overlapping seasons, as if time is passing outside.",
         "Box lower centre; window upper right with the seasonal tree.", "eye35", "archive",
         ("string-tied ledger", "the box", "window and tree"), "Locked: an intentional 6 s hold.", "film dissolve", "film dissolve to SY-38", hold="6 s silent hold"),
    shot("SY-38", "s05", 5, "2012: tracing the pupils", "A present-day university office at night: a desk with stacks of old record cards, a closed laptop, a phone, and a row of addressed envelopes (no legible text); a desk lamp; rain on the window.",
         "Desk fills the lower half; envelopes in a neat row centre.", "high", "lamp",
         ("envelopes", "desk and cards", "rainy window"), "Slow push-in on the envelopes.", "film dissolve", "cut to SY-39"),
    shot("SY-39", "s05", 7, "Sending the booklet back", "A red Scottish village post box on a quiet street at morning; an elderly hand in a knitted cuff posts a thick blank envelope; cottages and hills beyond.",
         "Post box right of centre, hand entering from the left.", "eye35", "gold",
         ("the hand and envelope", "post box", "village street"), "Slow push-in (1.00 to 1.05).", "film dissolve", "cut to SY-41", offset=4.0),
    shot("SY-40", "s05", 7, "Seventy-seven", "An elderly person of about seventy-seven, seen from behind at a kitchen table by a window, filling in a printed booklet with blank pages; a companion's hand rests on the table nearby, pointing to a page; teacups, morning light.",
         "Elderly person left third; booklet centre; companion's hand right.", "behind35", "gold",
         ("teacups", "booklet and hands", "window"), "Slow lateral truck right.", "film dissolve", "cut to SY-39"),
    shot("SY-41", "s05", 8, "Two portraits side by side", "A quiet gallery wall with two framed paintings hung side by side with a gap between them: on the left, THE PUPIL at fourteen seen from behind at a school window; on the right, an elderly person of about seventy-seven seen from behind at a kitchen window. The same light falls on both.",
         "Two frames left and right of centre; the empty wall gap between them at the exact centre.", "eye35", "lamp",
         ("gallery floor", "the two frames", "wall"), "Slow push-in to the gap between the frames.", "film dissolve", "cut to SY-42",
         text="Above each frame: 'age 14 · teacher' and 'age 77 · self and someone close'."),
    shot("SY-42", "s05", 9, "Frayed threads", "The same two frames, closer: dozens of fine grey threads run from one frame to the other across the gap, but almost all of them are slack, frayed or broken, drifting loosely.",
         "Frames at the left and right edges; the threads fill the centre.", "eye35", "lamp",
         ("loose threads", "frames", "wall"), "Slow drift right along the threads.", "cut", "cut to SY-43", match="SY-41 (same wall)"),
    shot("SY-43", "s05", 10, "One golden thread", "Close-up of the gap between the two frames: among the frayed grey threads, a single golden-amber thread runs taut and bright from one frame to the other, and a second, thinner thread beside it is almost taut.",
         "The golden thread crosses the frame horizontally at the centre line.", "macro", "lamp",
         ("frayed threads", "the golden thread", "dark wall"), "Slow push along the golden thread.", "cut", "film dissolve to SY-44", match="SY-42 (closer)"),
    shot("SY-44", "s05", 13, "Most could not be found", "A 1940s school hall from SY-34 now almost empty: rows of small desks in pale light, only a handful still occupied by distant elderly figures seen from behind; dust in the air.",
         "Same composition as SY-34.", "high", "class",
         ("nearest empty desks", "rows of mostly empty desks", "windows"), "Locked, matching SY-34; 6 s hold.", "match cut from SY-34 composition", "cut to SY-45", match="SY-34"),
    shot("SY-45", "s05", 14, "Different instruments", "Still life on a wooden table: a pair of 1950s teacher's horn-rimmed spectacles resting on a closed school ledger on the left, and a pair of modern reading glasses resting on a booklet on the right; the two pairs face each other.",
         "Two pairs of glasses mirror each other left and right of centre.", "macro", "lamp",
         ("left glasses and ledger", "right glasses and booklet", "table"), "Slow pan left to right.", "cut", "film dissolve to SY-46"),
    shot("SY-46", "s05", 15, "A distant relative", "An old embroidered family-tree tapestry on a wall: a large tree stitched in faded threads; on one long branch two tiny embroidered figures stand far apart, one at the trunk wearing a mustard scarf, one at the branch tip wearing the same faded scarf; the stitches between them are partly unravelled.",
         "Branch runs from the trunk at left to the tip at right.", "eye35", "lamp",
         ("tapestry texture", "branch and figures", "wall"), "Slow pan along the branch; 6 s hold on the far figure.", "film dissolve", "fade through black to chapter 5", offset=9.0),
    # ---------------------------------------------------------------- s06 chapter 5
    shot("SY-47", "s06", 0, "Chapter 5 plate: across the concourse", "A grand old railway station concourse in morning haze: THE ADULT stands near the camera, seen from behind; far across the concourse, half-lost in the haze under the great clock (its face blank), stands THE ELDER, facing this way as a soft silhouette.",
         "Adult in the lower left foreground; the elder small at the centre vanishing point.", "behind35", "fog",
         ("the adult", "concourse and travellers (tiny)", "the elder in haze"), "Slow push-in towards the elder.", "fade up from black", "cut to SY-48",
         text="The haze above the elder holds the chapter title.", parallax={"layer": "foreground", "depth": 0.7, "pairs_with": "concourse"}),
    shot("SY-48", "s06", 2, "Inside the scanner", "A dim research brain-scanning room in cool slate light: a large ring-shaped scanner with a person lying on the bed, only their feet and legs visible, a small mirror above where the head would be; a control window with a soft glow.",
         "Scanner centre; control window upper right.", "eye35", "fog",
         ("bed and legs", "scanner ring", "control window"), "Slow push into the scanner bore.", "cut", "film dissolve to SY-49",
         text="Left wall holds the labels 'present self' and 'future self'."),
    shot("SY-49", "s06", 4, "Smaller now or larger later", "Two dishes on a dark table: a single coin in a small dish lit warmly near the camera, and a tall stack of coins in a dish further away, partly in shadow; a hand hovers between them.",
         "Near dish lower left, far dish upper right; the hand at the centre.", "macro", "lamp",
         ("near dish", "the hand", "far dish"), "Rack focus from near dish to far dish (simulate with a slow push).", "film dissolve", "film dissolve to SY-50"),
    shot("SY-50", "s06", 5, "Meeting an aged self", "THE ADULT seen from behind wearing a virtual-reality headset in a dark room; in front of them a glowing rectangular doorway of light in which stands a soft silhouette of THE ELDER, same scarf, facing them.",
         "Adult lower left foreground; the doorway centre-right.", "behind35", "fog",
         ("the adult", "the glowing doorway", "dark room"), "Slow push towards the doorway.", "film dissolve", "film dissolve to SY-51"),
    shot("SY-51", "s06", 7, "Connection comes in degrees", "A chain of glowing lanterns strung on a line across a dark field at dusk from near the camera towards the horizon: near lanterns are bright and closely linked, the further ones grow dimmer and further apart until they fade into mist.",
         "The line runs from the lower left to the horizon at the right.", "eye35", "dusk",
         ("near lanterns", "the line across the field", "mist at the horizon"), "Slow pan along the line towards the horizon.", "film dissolve", "film dissolve to SY-52"),
    shot("SY-52", "s06", 8, "Continuity in older age", "Two elderly people sitting side by side on a seafront bench at golden hour, seen from behind, a promenade curving away; warm light, calm sea.",
         "Bench centre; promenade curving to the right.", "behind35", "gold",
         ("railing", "the two on the bench", "sea and sky"), "Slow pull back (1.06 to 1.00).", "film dissolve", "cut to SY-53"),
    shot("SY-53", "s06", 11, "We can remember", "THE ADULT at a desk at night reading old letters and photographs spread out under a lamp, seen over the shoulder; every photograph is richly detailed (no faces visible in them).",
         "Desk fills the lower two-thirds; the adult's shoulder at the right edge.", "behind35", "lamp",
         ("letters", "photographs", "lamp and dark room"), "Slow push-in on the photographs.", "film dissolve", "match cut to SY-54",
         match="SY-54 (same desk)"),
    shot("SY-54", "s06", 12, "We cannot yet meet them", "The same desk and lamp, but now the adult writes a letter whose paper fades into pale fog at its far edge; the far side of the desk dissolves into soft grey mist.",
         "Same framing as SY-53.", "behind35", "fog",
         ("pen and letter", "desk fading", "mist"), "Locked; 8 s intentional hold.", "match cut from SY-53", "fade through black to chapter 6",
         match="SY-53", hold="8 s hold on 'the person we will become'"),
    # ---------------------------------------------------------------- s07 chapter 6
    shot("SY-55", "s07", 0, "Chapter 6 plate: fog lifting", "Dawn over a wide valley: fog lifting off a river in long ribbons, THE ADULT standing on a ridge in the foreground seen from behind, the first warm light touching the far hills.",
         "The adult in the right third; the valley and lifting fog across the frame.", "behind35", "gold",
         ("ridge grass", "the adult", "valley and fog"), "Slow crane up (1.00 to 1.08).", "fade up from black", "film dissolve to SY-56",
         text="The fog over the river holds the chapter title."),
    shot("SY-56", "s07", 2, "Threads that run through", "An old wooden loom by a window: the long warp threads run unbroken from one end to the other, one of them golden; some cross threads are worn and frayed, and fresh amber threads are being woven in to replace them. No people.",
         "Warp runs left to right; the golden thread through the centre.", "eye35", "gold",
         ("loose thread ends", "the weave", "window"), "Slow truck along the warp.", "film dissolve", "film dissolve to SY-57"),
    shot("SY-57", "s07", 7, "The photograph again", "The same close-up as the opening: THE ADULT's hands holding the creased photograph of their younger self at the summer gathering, at the same wooden table, but now in early morning light with the window open.",
         "Exactly the framing of SY-01.", "macro", "gold",
         ("hands and photograph", "table, cup", "morning window"), "Very slow push-in (1.00 to 1.08).", "match cut from SY-01 framing", "film dissolve to SY-58",
         match="SY-01"),
    shot("SY-58", "s07", 9, "Someone is coming", "A cottage in the early morning seen from the garden path: the front door left slightly open, a warm light on inside, two chairs at a small table visible through the window, one of them empty and pulled out.",
         "Path from lower centre to the open door; the window to its right.", "eye35", "gold",
         ("garden path", "door and window", "cottage and sky"), "Slow forward dolly up the path.", "film dissolve", "film dissolve to SY-59"),
    shot("SY-59", "s07", 12, "Leave them room", "A long wooden pier stretching into morning fog over calm water: THE ADULT stands near the camera, seen from behind; at the far end of the pier, half in the mist, the silhouette of THE ELDER faces back towards them, the faded scarf just visible.",
         "Pier from the lower centre to the vanishing point; the two figures on its axis.", "behind35", "fog",
         ("pier planks", "the adult", "the elder in mist"), "Very slow push along the pier; hold 10 s.", "film dissolve", "film dissolve to SY-60",
         hold="10 s hold under the final philosophical line", parallax={"layer": "foreground", "depth": 0.6, "pairs_with": "pier"}),
    shot("SY-60", "s07", 15, "Bookend: three ages on the shore", "The golden-hour shoreline: three figures walk away from camera along the water's edge, spaced apart, all seen from behind: THE CHILD in the yellow sun hat nearest, THE ADULT in the middle, THE ELDER furthest, almost in the haze; their footprints join into one line in the wet sand.",
         "Shoreline diagonal from lower left to the horizon right; the figures along it.", "wide24", "gold",
         ("wet sand and footprints", "the three figures", "sea, haze and sun"), "Slow pull back and rise (1.10 to 1.00); fade to black.", "film dissolve", "fade to black (end)",
         text="The sky holds the end card."),
    # ---------------------------------------------------------------- thumbnails
    shot("SY-T1", "thumb", 0, "Thumbnail A: the mirror", "THE ADULT seen from behind before a tall antique mirror; inside the fogged glass, the silhouette of THE ELDER with the same mustard scarf. High contrast, very simple.",
         "The adult on the left half; the mirror on the right half; strong empty dark area upper left for a title.", "behind35", "fog",
         ("the adult", "mirror", "dark wall"), "n/a (still)", "n/a", "n/a", role="thumbnail", text="Upper left third stays empty for large title text."),
    shot("SY-T2", "thumb", 0, "Thumbnail B: two portraits", "Two framed paintings side by side on a dark wall: a fourteen-year-old in a grey school blazer and mustard knitted scarf seen from behind on the left, an elderly person in a long grey coat and faded mustard scarf seen from behind on the right; a single glowing golden thread runs between the frames.",
         "Frames large, filling the width; golden thread across the centre.", "eye35", "lamp",
         ("thread", "frames", "wall"), "n/a (still)", "n/a", "n/a", role="thumbnail", text="Top band stays empty for '14 → 77'."),
    shot("SY-T3", "thumb", 0, "Thumbnail C: the photograph", "Extreme close-up of hands holding an old photograph of a younger person seen from behind; the photograph's edge dissolves into amber particles drifting away; deep slate background.",
         "Photograph on the right half; the left half dark and empty.", "macro", "lamp",
         ("particles", "photograph and hands", "dark background"), "n/a (still)", "n/a", "n/a", role="thumbnail", text="Left half stays empty for title text."),
]


EXTRA = [
    shot("SY-21a", "s03", 6, "How change is measured", "Still life on an old map spread across a wooden desk under lamplight: a cloth tailor's tape measure uncoiled across the map beside an antique brass compass, the needle swinging; a pencil and a pair of spectacles nearby. No numbers or writing legible anywhere (tape markings are blank ticks only).",
         "The tape runs diagonally across the left half; the compass sits right of centre; calm dark space top right.", "high", "lamp",
         ("pencil", "tape measure and compass", "map and desk"), "Slow push from the tape to the compass.", "film dissolve", "film dissolve to SY-21b", offset=5.0,
         text="Top right holds two labels in turn: 'how much we change' and 'which way we change'."),
    shot("SY-29a", "s04", 8, "Keeping your place in the crowd", "A long-distance running race seen from high above on a winding country road at golden hour: a strung-out pack of small runners; a few, including one with a mustard-yellow scarf tied at the wrist, hold their positions, while others are clearly moving up or dropping back through the pack. No numbers or text on bibs.",
         "The road curves from lower left to upper right; the pack fills the middle band.", "high", "gold",
         ("roadside grass", "the pack of runners", "hills"), "Slow lateral drift following the pack.", "film dissolve", "maskWipe into the bars"),
    shot("SY-16b", "s02", 10, "A gift for a future self", "A doorstep of a stone cottage in soft fog: THE ELDER, seen from behind, receives a parcel wrapped in brown paper and tied with a bright mustard ribbon, clearly chosen for a much younger taste (a festival lanyard and a bundle of concert-style wristbands are tucked under the ribbon, all blank). The elder holds it without opening it.",
         "The elder in the left third at the door; the parcel centre, catching the only warm light.", "behind35", "fog",
         ("doorstep", "the elder and parcel", "cottage in fog"), "Slow push-in on the parcel (1.00 to 1.07).", "film dissolve", "film dissolve to SY-17", offset=6.0),
    shot("SY-21b", "s03", 7, "The pattern keeps reappearing", "An old print workshop: on long drying lines hang dozens of identical fresh prints of the same small painted scene (a figure on a hilltop looking back over a long lantern-lit road), repeating into the distance; the press in the foreground still wet with amber ink. No text.",
         "Drying lines recede diagonally from upper left; the press lower right.", "eye35", "lamp",
         ("the press", "rows of identical prints", "workshop depth"), "Slow lateral truck along the lines.", "film dissolve", "film dissolve to SY-22"),
    shot("SY-23b", "s03", 10, "How wrong is it?", "Old brass balance scales on a desk in an empty study at dusk: one pan holds a single small lit lantern, the other an empty folded map; the beam is caught mid-swing, not yet settled.",
         "Scales centre; dusk window behind; calm space above.", "eye35", "dusk",
         ("desk edge", "the scales", "window"), "Very slow push-in (1.00 to 1.05).", "film dissolve", "film dissolve to SY-24"),
    shot("SY-29b", "s04", 10, "Levelling off", "A river that has run fast through a gorge widens into a broad, calm lake at evening; one rowing boat rests still on the smooth water; the gorge and rapids are visible far behind.",
         "The calm lake fills the lower two-thirds; the gorge small at the back.", "high", "gold",
         ("reeds", "boat on the lake", "gorge and rapids"), "Slow crane down to the boat.", "maskWipe from the bars", "cut to the James portrait"),
    shot("SY-43b", "s05", 11, "Strangers to their younger selves?", "A small country railway station in fog: THE PUPIL stands on one platform and THE ELDER on the opposite platform, both seen from the side as small silhouettes, a slow steam-era train passing between them, half hiding each from the other.",
         "Platforms left and right; the train across the centre.", "eye35", "fog",
         ("platform edge", "the train", "the far platform"), "Locked with a slow drift as the train passes.", "cut", "cut to SY-44"),
    shot("SY-45b", "s05", 15, "A careful conclusion", "A quiet university study at night: an open scientific journal under a green-shaded lamp, a pencil laid across the page, small careful marginal marks (illegible), a cup of cold tea; rain on the window.",
         "Journal centre; lamp upper left; window right.", "high", "lamp",
         ("pencil", "journal", "window"), "Slow push-in (1.00 to 1.06).", "film dissolve", "film dissolve to SY-46"),
    shot("SY-48b", "s06", 3, "Self and other", "Two translucent painted figures standing side by side against deep night ink: the near one glowing warm amber (the present self), the far one in cool slate, partly dissolving into fog at the edges (the future self); the same scarf on both, the far one faded. Abstract, dreamlike, no faces.",
         "The amber figure left of centre, the slate figure right of centre, a gap between them.", "eye35", "fog",
         ("drifting mist", "the two figures", "night ink"), "Slow lateral drift right (1%).", "maskWipe", "film dissolve to SY-49"),
    shot("SY-52b", "s06", 9, "A failure of imagination", "THE ADULT seen from behind standing before a very large canvas on an easel in an empty studio: the left half is a richly painted, detailed landscape in warm amber; the right half fades to bare primed canvas and pale fog; a brush hangs in the adult's hand.",
         "The canvas fills most of the frame; the adult lower left.", "behind35", "lamp",
         ("the adult", "the canvas", "studio"), "Slow pan from the painted half to the blank half.", "film dissolve", "film dissolve to SY-53"),
    shot("SY-56b", "s07", 4, "Someone you would struggle to recognise", "THE ADULT at night in the doorway of a teenager's bedroom preserved for years: dusty pin-board of blank ticket stubs and pinned photographs (no faces), a guitar, a stack of records, a desk lamp left on; the room feels like a stranger's.",
         "The adult's silhouette in the doorway, left; the room spreads right.", "behind35", "lamp",
         ("door frame", "the adult", "the bedroom"), "Slow push into the room.", "film dissolve", "film dissolve to SY-56c"),
    shot("SY-56c", "s07", 6, "A kind of permission", "A window being opened at dawn from inside a dim room: the curtains lift in the breeze and warm light pours across the floor; outside, the fog is thinning over a garden.",
         "Window centre; light falls toward the camera.", "eye35", "gold",
         ("curtain edges", "the open window", "garden in thinning fog"), "Slow push towards the window.", "film dissolve", "film dissolve to SY-57"),
]
SHOTS += EXTRA

# Reused plates (callbacks; no new image)
REUSE = [{"scene": "s06", "cue": {"sentence": 6, "offset": 0.0}, "code": "SY-49",
          "what": "Callback: the two dishes of coins, now pushing toward the larger, later reward, on 'more willing to accept later rewards'."},
         {"scene": "s07", "cue": {"sentence": 14, "offset": 0.0}, "code": "SY-01",
          "what": "Callback: the opening photograph plate, re-graded to morning, on 'Look at the photograph one more time'."}]

# Renumber in story order (sentence cue order within each scene) so files download in the order they are used.
_order = {sid: i for i, (sid, *_r) in enumerate(CHAPTERS)}
_plates = sorted([s for s in SHOTS if s["role"] != "thumbnail"],
                 key=lambda s: (_order[s["scene"]], s["cue"]["sentence"], s["cue"]["offset"]))
RENUM = {s["code"]: f"SY-{i + 1:02d}" for i, s in enumerate(_plates)}
_CODE = re.compile(r"SY-(?:T\d|\d\d[a-z]?)")


def renum_text(t):
    if isinstance(t, str):
        return _CODE.sub(lambda m: RENUM.get(m.group(0), m.group(0)), t)
    if isinstance(t, list):
        return [renum_text(x) for x in t]
    if isinstance(t, dict):
        return {k: renum_text(v) for k, v in t.items()}
    return t


SHOTS = [renum_text(s) for s in _plates] + [s for s in SHOTS if s["role"] == "thumbnail"]
for s in SHOTS:
    s["file"] = re.sub(r"^sy[t0-9]+[a-z]?_", s["code"].lower().replace("-", "") + "_", s["file"])
REUSE = renum_text(REUSE)
_pl = [s for s in SHOTS if s["role"] != "thumbnail"]
for _i, _s in enumerate(_pl[:-1]):  # "... to SY-nn" always names the shot that actually follows
    _s["transition"]["out"] = re.sub(r"to SY-\d\d", "to " + _pl[_i + 1]["code"], _s["transition"]["out"])

for i, s in enumerate(SHOTS):
    _last = (len(_plates) - 1) // 10 + 1
    s["batch"] = i // 10 + 1 if s["role"] != "thumbnail" else (_last if len(_plates) % 10 and len(_plates) % 10 + 3 <= 10 else _last + 1)

# ================================================================ GRAPHICS / ARCHIVAL ==
GRAPHICS = [
    {"id": "G-01", "scene": "s01", "cue": {"sentence": 11, "offset": 2.0}, "kind": "type", "what": "Film title 'THE STRANGER YOU WILL BECOME' (title style, mask reveal) over SY-09, blurred and dimmed; 4 s hold after the last word."},
    {"id": "G-02", "scene": "s02", "cue": {"sentence": 1, "offset": 0.0}, "kind": "type", "what": "Counter-style kicker '19,000+ people · ages 18 to 68' over SY-11; source caption 'Quoidbach, Gilbert & Wilson (2013), Science'."},
    {"id": "G-03", "scene": "s02", "cue": {"sentence": 2, "offset": 0.0}, "kind": "type", "what": "Labels 'Remembered change (past 10 years)' on SY-12 and 'Predicted change (next 10 years)' on SY-13: no numbers, because the abstract gives none."},
    {"id": "G-03b", "scene": "s02", "cue": {"sentence": 7, "offset": 1.6}, "kind": "type", "what": "Name card 'THE END OF HISTORY ILLUSION' (title style, mask reveal) over the closed theatre curtain (SY-15), landing on the spoken name."},
    {"id": "G-03c", "scene": "s03", "cue": {"sentence": 6, "offset": 9.0}, "kind": "type", "what": "Two labels over SY-21a, landing on the spoken words: 'How much we change (any direction)' on 'how much people changed', then 'Which way we change' on 'which way their lives were heading'. Source captions: 'Harris & Busseri (2019) · Quoidbach, Gilbert & Wilson (2020) · Busseri & Harris (2020)'."},
    {"id": "G-04", "scene": "s04", "cue": {"sentence": 1, "offset": 0.0}, "kind": "diagram", "diagram": {"type": "dots", "total": 92, "duration": 1.8, "counterLabel": "long-running studies", "title": "Roberts, Walton & Viechtbauer (2006)", "note": "Each dot: a sample measured more than once"}},
    {"id": "G-05", "scene": "s04", "cue": {"sentence": 3, "offset": 0.0}, "kind": "type", "what": "Three two-line labels on SY-27, each landing on its spoken phrase: 'More self-assured' / small 'social dominance'; 'More organised and dependable' / small 'conscientiousness'; 'Less easily shaken' / small 'emotional stability'. Caption: 'On average · especially between 20 and 40 · Roberts, Walton & Viechtbauer (2006)'."},
    {"id": "G-06", "scene": "s04", "cue": {"sentence": 7, "offset": 0.0}, "kind": "diagram", "diagram": {"type": "dots", "total": 152, "duration": 1.8, "counterLabel": "longitudinal studies", "title": "Roberts & DelVecchio (2000)"}},
    {"id": "G-07", "scene": "s04", "cue": {"sentence": 9, "offset": 0.0}, "kind": "diagram", "diagram": {"type": "bars", "title": "Do people keep their place? (over about 7 years)", "unit": "", "max": 1.0, "items": [{"label": "Childhood", "value": 0.31}, {"label": "College", "value": 0.54}, {"label": "Age 30", "value": 0.64}, {"label": "Ages 50 to 70", "value": 0.74, "highlight": True}], "note": "0 = no consistent link between earlier and later rankings · 1 = everyone keeps their place. Roberts & DelVecchio (2000)"}},
    {"id": "G-08", "scene": "s04", "cue": {"sentence": 11, "offset": 0.0}, "kind": "archival+type", "what": "Archival portrait of William James (Notman, 1880; public domain; already licensed in this studio) for 4 s, then the quote card over SY-30: 'By the age of thirty, the character has set like plaster, and will never soften again.' William James, 1890."},
    {"id": "G-09", "scene": "s05", "cue": {"sentence": 1, "offset": 0.0}, "kind": "type", "what": "Kicker over SY-34: '70,805 children · born 1936 · Scottish Mental Survey 1947'."},
    {"id": "G-10", "scene": "s05", "cue": {"sentence": 2, "offset": 0.0}, "kind": "diagram", "diagram": {"type": "dots", "total": 1208, "duration": 1.8, "counterLabel": "pupils in the 6-Day Sample", "title": "A representative sample"}},
    {"id": "G-11", "scene": "s05", "cue": {"sentence": 6, "offset": 0.0}, "kind": "diagram", "diagram": {"type": "dots", "total": 174, "duration": 1.5, "counterLabel": "took part at about 77", "title": "Sixty-three years later", "note": "of the 1,208 rated at 14"}},
    {"id": "G-12", "scene": "s05", "cue": {"sentence": 9, "offset": 0.0}, "kind": "type", "what": "Two-beat labels on SY-42/SY-43: 'Simple correlations: no significant stability' then 'Rater-controlled model: Stability of Moods held · Conscientiousness nearly'. Source caption 'Harris, Brett, Johnson & Deary (2016), Psychology and Aging'."},
    {"id": "G-13", "scene": "s06", "cue": {"sentence": 2, "offset": 0.0}, "kind": "type", "what": "Labels 'present self' / 'future self' on SY-48; source caption 'Ersner-Hershfield, Wimmer & Knutson (2009)'."},
    {"id": "G-14", "scene": "s06", "cue": {"sentence": 5, "offset": 0.0}, "kind": "type", "what": "Source caption on SY-50: 'Hershfield et al. (2011), Journal of Marketing Research'."},
    {"id": "G-15", "scene": "s06", "cue": {"sentence": 7, "offset": 0.0}, "kind": "type", "what": "Source caption on SY-51: 'Derek Parfit, Personal Identity (1971)': attribution only, no quotation."},
    {"id": "G-16", "scene": "s07", "cue": {"sentence": 15, "offset": 4.0}, "kind": "type", "what": "End card over SY-60: channel name, 'Sources in the description', fade to black."},
]
CHAPTER_CARDS = {"s02": "1 · The end of history", "s03": "2 · A trick of memory?", "s04": "3 · What actually changes",
                 "s05": "4 · Sixty-three years", "s06": "5 · Meeting the future self", "s07": "6 · Room for a stranger"}

SOUND = {
    "bed": "Existing owned pad (assets/music/pad.wav, Am-F-C-G): low under narration (-24 dB under voice), using the plan's music automation (fade_in, swell, resolve).",
    "cues": [
        {"at": "s01 start", "what": "Fade up from silence: room tone and a soft single pad note; the voice starts at 0.35 s."},
        {"at": "s01 sentence 9", "what": "Music thins to a single held note under 'Around 1950'; classroom room tone, a pen scratch on SY-08."},
        {"at": "title (G-01)", "what": "Music swell (+3 dB over 1.4 s) as the title masks in; 1 s of near-silence before Chapter 1."},
        {"at": "each chapter card", "what": "0.6 s dip to near-silence and a low soft impact, then the bed resumes; chapter cards hold 2.5 s."},
        {"at": "s05 sentence 4", "what": "'Then the records waited': music drops out for the 6 s hold on SY-37; only clock-like room tone."},
        {"at": "s05 sentence 10", "what": "The golden thread (SY-43): the pad resolves to its major chord (C) as the thread appears."},
        {"at": "s06 sentence 12", "what": "8 s hold on SY-54: music falls back to a single note."},
        {"at": "s07 sentence 13", "what": "Final line: resolve cue (crossfade into the C passage), swell after the last word, 3.4 s fade over the shoreline; 1.6 s picture hold, then fade to black."},
    ],
    "note": "Sound effects are limited to what the engine already mixes (narration, music bed, automation). Any room tone or pen-scratch SFX would need a licence-clean owned recording; if none is available these cues fall back to music dynamics only.",
}

GRAPHICS = renum_text(GRAPHICS)
SOUND = renum_text(SOUND)


def write_all() -> None:
    script = json.loads((P / "script.json").read_text())
    script.update({
        "series": "mind-and-time",
        "voice": {"provider": "deepgram", "voice": "aura-2-pluto-en", "preview_provider": "flite", "preview_voice": "slt", "tempo": 1.0},
        "music": {"file": "assets/music/pad.wav", "volume": 0.3},
        "transition": {"type": "fade", "duration": 0.6},
        "subtitles": {"burn": True},
        "scenes": [],
    })
    for sid, label, title, claims, sents in CHAPTERS:
        layers = [{"type": "text", "text": CHAPTER_CARDS[sid], "style": "kicker", "start": 0.3}] if sid in CHAPTER_CARDS else \
                 [{"type": "text", "text": "The Stranger You Will Become", "style": "title", "start": 50.0}]
        script["scenes"].append({"id": sid, "chapter": label, "chapter_title": title, "claims": claims,
                                 "narration": " ".join(sents),
                                 "direction": f"{label}: {title}. See storyboard.json for the shot-by-shot plan.",
                                 "background": {"type": "color", "color": INK, "color2": SLATE if sid != "s07" else EMBER, "motion": "static"},
                                 "layers": layers})
    dump(P / "script.json", script)

    stamp = datetime.now(timezone.utc).replace(microsecond=0).isoformat()
    for c in CLAIMS:
        c["verified_at"] = stamp
    dump(P / "sources.json", {"sources": SOURCES, "claims": CLAIMS})

    manifest = {"manifest_version": 1, "project": "the-stranger-you-will-become", "title": script["title"],
                "generator": "ChatGPT (image generation, owner's existing subscription)",
                "delivery": {
                    "how": f"Paste the whole of IMAGE_PRODUCTION_BRIEF.md into ONE new ChatGPT conversation. ChatGPT generates BATCH 1 (10 images); download them; reply 'next batch' for the next ten, and so on to BATCH {SHOTS[-1]['batch']} (the thumbnails). Put all downloads into one ZIP (or one ZIP per batch) and give it to Claude. Nothing needs renaming, resizing or sorting.",
                    "matching": "The importer matches each file by the shot code in its name (e.g. 'SY-07') when present; otherwise by download order, checked against each slot's shape and transparency, and writes a labelled contact sheet for review.",
                    "landscape_size": "1536x1024 (ChatGPT landscape). The video uses a 16:9 crop of the middle 1536x864 band, so nothing important may sit in the top or bottom 80 pixels.",
                    "layer_size": "1536x1024 PNG with a transparent background."},
                "identity": IDENT, "shots": SHOTS,
                "archival": [{"scene": "s04", "asset": JAMES, "why": "William James is a real historical person: the authentic 1880 Notman portrait (public domain) already licensed and stored in this studio; no new acquisition."}],
                "procedural": [{"scene": g["scene"], "what": g.get("what") or json.dumps(g["diagram"])} for g in GRAPHICS if g["kind"] == "diagram"]}
    dump(P / "image_manifest.json", manifest)

    board = {"project": "the-stranger-you-will-become", "chapters": [], "graphics": GRAPHICS, "sound": SOUND,
             "chapter_cards": CHAPTER_CARDS}
    for sid, label, title, claims, sents in CHAPTERS:
        items = [{"type": "illustration", "code": s["code"], "cue": s["cue"], "purpose": s["purpose"],
                  "camera": s["camera_move"], "transition_in": s["transition"]["in"], "transition_out": s["transition"]["out"],
                  **({"match_cut": s["match_cut"]} if s.get("match_cut") else {}),
                  **({"hold": s["hold"]} if s.get("hold") else {}),
                  **({"parallax": s["parallax"]} if s.get("parallax") else {}),
                  **({"text_space": s["text_space"]} if s.get("text_space") else {})} for s in SHOTS if s["scene"] == sid]
        items += [{"type": g["kind"], "code": g["id"], "cue": g["cue"], **({"diagram": g["diagram"]} if g.get("diagram") else {}),
                   **({"what": g["what"]} if g.get("what") else {})} for g in GRAPHICS if g["scene"] == sid]
        items += [{"type": "reuse", "code": r["code"], "cue": r["cue"], "what": r["what"]} for r in REUSE if r["scene"] == sid]
        items.sort(key=lambda x: (x["cue"]["sentence"], x["cue"].get("offset", 0)))
        board["chapters"].append({"scene": sid, "chapter": label, "title": title, "sentences": sents, "items": items})
    dump(P / "storyboard.json", board)

    # validate cues
    n = {sid: len(sents) for sid, _, _, _, sents in CHAPTERS}
    bad = [s["code"] for s in SHOTS if s["scene"] in n and s["cue"]["sentence"] >= n[s["scene"]]]
    bad += [g["id"] for g in GRAPHICS if g["cue"]["sentence"] >= n[g["scene"]]]
    if bad:
        raise SystemExit(f"cue out of range: {bad}")
    words = sum(len(" ".join(s).split()) for *_, s in CHAPTERS)
    print(f"script {words} words; {len([s for s in SHOTS if s['role'] != 'thumbnail'])} illustrations + "
          f"{len([s for s in SHOTS if s['role'] == 'thumbnail'])} thumbnails; {len(GRAPHICS)} graphics", file=sys.stderr)


if __name__ == "__main__":
    write_all()
