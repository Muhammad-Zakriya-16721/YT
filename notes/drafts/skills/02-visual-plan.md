# 02-visual-plan: one visual per beat (DRAFT 2026-12-07)

Draft, not in `skills/` yet. The user chose a staged order on 2026-12-07: 02 now, 04 after the session 11 diagram-model ruling, 03 and 05 after the video 1 run. Rules tagged [J] are judgement and must be re-checked against the video 1 log. Tags: **[APP file:line]** read in Voice Studio code at main a0fe532. **[USER]** user decision. **[J]** judgement. **[U]** not verified.

## 1. Purpose and inputs
Decide for every beat of a finished script what the viewer sees, and write it as the app's `visual_plan` JSON plus a media list for 07-image-prompts.
Inputs (stop and ask if 1-3 are missing):
1. The app's BEATS table `id | paragraph | sha | est_s | text`. Get it from Scenes > Advanced > Ask AI, which pastes `docs('visual_plan')` followed by the table [APP session.py:282-284, media_api.py:149, visual/beats.py:104-106]. Never build it yourself: the sha comes from the app's own text preparation.
2. The 01-script claim sheet (status per sentence).
3. The video's Look name and the aspect (16:9, or 9:16 for a Short).
4. The current `visual_plan` when you re-plan. Pasting replaces the whole section (only one undo step) [APP session.py:254-258].
Read the app's own field reference (the Ask AI text). This skill says WHAT to choose. The app text says HOW to write it. When they differ, the app wins.

## 2. Output
A. One JSON object, nothing else: `{"section":"visual_plan","name":"<slug>","data":{"beats":[...]}}`. Unknown fields are rejected [APP visual/plan.py:32-33].
B. Media list, plain text, feeds 07: `beat | tool | real or AI | what it must show | why`. Tool ids are the app's: `chatgpt`, `flow_image`, `flow_video` [APP prompts.py:8]. 07 says `flow_clip`; read that as `flow_video`.
C. Open list: beats you could not decide, and why.

## 3. How the app treats each record (do not fight it)
- `show` is picture | diagram | card | media [APP visual/plan.py:45].
- **picture** needs 1-3 `queries` and, before compile, `picks` like `12.3` from the app's search [APP plan.py:46-47, visual/compile.py:59-64]. **Search is on hold** [USER, notes/ORCHESTRATION_V3.md:49-50]. A picture beat has no pick and blocks a strict compile; draft mode shows a placeholder [APP compile.py:40-42]. Do not use picture until search is back.
- **media** needs an app-made `media_id` (m1, m2...) that exists only after the user uploads [APP plan.py:51, 76-81]. You cannot write it. Leave a media beat OUT of the JSON and put it in the media list. The user's upload in Scenes writes the record [APP media_ctl.py:157-161 attach_media; session.py:609 set_beat_media]. A missing record shows as "needs media" and blocks Next until filled [APP compile.py:51-53; spec/scenes.md:8].
- **card**: `title` 1-60 chars, `text` up to 120, one line, no links, @ or < > [APP plan.py:8-17, 36-39]. Session 10 (card editor) is not merged yet and may change this [U].
- **diagram**: an object that follows the app's diagram reference (canvas 160 x 90, at most 60 elements and 120 steps, every step ends before `duration`) [APP diagram_schema.py; spec.py:433-436]. Recipes and design rules come later in 04.
- `claim`: legend | disputed | speculation | documented, or leave it out. legend, disputed and speculation draw a corner tag [APP plan.py:55]. Speculation shows on screen as "Reconstruction" [USER, APP scenes_api.py:13].
- `note` (up to 300 chars) is shown in the UI and never rendered [APP plan.py:50]. Use it for why you chose this visual.
- Beat ids are re-numbered when the script changes [APP visual/beats.py:13]. Records are matched by beat and sha, and a changed sentence makes its record stale and blocking [APP compile.py:54-56].

## 4. Procedure
1. Copy the BEATS table. Mark each beat's claim status from the 01 sheet.
2. First pass: for each beat, ask what one thing the sentence names that a viewer could SEE (R1).
3. Choose the kind with the rules in section 5. Count clips as you go (R6).
4. Write the JSON for diagram and card beats. Write the media list for media beats.
5. Self-check (section 7). Paste the JSON into Scenes > Advanced. Read every error the app returns and fix only that record.
6. Re-plan after script edits: only for stale beats. Copy every other record from the current plan unchanged, including the user's `media` records, because a paste replaces the section [APP session.py:254-258].

## 5. Hard rules
**Choosing**
- **R1** One visual per beat, tied to a concrete noun or a number in that beat [J; 01 R18 writes beats so this works].
- **R2** Mix target: mostly coded diagrams, archive images for documented topics, 3-5 Flow clips per video, stills from ChatGPT [USER, research/master_plan_v3.md:7].
- **R3** Mechanism, slope, flow, quantity, comparison, sequence: diagram. Real place, object, document or ruin: real photo (media now, picture once search is back). Event with no surviving image: AI still, stylised and labelled. Turn, question, quote, source name or number the viewer must remember: card [J].
- **R4** Never an AI picture that looks real for a documented object that has real photos [J; research/youtube_policy_ai_media.md]. A real person is never generated (07 failure list).
- **R5** Legend, disputed and speculation beats get `claim` set, and the narration already says it aloud (01 R3) [USER 2026-12-02: said aloud + on-screen tag]. Documented and frame beats leave `claim` out.
- **R6** Clips (`flow_video`) only where motion explains something (water flowing, a mechanism moving), at most 5 per video [USER]. Prefer animating a still (07 beat 3 example).

**Pacing** [J, check on video 1]
- **R7** At most 2 cards in a row and at most 1 beat in 4 as a card over the whole video. A run of numbers is one diagram with counters, not three cards.
- **R8** A diagram's `duration` is at most the beat's `est_s`, with the last 1.5 s still (the app's diagram reference asks for that). After its last step the diagram holds its final frame [APP generated.py:61-70, read, not run].
- **R9** Never the same media file on two beats in a row. The app warns about duplicates [spec/scenes.md:35].

**Safety**
- **R10** No URLs, @handles or < > in any text. The app rejects them [APP plan.py:8-17].
- **R11** Copy `beat` and `sha` exactly. Never invent a `media_id` or a pick.

## 6. Failure list
Picture records while search is on hold. Invented media ids. A card per number. Photoreal AI for documented ruins. A clip for a still subject. Legend beat with no claim. Diagram longer than its beat. Re-plan that drops the user's media records. Field lists copied from an old skill instead of the app text.

## 7. Self-check (all yes)
App accepts the paste. Every beat appears once, either in the JSON or in the media list. Clips are 5 or fewer. Every legend, disputed or speculation sentence has `claim`. Cards meet R7. Diagram durations meet R8. No `picture` while search is on hold.

## 8. Worked example A: engineering (01 example A, 14 beats, 16:9)
BEATS table as the app makes it at a0fe532. 01 says 11 beats; the current splitter gives 14.
```
1 | 1 | 4eb9b07f | 3.4 | About fifty kilometers of Roman water channel.
2 | 1 | 393d2a1e | 4.7 | Over that distance it fell less than half a meter per kilometer.
3 | 1 | cdc82444 | 6.5 | The Pont du Gard bridge is famous, but the hard engineering was the slope you cannot see.
4 | 1 | a57c884e | 4.4 | So how do you hold a slope that gentle for fifty kilometers?
5 | 2 | 09c93bdb | 2.6 | Sources disagree on the exact slope.
6 | 2 | e2191bb9 | 4.3 | The monument's own site says 25 centimeters per kilometer.
7 | 2 | 9157443d | 4.2 | Other references say the whole line fell about 17 meters.
8 | 3 | 35bd9b5f | 5.1 | The Roman architect Vitruvius gave a minimum fall for water channels.
9 | 3 | 515572bc | 2.9 | Translations disagree on what he wrote.
10 | 3 | b0719522 | 5.0 | One says half a foot per hundred feet, another a quarter of an inch.
11 | 4 | cac3e6d0 | 5.1 | At half a foot, fifty kilometers would need about 250 meters of fall.
12 | 4 | 5ecbee64 | 3.8 | The springs sit only about 17 meters above the city.
13 | 4 | fb3c2283 | 4.0 | At a quarter of an inch, it would need about 10 meters.
14 | 4 | 59ad347b | 4.2 | Our arithmetic cannot prove which rule the builders knew.
```
JSON (validated with `spec.validate('visual_plan', ...)` at a0fe532, 11 records):
```json
{"section":"visual_plan","name":"nimes-aqueduct-excerpt","data":{"beats":[
{"beat":1,"sha":"4eb9b07f","show":"diagram","note":"Length first: a long line and a counter.","diagram":{"duration":3.4,"label":"Schematic, not to scale","elements":[{"type":"polyline","id":"line","points":[[10,55],[150,62]],"color":"water","width":2},{"type":"counter","id":"km","x":80,"y":38,"suffix":" km"}],"steps":[{"id":"line","action":"draw_on","start":0.2,"duration":1.6},{"id":"km","action":"appear","start":0.2},{"id":"km","action":"count","start":0.2,"duration":1.6,"to":50}]}},
{"beat":2,"sha":"393d2a1e","show":"card","card":{"title":"Under half a meter per kilometer","text":"Fall of the channel"}},
{"beat":4,"sha":"a57c884e","show":"card","card":{"title":"How do you hold a slope that gentle?","text":""}},
{"beat":5,"sha":"09c93bdb","show":"card","claim":"disputed","card":{"title":"Sources disagree","text":"The exact slope"}},
{"beat":6,"sha":"e2191bb9","show":"card","claim":"disputed","card":{"title":"25 cm per km","text":"Pont du Gard monument site"}},
{"beat":7,"sha":"9157443d","show":"card","claim":"disputed","card":{"title":"About 17 m in total","text":"Other references"}},
{"beat":9,"sha":"515572bc","show":"card","claim":"disputed","card":{"title":"Translations disagree","text":"Vitruvius, On Architecture 8.6"}},
{"beat":10,"sha":"b0719522","show":"card","claim":"disputed","card":{"title":"Half a foot per 100 feet, or a quarter inch?","text":"Two translations"}},
{"beat":11,"sha":"cac3e6d0","show":"diagram","note":"Our arithmetic: 50,000 / 200 = 250.","diagram":{"duration":5.1,"label":"Our arithmetic, schematic","elements":[{"type":"text","id":"rule","x":80,"y":20,"text":"Half a foot per 100 feet"},{"type":"counter","id":"fall","x":80,"y":50,"suffix":" m of fall needed"}],"steps":[{"id":"rule","action":"fade_in","start":0.2},{"id":"fall","action":"appear","start":1.0},{"id":"fall","action":"count","start":1.0,"duration":2.0,"to":250}]}},
{"beat":13,"sha":"fb3c2283","show":"card","card":{"title":"About 10 m","text":"At a quarter inch per 100 feet"}},
{"beat":14,"sha":"59ad347b","show":"card","claim":"speculation","card":{"title":"Which rule did the builders know?","text":"Our arithmetic cannot say"}}
]}}
```
Media list:
3 | real photo (upload) | real | Pont du Gard bridge, whole span, CC0/PD/CC-BY | the famous bridge vs the unseen slope
8 | real photo (upload) | real | a Vitruvius manuscript or early printed page | source named aloud
12 | flow_image | AI stylised | springs on a hillside above a Roman town, channel leaving it | no photo shows the height difference
Not followed (shown on purpose): R7 is broken at beats 5-7 and 9-10. Beats 6-7 as one diagram with two labelled values would fix it; that waits for 04.

## 9. Worked example B: legend (01 example B, 12 beats, 16:9), plan as a table
1 media flow_image, AI stylised, legend: woodcut-style fleet and city wall (07 example B look). 2 media, real: a manuscript page of Polybius or Plutarch. 3 diagram: four labelled icons fade in (beam, crane, stone, arrow), documented. 4 card "Where does the story come from?". 5 card "Lucian, 2nd century CE" claim legend. 6 card "Anthemius of Tralles, about 500 CE" claim legend. 7 diagram: timeline 213 BCE to 500 CE, counter to 700 years. 8 card "A legend, not a record" claim legend. 9 media real: MIT 2005 test photo only if its licence allows, else card "MIT, 2005: 129 mirrors". 10 media flow_video: smoke rising from a wooden target, locked camera. 11 card "What mirrors can do, not what Archimedes did" claim speculation. 12 diagram: three labels (siege documented, mirrors legend, test depends on sky).
Not validated as JSON yet [U].

## 10. Not verified
How the full Ask AI text reads in the running UI. Whether 9:16 needs different choices (diagram text is checked at 1.3x size for vertical [APP generated.py:61, diagram.py:60]). Pacing numbers R7-R9. Card fields after session 10.
