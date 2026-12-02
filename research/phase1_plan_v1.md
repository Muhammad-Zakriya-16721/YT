# Phase 1 design v1 (draft for critique) — script → beats → visual_plan → candidates → picks → compile → scene_plan
Status: DRAFT 2026-12-02. Nothing here is built. Builds on `research/visual_pipeline_plan.md` (v2) and the existing app (`studio-app/studio/`).
Existing pieces reused as-is: `spec.py` (pydantic sections, `docs()` generates AI instructions, `Asset` with host/licence rules, `Annotation`, `Generated`), `session.py` (`apply_paste` all-or-nothing, sections.json), `timeline.resolve` (scene_plan + `starts_at` phrase anchors + word timings → shots), `finder.py`/`assets.py` (archive search, contact sheets), `diagram.py` (JSON diagrams, validated), renderer (unchanged).

## 0. Principles
1. The AI never types a URL, an image id or a pixel coordinate it cannot see. It refers to **candidate ids the app issued** and **grid cells the app drew**. Unknown ids → rejected.
2. Everything an AI produces is a **JSON section** pasted through the existing `apply_paste` (schema-generated instructions, all-or-nothing, readable errors). Same machinery works for Claude-with-tools and for any chat AI by copy-paste.
3. The plan must **survive narration edits**: beats have persistent ids + text hashes; only changed beats are re-planned; compiled scene_plan uses **phrase anchors from the beat text**, not times.
4. The app **never silently accepts a weak result**: every beat ends as picture / diagram / card / reuse, or is listed in "needs attention".
5. Planning works **before audio exists** (script-first, like documentary practice); timings only refine it.

## 1. Data flow (files in `<video>/visual/`)
| stage | who | file | content |
|---|---|---|---|
| 0 beats | app | `beats.json` | split script into beats; ids, text hash, est. seconds, rule hints |
| 1 plan | AI | section `visual_plan` | per beat: what to show + search words + diagram/card briefs |
| 2 candidates | app | `candidates.json`, `sheets/<beat>.jpg` | numbered candidates per picture beat, evidence strength |
| 3 picks | AI/human | section `visual_picks` | candidate ids, diagram JSON, card text, detail/emphasis cells |
| 4 grids | app | `grids/<cand>.jpg` | picked images with a labelled 10×10 grid (for emphasis cells) |
| 5 compile | app | section `scene_plan` (+ `attention.json`) | the existing scene_plan the renderer already understands |

### 1.0 Beats (`beats.py`)
- Split each paragraph into sentences (existing `split_paragraphs`/sentence logic), merge short sentences: a beat = 1–2 sentences, target 4–9 s estimated (chars ÷ calibrated speech rate; `estimate.py`). Never split inside a sentence; a beat > 12 s est. gets a "long beat" warning and extra shots.
- Fields: `id` ("b01"… assigned once, never reused), `paragraph` (1-based), `text`, `sha` (sha1 of normalised text, 8 hex), `est_s`, `hints` (rules: 4-digit year/"BC/AD" → card/timeline; place names list → map/picture; words like "slope, flow, load, thrust, pressure, layers, how" → diagram; capitalised proper nouns → picture), `t0/t1` (null until audio exists).
- Re-split after a script edit keeps ids: per paragraph, exact `sha` match keeps the id; else best token-Jaccard ≥ 0.5 keeps the id and marks `changed`; unmatched new beats get new ids (`new`); unmatched old beats become `orphaned` (kept in the plan files, not compiled, listed in attention).

### 1.1 `visual_plan` (AI round 1) — what to show, in words
```json
{"section":"visual_plan","name":"ep95","data":{"beats":[
 {"beat":"b01","show":"picture","must_show":"a Roman aqueduct with tall arches crossing a valley",
  "queries":["Pont du Gard","Roman aqueduct arches"],"avoid":"tourists, modern maps","era":"Roman, 1st century","place":"Nîmes, France","shots":2},
 {"beat":"b02","show":"diagram","diagram_brief":"channel falls gently from source to city; drop labelled exaggerated","shots":1},
 {"beat":"b03","show":"card","card":{"title":"19 BC","text":"Agrippa orders the water of Rome"}},
 {"beat":"b04","show":"hold","note":"keep b03's picture, new framing"}]}}
```
- `show`: picture | diagram | card | hold. `queries` ≤3 **concrete things** (names, objects, places), not topics; `avoid`, `era`, `place` are free text used for filtering/ranking and for the human. `shots` 1–4 (default from `est_s` ≈ one per 3.5 s; matches the "2–3 visuals per 10 s" rule). Every beat must appear; missing beats are listed, the app proposes `show` from hints.
- Instructions text generated from this schema (existing `docs()`), plus a short "how a documentary editor thinks" brief (§5 skills).

### 1.2 Candidates (`candidates.py`)
- For each `picture` beat: run `assets.search` for each query over `channel_look.sources` (injectable `get`, results cached by (query, sources) in `visual/search_cache.json`, polite rate limits).
- Candidate id = 4 chars of base32(sha1(source|id)) → **stable across re-runs**. Stored once in `candidates.json`: all asset fields (already licence-verified by `assets.py` and `spec.Asset`), `thumb`, `beats` it appeared for.
- **Noise demotion:** a candidate returned for ≥3 beats whose queries share no content word is `demoted` (keyword soup: statue, necklace, vase seen in tests).
- **Evidence strength per beat** (rule-based, label says "title/date overlap", NOT image content): strong = ≥1 non-demoted candidate whose title/creator/date contains ≥2 content words from `must_show`+`queries`+`place`; medium = 1 word; weak = only demoted/context; none = no results. Drives the attention list and tells the AI/human "prefer diagram" when weak/none.
- `sheets/<beat>.jpg`: contact sheet with candidate ids burned in (existing `finder.contact_sheet`, extended); text packet lists id, title, creator, date, licence, size.

### 1.3 `visual_picks` (AI round 2/3) — merge-by-beat
```json
{"section":"visual_picks","data":{"beats":[
 {"beat":"b01","picks":["K7F2","Q91A"],"detail":[{"pick":"K7F2","cells":"C3:F6"}],
  "emphasis":[{"pick":"K7F2","cells":"D4:E6","cue":"box","at":"tall arches","label":""}]},
 {"beat":"b02","diagram":{ ...diagram JSON (validated by diagram.validate)... }},
 {"beat":"b05","picks":[],"fallback":"diagram"}]}}
```
- `picks` ids must exist in `candidates.json` for that beat (or be `own:<name>` for a user file registered in the app). `detail`/`emphasis` cells like "C3:F6" refer to the labelled grid image of that pick (columns A–J, rows 1–10 over the picture's own aspect); app converts to fractions → `Crop`/`Annotation`. `cue` ∈ box|highlight|spotlight|arrow|check|cross|label|number|ellipse. `at` = words in the beat where the cue appears.
- Pasting merges by beat id (explicit `null` clears); validation is all-or-nothing per paste. A picture beat with fewer picks than `shots` gets `detail` crops of pick 1 (explicit cells if given, else generic auto crops).
- No-vision AI: may fill `picks` from titles only and leave geometry empty; those beats are marked "geometry pending" (human clicks it later, Phase 3).

### 1.4 Compile (`compile.py`) → existing `scene_plan`
Per beat in order → scenes: paragraph from beat; **`starts_at` = first ~5 words of the beat text** (first beat of a paragraph: empty). Extra shots inside a beat start at evenly spaced word positions (also phrases from the beat text, extended until unique within the paragraph, else dropped → `_spread`). `asset` rebuilt from `candidates.json` (never from AI text) and re-validated (`spec.Asset`: host must match source; licence ∈ CC0/PD/CC-BY; `channel_look` limits). `hold` → previous asset with next auto crop. Diagram → `generated.kind=diagram`; card → `text_card`. `note` carries beat id + why. Output is idempotent; previous scene_plan kept as `scene_plan.prev.json`.

### 1.5 Needs-attention report (`attention.json`, level block|warn|info)
no pick and no fallback · fallback card on a beat that needs a picture · weak/none evidence but picture chosen · demoted candidate chosen · same asset within 4 beats without different crop · unresolved/pending geometry · stale beat (sha changed since plan) · orphaned beats · long beat > 12 s · shots/10 s below 2 or above 4 over any 30 s window · > 40 s without a non-photo visual · diagram > shot length (existing warning; plus planned "play-to-fit": speed diagram up to 1.6× when the shot is shorter than its duration, else cut+warn) · CC-BY without credit · channel_look licence violation · diagram caption missing (always auto-added) · fewer than N distinct assets.

### 1.6 Session API / packets
`Session.beats()`, `.plan_packet(round)` (markdown: instructions + beats / candidates; plus list of image files to attach), `.find_candidates(on_status)`, `.compile_visuals()`, `.attention()`. Packets written to `visual/packets/` so copy-paste AIs get one file per round. With a tool-using AI (Claude in a session) rounds collapse into direct calls.

## 2. Build order (each step has its own tests; renderer untouched)
1. `beats.py` + tests (split, merge, ids survive edits, hints, est seconds).
2. `vplan.py` schemas (`visual_plan`, `visual_picks`), registered in `spec.SECTIONS` so `docs()`/`apply_paste` work; tests incl. reject URLs/unknown ids/bad cells.
3. `candidates.py` (ids, cache, demotion, evidence) with fake `get`; contact sheet ids.
4. `grid.py` (grid overlay + cell parsing → fractions) + tests.
5. `compile.py` + attention report; golden test on `demo_script.json` (6 paragraphs) → valid scene_plan that `timeline.resolve` accepts.
6. Doc fixes already known (annotations default, crop vs annotation coordinates, phrase matching rules).
7. Diagram "play-to-fit" + `diagrams/` presets library; pacing check.
8. Session wiring + packets; end-to-end dry run with Claude as the AI on a new script (3 scripts × ~20 beats), metrics: beats with accepted picture, diagrams valid first pass, human minutes.

## 3. Explicit non-goals in Phase 1
Image-text relevance ranking (Phase 2, measure first), automatic box detection, generative images, UI screens (Phase 3), new archives (to be decided by research), music/sfx.

## 4. Risks I already see
- Beats from sentences may not match how an AI thinks of "scenes"; sentence merge rule is a guess (to evaluate on real scripts).
- Phrase anchors fail when a phrase repeats or ASR/aligner words differ from script words (`find_phrase` needs exact token match).
- Evidence strength from titles is weak; archives have poor coverage of technical beats → many diagrams; risk of repetitive look ("inauthentic content").
- Grid cells at 10×10 are coarse for small targets; AI cell reading accuracy unmeasured.
- Prompt injection: archive titles/creators and script text flow into AI packets.
- Merge-by-beat pasting can leave inconsistent state (picks for a beat whose plan changed).

## 5. Skills to write from the first videos (`skills/*.md`, any AI can follow)
`01-script.md` (write beat-friendly scripts: concrete nouns, one claim per sentence, no filler) · `02-visual-plan.md` · `03-pick.md` (judge a candidate: matches claim, era, no anachronism, not decoration) · `04-diagrams.md` (JSON diagram recipes: arch, siphon, slope, timeline, map route, before/after) · `05-emphasis.md` (when to box/zoom/check; max 2 cues) · `06-package.md` (title/description/chapters/credits). Each skill = rules + 2 worked examples from real episodes + failure list; validated by a cold AI run.
