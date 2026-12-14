# Sources and claim verification

Every factual sentence in the script is tied to a claim id; each claim cites a source and, where the abstract or page was opened, the exact supporting sentence. Status: **verified** = the quote was matched against the opened abstract/page; **secondary** = the citation exists (Crossref or the authors' summary) but the specific wording was not matched against the full text.

| Claim | Status | Used in | Source |
|---|---|---|---|
| `c-eohi` | verified | s02 | quoidbach2013 |
| `c-eohi-cost` | verified | s02 | quoidbach2013 |
| `c-eohi-design` | secondary | s03 | quoidbach2013 |
| `c-eohi-dispute` | secondary | s03 | harrisbusseri2019 |
| `c-eohi-children` | verified | s03 | sacchi2024 |
| `c-eohi-culture` | verified | s03 | haas2022 |
| `c-meanlevel` | verified | s04, s07 | roberts2006 |
| `c-rankorder` | verified | s04 | roberts2000 |
| `c-james` | verified | s04 | james1890 |
| `c-sms1947` | verified | s05 | sixday2018 |
| `c-sixday` | verified | s05 | harris2016 |
| `c-harris2016` | verified | s05, s07 | harris2016 |
| `c-harris-limits` | verified | s05 | harris2016 |
| `c-fmri2009` | verified | s06 | hershfield2009 |
| `c-vr2011` | verified | s06 | hershfield2011 |
| `c-parfit` | secondary | s06 | hershfield2011, parfit1971 |
| `c-continuity` | verified | s06 | lu2023 |

### `c-eohi` (verified)

In a 2013 study of more than 19,000 people aged 18 to 68, people of all ages reported large past change but predicted relatively little future change: the end of history illusion.

> "Young people, middle-aged people, and older people all believed they had changed a lot in the past but would change relatively little in the future."
> *Quoidbach, J., Gilbert, D. T., & Wilson, T. D. (2013). The end of history illusion. Science, 339(6115), 96-98.* · abstract

**Caveat:** Narrate as reported/predicted change; no effect sizes are narrated.

*Checked by:* research subagent (Claude) matched the quote against the opened abstract (editorial/research/c01-person-you-become.json)

### `c-eohi-cost` (verified)

The same paper reports that people overpaid for future opportunities to indulge their current preferences.

> "This "end of history illusion" had practical consequences, leading people to overpay for future opportunities to indulge their current preferences."
> *Quoidbach, J., Gilbert, D. T., & Wilson, T. D. (2013). The end of history illusion. Science, 339(6115), 96-98.* · abstract

**Caveat:** The often-retold concert-ticket dollar amounts were NOT verified and are not narrated.

*Checked by:* research subagent (Claude) matched the quote against the opened abstract (editorial/research/c01-person-you-become.json)

### `c-eohi-design` (secondary)

The 2013 study compared one group's predictions with an older group's recollections rather than following the same people over ten years.

> "Young people, middle-aged people, and older people all believed they had changed a lot in the past but would change relatively little in the future."
> *Quoidbach, J., Gilbert, D. T., & Wilson, T. D. (2013). The end of history illusion. Science, 339(6115), 96-98.* · abstract

**Caveat:** The design point comes from the research notes on the paper's method (mostly cross-sectional), not from a quoted sentence; check against the paper's Methods before narration is generated.

*Checked by:* research subagent (Claude) matched the quote against the opened abstract (editorial/research/c01-person-you-become.json)

### `c-eohi-dispute` (secondary)

A longitudinal study of life satisfaction challenged the end-of-history conclusion; the original authors reanalysed and disagreed; the exchange is unresolved.

> (no quotation: see locator)
> *Harris, M. A., & Busseri, M. A. (2019). Is there an 'end of history illusion' for life satisfaction? Evidence from a three-wave longitudinal study. Journal of Research in Personality, 83, 103869; reply to Quoidbach, Gilbert & Wilson: Busseri & Harris (2020), JRP, 88, 104013.* · Crossref metadata: titles of the 2019 article and the 2020 reply

**Caveat:** Only titles and DOIs were confirmed. The script says only that the conclusion was challenged and disputed, which the titles establish.

*Checked by:* research subagent (Claude) matched the quote against the opened abstract (editorial/research/c01-person-you-become.json)

### `c-eohi-children` (verified)

The pattern appears in children aged 4 to 11, but not when they judge other people.

> "Two studies with 4- to 11-year-olds (N = 256) suggest that they do, even in a within-subject design where the same child is asked questions about the past and the future. A third study (N = 83) finds that this illusion does not persist when children are asked about other people."
> *Sacchi, A., Sah, J., Finlay, M., & Starmans, C. (2024). Forever young: The end of history illusion in children. Cognition, 105867.* · abstract

*Checked by:* research subagent (Claude) matched the quote against the opened abstract (editorial/research/c01-person-you-become.json)

### `c-eohi-culture` (verified)

The size of the illusion varies across cultures: larger among U.S. than Japanese participants in one comparison.

> "the difference between reported past and predicted future change was greater for U.S. Americans than Japanese"
> *Haas, B. W., & Omura, K. (2022). Cultural differences in susceptibility to the end of history illusion. Personality and Social Psychology Bulletin.* · abstract

*Checked by:* research subagent (Claude) matched the quote against the opened abstract (editorial/research/c01-person-you-become.json)

### `c-meanlevel` (verified)

A meta-analysis of 92 longitudinal samples found people on average become more socially dominant, conscientious and emotionally stable, especially from 20 to 40, and 4 of 6 trait categories changed in middle and old age.

> "Results showed that people increase in measures of social dominance (a facet of extraversion), conscientiousness, and emotional stability, especially in young adulthood (age 20 to 40)."
> *Roberts, B. W., Walton, K. E., & Viechtbauer, W. (2006). Patterns of mean-level change in personality traits across the life course: a meta-analysis of longitudinal studies. Psychological Bulletin, 132(1), 1-25.* · abstract

> "Of the 6 trait categories, 4 demonstrated significant change in middle and old age."
> *Roberts, B. W., Walton, K. E., & Viechtbauer, W. (2006). Patterns of mean-level change in personality traits across the life course: a meta-analysis of longitudinal studies. Psychological Bulletin, 132(1), 1-25.* · abstract

**Caveat:** Average (mean-level) change, not every individual.

*Checked by:* research subagent (Claude) matched the quote against the opened abstract (editorial/research/c01-person-you-become.json)

### `c-rankorder` (verified)

Across 152 longitudinal studies, rank-order consistency of traits rose from .31 in childhood to .54 in college and .64 at 30, plateauing near .74 between 50 and 70 (interval held at 6.7 years).

> "trait consistency increased from .31 in childhood to .54 during the college years, to .64 at age 30, and then reached a plateau around .74 between ages 50 and 70 when time interval was held constant at 6.7 years."
> *Roberts, B. W., & DelVecchio, W. F. (2000). The rank-order consistency of personality traits from childhood to old age: a quantitative review of longitudinal studies. Psychological Bulletin, 126(1), 3-25.* · abstract

**Caveat:** Narration rounds to 0.3, 0.5, 0.6 and roughly 0.7; the on-screen chart shows the exact values.

*Checked by:* research subagent (Claude) matched the quote against the opened abstract (editorial/research/c01-person-you-become.json)

### `c-james` (verified)

William James wrote in 1890 that by thirty the character has set like plaster.

> "It is well for the world that in most of us, by the age of thirty, the character has set like plaster, and will never soften again."
> *James, W. (1890). The Principles of Psychology, Chapter IV 'Habit'. Classics in the History of Psychology edition (public domain).* · Ch. IV, p. 121

*Checked by:* orchestrator (Claude) fetched the page and matched the sentence

### `c-sms1947` (verified)

The Scottish Mental Survey 1947 tested 70,805 Scottish schoolchildren born in 1936; the 6-Day Sample is a representative subsample of 1,208.

> "the 6-Day Sample, a representative subsample of 1,208 from the Scottish Mental Survey 1947 of cognitive ability in 1936-born Scottish schoolchildren (70,805)."
> *A study of the 6-Day Sample of the Scottish Mental Survey 1947 (2018). Educational and Psychological Measurement (abstract describes the sample).* · abstract

*Checked by:* orchestrator (Claude) matched the sentence in the Europe PMC abstract

### `c-sixday` (verified)

The 6-Day Sample were rated by their teachers on six personality characteristics at around age 14; in 2012 the researchers traced as many as possible and 174 took part at about 77, rating themselves and asking someone who knew them well to rate them.

> "The 6-Day Sample (N = 1,208) were rated on six personality characteristics by their teachers at around age 14. In 2012, the authors traced as many of these participants as possible and invited them to take part in a follow-up study. Those who agreed (N = 174) completed a questionnaire booklet at age 77 years, which included rating themselves and asking someone who knew them well to rate them on the same 6 characteristics on which they were rated in adolescence."
> *Harris, M. A., Brett, C. E., Johnson, W., & Deary, I. J. (2016). Personality stability from age 14 to age 77 years. Psychology and Aging, 31(8), 862-874.* · abstract

**Caveat:** 'Around 1950' in the cold open is inferred: born 1936, rated at about 14.

*Checked by:* orchestrator (Claude) re-read the Europe PMC abstract

### `c-harris2016` (verified)

Simple correlations showed no significant 63-year stability for any of the six characteristics; a rater-controlled model found significant stability for Stability of Moods and near-significant stability for Conscientiousness; the authors conclude lifelong stability is generally quite low but some aspects may relate.

> "correlations suggested no significant stability of any of the 6 characteristics or their underlying factor, dependability, over the 63-year interval. However, a more complex model, controlling rater effects, indicated significant 63-year stability of 1 personality characteristic, Stability of Moods, and near-significant stability of another, Conscientiousness."
> *Harris, M. A., Brett, C. E., Johnson, W., & Deary, I. J. (2016). Personality stability from age 14 to age 77 years. Psychology and Aging, 31(8), 862-874.* · abstract

> "Results suggest that lifelong differential stability of personality is generally quite low, but that some aspects of personality in older age may relate to personality in childhood."
> *Harris, M. A., Brett, C. E., Johnson, W., & Deary, I. J. (2016). Personality stability from age 14 to age 77 years. Psychology and Aging, 31(8), 862-874.* · abstract

*Checked by:* orchestrator (Claude) re-read the Europe PMC abstract

### `c-harris-limits` (verified)

Limits: 174 of 1,208 took part at follow-up; teachers rated at 14 while the participant and someone close rated at 77.

> "Those who agreed (N = 174) completed a questionnaire booklet at age 77 years, which included rating themselves and asking someone who knew them well to rate them"
> *Harris, M. A., Brett, C. E., Johnson, W., & Deary, I. J. (2016). Personality stability from age 14 to age 77 years. Psychology and Aging, 31(8), 862-874.* · abstract

*Checked by:* orchestrator (Claude) re-read the Europe PMC abstract

### `c-fmri2009` (verified)

In an fMRI study, individual differences in rostral anterior cingulate activation when rating the current versus the future self predicted temporal discounting measured a week later; prior work links this region to self-versus-other judgements.

> "we predicted and found not only individual differences in rACC activation while rating the current vs future self, but also that individual differences in current vs future self activation predicted temporal discounting assessed behaviorally a week after scanning."
> *Ersner-Hershfield, H., Wimmer, G. E., & Knutson, B. (2009). Saving for the future self: neural measures of future self-continuity predict temporal discounting. Social Cognitive and Affective Neuroscience, 4(1), 85-92.* · abstract

> "previous research indicates that self- vs other-judgments elicit activation in the rostral anterior cingulate (rACC)."
> *Ersner-Hershfield, H., Wimmer, G. E., & Knutson, B. (2009). Saving for the future self: neural measures of future self-continuity predict temporal discounting. Social Cognitive and Affective Neuroscience, 4(1), 85-92.* · abstract

**Caveat:** Small neuroimaging study; narrated as 'in some people', with no claim that the future self 'is' a stranger to the brain.

*Checked by:* orchestrator (Claude) matched both sentences in the Europe PMC abstract

### `c-vr2011` (verified)

In four studies, people who interacted with age-progressed renderings of their future selves were more likely to accept later monetary rewards over immediate ones.

> "In all cases, those who interacted with virtual future selves exhibited an increased tendency to accept later monetary rewards over immediate ones."
> *Hershfield, H. E., Goldstein, D. G., Sharpe, W. F., Fox, J., Yeykelis, L., Carstensen, L. L., & Bailenson, J. N. (2011). Increasing saving behavior through age-progressed renderings of the future self. Journal of Marketing Research, 48(SPL), S23-S37.* · abstract

*Checked by:* orchestrator (Claude) matched the sentence in the Europe PMC abstract

### `c-parfit` (secondary)

Derek Parfit (1971) argued that what matters in survival is psychological connectedness and continuity, which can hold to different degrees.

> (no quotation: see locator)
> *Parfit, D. (1971). Personal Identity. The Philosophical Review, 80(1), 3-27.* · Crossref metadata (title, journal, year); argument paraphrased

> "In line with thinkers who have suggested that people may fail, through a lack of belief or imagination, to identify with their future selves (Parfit 1971; Schelling 1984)"
> *Hershfield, H. E., Goldstein, D. G., Sharpe, W. F., Fox, J., Yeykelis, L., Carstensen, L. L., & Bailenson, J. N. (2011). Increasing saving behavior through age-progressed renderings of the future self. Journal of Marketing Research, 48(SPL), S23-S37.* · abstract

**Caveat:** Paraphrase only, no quotation; check wording against the paper before narration.

*Checked by:* orchestrator (Claude): citation confirmed via Crossref; the paraphrase follows the standard reading of the paper and Hershfield et al.'s summary

### `c-continuity` (verified)

Self-continuity is higher in older age and decreases with distance from the present.

> "In both data sets, self-continuity was higher in older ages and decreased with distance from the present, especially for the past."
> *Lu, Y., Gerstorf, D., & Löckenhoff, C. E. (2023). Age differences in self-continuity in Germany and the United States. Journals of Gerontology: Series B.* · abstract

*Checked by:* research subagent (Claude) matched the quote against the opened abstract (editorial/research/c01-person-you-become.json)

## Limitations, conflicting findings and counterarguments (as handled on screen)

1. **Design of the 2013 study** (s03·2–4): cross-sectional comparison of predictions with other people's recollections; memory may exaggerate past change. Narrated explicitly.
2. **Life-satisfaction challenge** (s03·5–6): a three-wave longitudinal study questioned the illusion for life satisfaction; the original authors replied; narrated as unresolved.
3. **Generality** (s03·8–9): present in children but not for judgements of others; varies by culture.
4. **Average vs individual** (s04·5–6): mean-level change is an average; rank-order is addressed separately.
5. **Plateau** (s04·9): consistency levels off around .74, so 'we set' is half true.
6. **Scottish study** (s05·12–15): attrition (174 of 1,208), different raters at 14 and 77, and the authors' own hedged conclusion; the film refuses the 'complete strangers' headline.
7. **Neuroimaging** (s06·3): described as individual differences predicting a later choice, not as proof that the brain 'sees a stranger'.
8. **Close** (s07·1): 'more than you expect, though perhaps less dramatically than the boldest headlines suggest'.

## Items for the reviewer to check before narration

- `c-eohi-design`: confirm in the 2013 paper's Methods that predictions were compared with older participants' reports (cross-sectional).
- `c-parfit`: confirm the one-sentence paraphrase of Parfit (1971).
- `c-eohi-dispute`: only titles and DOIs were confirmed; the script says no more than that the conclusion was challenged and disputed.
- The cold open's 'around 1950' is inferred (born 1936, rated at about 14).
- Researcher names spoken aloud: Quoidbach, Gilbert, Wilson; Brent Roberts; Wendy DelVecchio; William James; Hal Ersner-Hershfield; Derek Parfit. Pronunciation check during narration review.

## Source list

- **quoidbach2013**: Quoidbach, J., Gilbert, D. T., & Wilson, T. D. (2013). The end of history illusion. Science, 339(6115), 96-98. doi:10.1126/science.1229294 <https://pubmed.ncbi.nlm.nih.gov/23288539/>
- **harrisbusseri2019**: Harris, M. A., & Busseri, M. A. (2019). Is there an 'end of history illusion' for life satisfaction? Evidence from a three-wave longitudinal study. Journal of Research in Personality, 83, 103869; reply to Quoidbach, Gilbert & Wilson: Busseri & Harris (2020), JRP, 88, 104013. doi:10.1016/j.jrp.2019.103869 <https://doi.org/10.1016/j.jrp.2019.103869>
- **sacchi2024**: Sacchi, A., Sah, J., Finlay, M., & Starmans, C. (2024). Forever young: The end of history illusion in children. Cognition, 105867. doi:10.1016/j.cognition.2024.105867 <https://pubmed.ncbi.nlm.nih.gov/38954903/>
- **haas2022**: Haas, B. W., & Omura, K. (2022). Cultural differences in susceptibility to the end of history illusion. Personality and Social Psychology Bulletin. doi:10.1177/01461672211036873 <https://pubmed.ncbi.nlm.nih.gov/34384297/>
- **roberts2006**: Roberts, B. W., Walton, K. E., & Viechtbauer, W. (2006). Patterns of mean-level change in personality traits across the life course: a meta-analysis of longitudinal studies. Psychological Bulletin, 132(1), 1-25. doi:10.1037/0033-2909.132.1.1 <https://pubmed.ncbi.nlm.nih.gov/16435954/>
- **roberts2000**: Roberts, B. W., & DelVecchio, W. F. (2000). The rank-order consistency of personality traits from childhood to old age: a quantitative review of longitudinal studies. Psychological Bulletin, 126(1), 3-25. doi:10.1037/0033-2909.126.1.3 <https://pubmed.ncbi.nlm.nih.gov/10668348/>
- **james1890**: James, W. (1890). The Principles of Psychology, Chapter IV 'Habit'. Classics in the History of Psychology edition (public domain). <https://psychclassics.yorku.ca/James/Principles/prin4.htm>
- **harris2016**: Harris, M. A., Brett, C. E., Johnson, W., & Deary, I. J. (2016). Personality stability from age 14 to age 77 years. Psychology and Aging, 31(8), 862-874. doi:10.1037/pag0000133 <https://pubmed.ncbi.nlm.nih.gov/27929341/>
- **sixday2018**: A study of the 6-Day Sample of the Scottish Mental Survey 1947 (2018). Educational and Psychological Measurement (abstract describes the sample). doi:10.1177/0013164417736092 <https://doi.org/10.1177/0013164417736092>
- **hershfield2009**: Ersner-Hershfield, H., Wimmer, G. E., & Knutson, B. (2009). Saving for the future self: neural measures of future self-continuity predict temporal discounting. Social Cognitive and Affective Neuroscience, 4(1), 85-92. doi:10.1093/scan/nsn042 <https://doi.org/10.1093/scan/nsn042>
- **hershfield2011**: Hershfield, H. E., Goldstein, D. G., Sharpe, W. F., Fox, J., Yeykelis, L., Carstensen, L. L., & Bailenson, J. N. (2011). Increasing saving behavior through age-progressed renderings of the future self. Journal of Marketing Research, 48(SPL), S23-S37. doi:10.1509/jmkr.48.spl.s23 <https://doi.org/10.1509/jmkr.48.spl.s23>
- **parfit1971**: Parfit, D. (1971). Personal Identity. The Philosophical Review, 80(1), 3-27. doi:10.2307/2184309 <https://doi.org/10.2307/2184309>
- **lu2023**: Lu, Y., Gerstorf, D., & Löckenhoff, C. E. (2023). Age differences in self-continuity in Germany and the United States. Journals of Gerontology: Series B. doi:10.1093/geronb/gbad002 <https://pubmed.ncbi.nlm.nih.gov/36617791/>
