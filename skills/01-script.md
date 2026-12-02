# 01-script: narration script (8-12 min video, 60 s Short)

Checked 2026-12-02. Tags: **[O]** page opened (URL in section 8), **[S]** search snippet only, **[U]** no source found, **[J]** judgement, **[APP]** enforced or tested in Voice Studio code.

## 1. Purpose and inputs
Write narration for one faceless English history/engineering video: 70-110 beats, 20-32 paragraphs, about 1,050-1,600 spoken words (13.6 spoken characters per second [APP estimate.py], pauses extra), or a Short of 60 s or less.
Inputs (stop and ask if 1-3 are missing): 1 topic. 2 thesis: one sentence of OUR claim or comparison, not a summary. 3 sources a human or you actually opened, with what each supports. 4 hook type and chapter count of the last 3 videos. 5 hard names.

## 2. Output
A. One JSON object, nothing else. Unknown fields are rejected, so claim status cannot go inside [APP spec.py]:
`{"section":"script","name":"<slug>","data":{"title":"<=120 chars","sources":["<=60, each opened"],"paragraphs":["spoken text"]}}`
`sources` is printed in the video description.
B. Claim sheet, plain text, feeds 06-package: `P3.1-2 | status | source` (paragraph.sentence), then Pronunciation list, then Open [CHECK] list.
C. Any [CHECK] open: return draft plus sheet marked DRAFT, no JSON. The voice would read "[CHECK]" aloud [APP tested].
Status: **documented** = primary text, or 2+ independent reliable sources you opened that agree. **disputed** = sources or scholars disagree. **legend** = traditional story, no contemporary evidence. **speculation** = inference, ours or theirs. **frame** = no factual claim.

## 3. Procedure
1 Thesis. 2 Source sheet BEFORE prose (fact, source, status): open every source, assume each claim is wrong until checked [O Verification Handbook], copy numbers and quotes from the page. Kurzgesagt: a sourcesheet per video, about a dozen drafts; Fall of Civilizations: 2-3 months an episode [O]. 3 Outline: hook, 4-6 chapters, payoff. 4 Sentences (R12). 5 Read aloud (R19). 6 Run the check, apply R13-R18. 7 Originality (R20-R22). 8 Self-check.
Check (run in `studio-app`; validates, then prints paragraph, seconds, words, text, and total speech seconds; add pauses):
`python3 -c "import json,re,sys;from studio import splitter as s,textprep as t,spec;d=json.load(open(sys.argv[1]))['data'];spec.validate('script',d);R=[(i,round(len(' '.join(q.tts_text for q in t.prepare_paragraph(x)))/13.6,1),len(x.split()),x[:40]) for i,p in enumerate(d['paragraphs'],1) for x in s.sentences(re.sub(r'\[pause[^\]]*\]','',p))];[print(*r) for r in R];print('speech s',round(sum(r[1] for r in R)))" script.json`

## 4. Hard rules
**Truth**
- **R1** Never invent a fact, quote, date, number, name or source. Not traceable: delete it or mark [CHECK]. Model memory is not a source: in 2023 tests 18% of GPT-4 citations were fabricated and 24% of the real ones substantively wrong [O]; today's rate [U].
- **R2** One claim per sentence, one status each in the sheet.
- **R3** Say every non-documented status aloud, in that sentence or the one before: "The story says", "Sources disagree", "Our reading". State documented claims plainly [J].
- **R4** Give a number with the source's unit and rounding. Sources differ: give both, attributed. Our own arithmetic is called "our arithmetic".
- **R5** Quote only verbatim, one sentence, speaker named, quote marks balanced [APP: an open quote blocks later cuts]. Translations differ (Vitruvius 8.6.1 [O]): name the translator or paraphrase.
- **R6** Name the source aloud when a claim depends on it; flag it in the sheet for an on-screen card [O Smiti Nathan]. "The text never mentions X" needs that text read.
- **R7** Never present an invented scene, thought or dialogue as fact [J; research/enforcement_evidence.md].

**Retention**
- **R8** First 30 s (about 400 spoken characters, 5 beats at most): a concrete checkable fact or tension, and what the viewer will learn. No greeting, channel name, "in this video" or sweep of history. YouTube's Intro metric is the share still watching at 30 s; it advises introducing compelling content earlier [O]. Its 2011 and 2014 hook posts (no data): hook, state the topic, tease [O].
- **R9** Title and hook promise only what the body delivers [J].
- **R10** Every beat adds a new fact, step or turn; no recaps [Joos: novel information, not cut speed; earlier session]. Each chapter opens with a question or turn and closes with its answer [J].
- **R11** Ending: what the evidence does and does not show, 2 beats at most; no moral or call to action [J].

**Ear and TTS**
- **R12** A sentence is 4-9 s alone (55-125 spoken characters, 22 words at most), or a short punch (under 34 characters) paired so the pair is 4-9 s. Beats are 1-2 sentences, never cross a paragraph, and a lone sentence under 2.5 s is merged [plan v2, not built yet]. Keep 1 sentence in 5 at 9 words or fewer. Paragraph: one scene, 2-6 sentences, 80 words at most. Basis: broadcast guide, 20 words [S]; "somewhere to breathe" [O]; limits [J].
- **R13** `[pause 0.5]` to `[pause 1.5]` only after sentence-final punctuation or at a paragraph edge. A mid-sentence marker splits the audio into two takes [APP tested].
- **R14** Digits only for whole numbers, 1,500, years (1453, 79 CE), 5th, 1990s, 5%, $5, 2.5. Write out times, fractions, 0.5%, symbols and unit abbreviations: the app leaves them raw [APP tested]. Never start a sentence with a digit (the splitter will not cut there).
- **R15** CE and BCE, no dots. Avoid c., e.g., etc., vs., &, initials, and sentence-final no, art, co, ed, rep, gen, rev, gov, sec: the splitter reads them as abbreviations and will not cut [APP].
- **R16** No parentheses, em dashes, semicolons, colons, ellipses, slashes, braces, or all-caps words except listed acronyms [J; braces are phoneme syntax APP].
- **R17** One unfamiliar name per sentence. List each with a plain respelling for the human to test in the app [APP]. No IPA in the script.
- **R18** Concrete nouns that can be searched and drawn (place, object, person, machine); an abstract line gets one representative noun. No tongue-twisters. American spelling [J].
- **R19** Read every sentence aloud; rewrite what you stumble on [O Smiti Nathan, Westminster].

**Originality** (YouTube bars templated storylines, mass production and "readings of other materials you did not originally create", judged across the channel; same intro and outro allowed [O])
- **R20** The body holds 3 or more of: our comparison, our labelled arithmetic, an explained source conflict, a chronology no single source gives, a reasoned stance [J count].
- **R21** Never follow one source's order or wording; copy 3+ consecutive words only for names and quotes [J].
- **R22** Differ from 2 of the last 3 videos in hook type (fact, question, scene, conflict), chapter count and closing move [J].

**Short**
- **R23** Written fresh from the sheet: about 700 spoken characters, 6-9 beats, one claim chain. Sentence 1: concrete noun plus tension; status by sentence 2; payoff last; own `sources`. 60 s is our choice [J]; YouTube allows 3 minutes. A creator: "one second to hook someone" [opinion; earlier session].

## 5. Failure list: delete on sight
Filler openers ("In the annals of history", "Throughout history", "Have you ever wondered", "Welcome back"). Fake certainty ("historians agree", "it is well known", "proven", "everyone", "nobody"). Invented specifics: casualty counts, times of day, ancient quotes. Cliffhanger spam. Moral endings. Praise words ("marvel", "testament"). Repeated sentence skeletons. Hedging everything.

## 6. Self-check (all yes)
Check passes; no [CHECK] or R16 symbols; every sentence has a status and fits R12; every non-documented status is spoken; every number, date, name and quote is traced to a source in `sources`; hook within 30 s states the thesis; R20-R22 met; length in range.

## 7. Worked examples (excerpts; secondary sources, re-check before publishing)
**A. Engineering** (validated; 11 beats, about 65 s)
```json
{"section":"script","name":"nimes-aqueduct-excerpt","data":{
"title":"The Slope Behind the Pont du Gard",
"sources":["https://pontdugard.fr/en/discover/monument","https://livius.org/articles/place/pont-du-gard","https://lexundria.com/vitr/8.6/cf","https://en.wikipedia.org/wiki/Pont_du_Gard"],
"paragraphs":[
"About fifty kilometers of Roman water channel. Over that distance it fell less than half a meter per kilometer. The Pont du Gard bridge is famous, but the hard engineering was the slope you cannot see. [pause 0.5] So how do you hold a slope that gentle for fifty kilometers?",
"Sources disagree on the exact slope. The monument's own site says 25 centimeters per kilometer. Other references say the whole line fell about 17 meters, which is tiny either way.",
"The Roman architect Vitruvius gave a minimum fall for water channels. Translations disagree on what he wrote. One says half a foot per hundred feet, another a quarter of an inch.",
"At half a foot, fifty kilometers would need about 250 meters of fall. The springs sit only about 17 meters above the city. At a quarter of an inch, it would need about 10 meters. Our arithmetic cannot prove which rule the builders knew."]}}
```
Sheet: P1.1-2 documented | pontdugard.fr, Livius; both slopes under 0.5 m/km. P1.3-4 frame. P2.1 disputed | 25 cm/km vs 17 m. P2.2-3 documented | both sites. P3.1 documented | Vitruvius. P3.2-3 disputed | Gwilt vs Morgan. P4.1,3 documented, derived | 50,000/200 = 250; 50,000/4,800 = 10. P4.2 documented | Livius, Wikipedia. P4.4 speculation | ours. Pronunciation: Pont du Gard = pohn doo gar.

**B. Legend** (validated; 11 beats, about 72 s)
```json
{"section":"script","name":"archimedes-mirrors-excerpt","data":{
"title":"Did Archimedes Burn a Fleet With Mirrors?",
"sources":["Polybius 8.3-7 and Plutarch, Marcellus 14-17 (Loeb, penelope.uchicago.edu/Thayer)","https://math.nyu.edu/Archimedes/Mirrors/legend/legend.html","https://en.wikipedia.org/wiki/Archimedes%27_heat_ray","https://web.mit.edu/2.009_gallery/www/2005_other/archimedes/10_ArchimedesResult.html"],
"paragraphs":[
"The story says Archimedes burned a Roman fleet with mirrors and sunlight. Two ancient historians, Polybius and Plutarch, describe that siege in detail. Neither mentions mirrors. Their machines are beams, cranes, stones and arrows. So where does the story come from? And could it have worked?",
"[pause 1.0] In the second century CE, Lucian mentions in passing that Archimedes burned the fleet. Around 500 CE, Anthemius of Tralles links Archimedes to burning mirrors. That is roughly 700 years after the siege. For us, that makes the mirrors a legend, not a record.",
"[pause 1.0] In 2005, MIT students tried about 129 mirrors under thin cloud. They saw only wisps of smoke. Four days later, with the sun out, a wooden target caught fire in under ten minutes.",
"In our view, a test like that shows what mirrors can do, not what Archimedes did. [pause 0.8] So the siege is documented, the mirrors are a legend, and the test results depend on the sky."]}}
```
Sheet: P1.1 legend. P1.2-4 documented | Polybius, Plutarch read (absence claim). P1.5-6 frame. P2.1-2 documented | NYU, Wikipedia; never say "earliest": Rance 2023, DOI 10.1017/S0009838823000496, argues Dio is earlier [O abstract]. P2.3 documented, derived | 213 BCE to 500 CE. P2.4 legend. P3.1-3 documented | MIT page. P4.1 speculation | ours. P4.2 documented | MIT: cloud-sensitive. Pronunciation: Polybius = po-LIB-ee-us, Anthemius = an-THEE-mee-us, MIT = M I T.

## 8. Evidence key
[O] Retention https://support.google.com/youtube/answer/9314415. Hook posts https://blog.youtube/creator-and-artist-stories/youtube-creator-playbook-tips-first-15/ and https://blog.youtube/creator-and-artist-stories/four-tips-to-hook-your-viewers-on/. Policy https://support.google.com/youtube/answer/1311392 (last dated note 2025-07-15). Kurzgesagt https://kurzgesagt.org/youtube/. Smiti Nathan https://www.descript.com/blog/article/archaeology-youtuber-smiti-nathan. Westminster https://www.westminster.ac.uk/about-us/our-university/outreach-for-schools-and-colleges/extended-project-qualification-epq-support/radio-news-the-art-of-the-written-spoken-word. Verification Handbook https://datajournalism.com/read/handbook/verification-1/creating-a-verification-process-and-checklists/9-creating-a-verification-process-and-checklists. Walters and Wilder 2023 https://pmc.ncbi.nlm.nih.gov/articles/PMC10484980. Vitruvius https://lexundria.com/vitr/8.6/cf. Fall of Civilizations https://www.middleeasteye.net/discover/fall-of-civilizations-podcast-book-decline-fall-history.
Earlier session, not re-opened: Joos (research/pacing_evidence.md), Hoyos and the 3-minute limit (research/shorts_research.md).
[S] UF/IFAS https://edis.ifas.ufl.edu/publication/WC193 (fetch failed).
[U] Open-loop effects; best narration pace for TTS; that spoken status labels change monetization or retention.
