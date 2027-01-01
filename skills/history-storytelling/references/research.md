# Evidence and tests

## How far the evidence goes

- [Lee and Chen, 2022, Fig. 3](https://pmc.ncbi.nlm.nih.gov/articles/PMC9307577/) found that events with more causal or semantic links in films were more likely to be recalled. Editing experiment — before deleting a quiet scene, list what later scenes depend on it. Losing the minister's instructions makes both the rescue and the first refusal harder to understand. This study measures memory. It cannot tell us when someone will leave YouTube.
- [Large-scale study of human memory for meaningful narratives, Fig. 5](https://pmc.ncbi.nlm.nih.gov/articles/PMC11852912/) found that clauses closer in meaning to a story as a whole were often recalled more, with weaker correlations as stories grew longer. Try a one-sentence retelling after each major section of a long cut. Repetition of keywords alone has no demonstrated benefit here.
- [Bezdek et al., 2015, abstract](https://pubmed.ncbi.nlm.nih.gov/26143014/) reports changes in central and peripheral visual processing during suspenseful film clips with peripheral checkerboards. Try separating a dense map from the decisive gesture. It gives us no universal cut interval.
- [YouTube's retention guide](https://support.google.com/youtube/answer/9314415?hl=en) defines intro retention at 30 seconds. Check title, thumbnail and opening as a set. A spike can reflect delight or confusion. A dip can mean skipping or departure. Compare similar lengths and audience segments when available. Review the preceding setup and what happens next. Avoid claims of causality from a single curve.

## Plan and audition a reading

The Gilgamesh caption file has 14,372 whitespace tokens over about 110 minutes between first and last cue starts. Roughly 131 tokens per elapsed minute is a reference point with unknown gaps. It cannot measure this narrator. For a first estimate use 125–135 spoken words per elapsed minute and replace with measured values. At 130, 12–14 minutes holds 1,560–1,820 words, and 20 holds 2,600. Subtract any separately timed visual-only sections before multiplying. Avoid charging pauses twice.

[Ming-3.0-tts upstream](https://github.com/inclusionAI/Ming-3.0-tts) describes 0.5B dense and tiny (7.9B total, 1.3B active). Check current model card, weights, license, task combinations, and the actual studio adapter before production. Upstream distinguishes task modes and flags difficulty with several events in one line and emotion unsupported by text. Favor words that give the voice something to respond to. Use an authorized voice. Follow upstream disclosure guidance. No assumption that prior studio pause tags, speaker settings, or L4 performance transfer.

1. Keep one canonical clean script. Put display spelling, test spelling, source for pronunciation, voice, model revision, mode, seed if supported, and takes in separate notes. Listen for name consistency in running speech. Preserve canonical spelling in captions.
2. Pick 30–50 seconds with a proper name, a turn, and two sentence lengths. First compare alternate writing with the voice and settings held constant. Then hold winning text constant and vary one delivery choice in a supported mode. Match loudness, vary order, record exact problem words. Regenerate a suspect take before blaming the writing.
3. Listen without the picture once. Ask for a free retelling before asking about names or preferences. Ask when the listener knew the answer, which line sounded read out, and where they wanted the speaker to wait. Then compare with the rough picture. Keep unscored pauses short initially. A sustained silence needs something to hear, see or anticipate. Never derive silence length from timestamp gaps.
4. Measure actual duration, skipped or repeated words, clipping, joins, voice drift and unexplained silence. Compare a quiet scene with dialogue and a list. Time the assembled output. No claim of a successful listening test from text alone.

## Learn over successive releases

Keep a dated row per observation in an episode file. Use the same fields for negative results. Record only evidence available.

| Episode / cut / time | Intended effect | Observation and source | Other possible cause | Next single change | Result / status |
|---|---|---|---|---|---|
| Example only · gate test | feel the seventh loss | hypothetical listener loses count | missing audio word | restore two ordinals | untested |

Separate creator preference, listener report, technical defect and analytics. Apply explicit preferences immediately within scope. For a tentative pattern, try the smallest reversible edit in the next comparable scene and keep the counterexample. When a finding recurs across episodes, update the relevant skill instruction with context and exception, preserve the evidence link, rerun validation and test on a different story. Keep isolated fixes with that episode. Never fabricate results or silently convert a hunch into a permanent rule.

## Channel pacing after the 06 Story decision

Two edited Inana passages measured 165 words over 63.35 seconds, about 156 words per minute. Use this as an initial estimate for similar material on this channel. Keep elapsed time for approved clips fixed, then add the pending word count divided by the estimated rate. For sensitivity, also calculate 145 and 165 wpm on the pending words. Those rates are planning scenarios. Replace estimates with measured time as sections are accepted. Give silent visual beats their own allowance only when the WAV does not already contain them.
