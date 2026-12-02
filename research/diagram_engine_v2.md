# Diagram engine v2: what to draw, what is missing, what to build first (2026-12-02)

Labels: OPENED = I read the full text or page this session. ABSTRACT = abstract only. SEARCH-ONLY = search snippet. UNVERIFIED = no source. JUDGEMENT = mine. Prototype: `research/diagram_lab/` (4 recipes, all valid, renders 0.25 s per video-second at 960x540, 0.92 at 1080p).

## Bottom line
The engine already carries load arrows, build-ups, timelines and comparisons. It stops at mechanisms (no rotation), textures (no hatch or repeat), curved arrows, label plates, groups and portrait. Build groups/stagger, repeat, curved arrow heads, rotate, hatch and label plates first, and put a parameterised recipe layer above the JSON so the AI fills 5-10 parameters, not 200 coordinates.

## 1. Visual types ranked (value x feasibility, each 1-5, both JUDGEMENT)
| # | Type | V | F | Score | Note |
|---|---|---|---|---|---|
| 1 | Load/force arrows on a structure | 5 | 4 | 20 | recipe 1 |
| 2 | Layered build-up / cross-section | 5 | 4 | 20 | recipe 2; textures cost elements |
| 3 | Step-by-step assembly or construction | 5 | 4 | 20 | recipe 1 (stones in pairs) |
| 4 | Proportional timeline + moving marker | 4 | 5 | 20 | recipe 3, cleanest |
| 5 | Before/after side by side | 4 | 4 | 16 | recipe 4; no wipe |
| 6 | Exploded / labelled parts | 4 | 4 | 16 | move + leader lines |
| 7 | Bars / scale comparison | 4 | 4 | 16 | grow + counters |
| 8 | Number counters | 3 | 5 | 15 | count step |
| 9 | Arch/vault stress (thrust line) | 5 | 3 | 15 | needs repeat, curve |
| 10 | Gear/lever/pulley mechanism | 5 | 3* | 15 | *1 today: no rotation |
| 11 | Water in pipes/channels | 4 | 3 | 12 | siphon preset exists |
| 12 | Process / cause-effect flow | 4 | 3 | 12 | no text box |
| 13 | Plan view with highlights | 4 | 3 | 12 | polygons + grid |
| 14 | Dimension / ruler ("how big") | 3 | 3 | 9 | hand-built brackets |
| 15 | Route with marker (schematic) | 4 | 2 | 8 | real maps = `visual_code/map_route.py`, not this engine |
| 16 | Hierarchy / family tree | 3 | 2 | 6 | |
| 17 | Cycle diagram | 3 | 2 | 6 | needs curved arrows |
| 18 | Line chart | 3 | 2 | 6 | axes by hand |
| 19 | Isometric cutaway | 5 | 1 | 5 | needs 3D; not worth it |
| 20 | Zoom callout on a picture | 4 | 0 | n/a | belongs in `annotate.py`, needs images |

Evidence (all lab studies on students; none on history/engineering YouTube):
- Tversky, Morrison, Betrancourt 2002 (OPENED): animation fits change over time, sequence and causal flow; it must be "slow and clear enough" to perceive; fine angle/length differences are not apprehended, so schematic gross categories are enough.
- Heiser & Tversky 2006 (OPENED): diagrams without arrows read as structure, with arrows as function. Arrows turn a picture into a mechanism explanation.
- Berney & Betrancourt, 2-page EARLI version (OPENED; journal version SEARCH-ONLY): 61 studies, N = 7,036, animation over static g = 0.226. System-paced beat learner-paced; iconic/schematic pictures beat abstract charts/maps. Small effect, high heterogeneity (I2 = 78%).
- Mayer, Howarth, Kaplan, Hanna 2018 (OPENED): revealing 3-4 steps one at a time beat all-at-once, d = 0.34. Mayer chapter (OPENED, summary only): median d = 0.98 over 3 tests, strongest when material is complex, fast and learner inexperienced.
- Signalling: Schneider et al. 2018, 103 studies, retention g+ = 0.53, transfer 0.33 (ABSTRACT, carried from `annotation_research.md`, not re-opened). Stacked cue types may hurt, Ma 2026 (ABSTRACT, same file).
- Gap: segmenting was tested with learner pacing. Whether built-in pauses in a narrated video give the same gain is UNVERIFIED; staggered reveals are my judgement.

## 2. Prototype: what happened (details in `diagram_lab/README.md`)
Good: timeline (counters, bracket and marker move in sync); arch (9 wedge stones, keystone, force path, thrust); before/after; road layers (grow upward reads as construction).
Poor or impossible:
- Wedge stones and gravel needed a generator script. An AI without code would hand-compute 9 polygons; an earlier AI-authored arch lacked voussoirs (`visual_pipeline_plan.md`, n = 4, one model).
- Road recipe used 43 of 60 elements and 43 steps for a crude texture: caps block richer drawings.
- Arcs have no arrowheads (I faked them with separate arrows); thick arcs look beaded; dashed arrows render as scribbled dots (`png/limit_dashed_arrows_v1.png`).
- No wrap, no label plates: I split "outward thrust" into two texts. The validator checks text vs text only: my first drafts put green text on a pier and an arrow through a heading, both passed.
- No wipe (a cover rect cannot leave the canvas), no sag/morph, no rotation, filled circles capped at r 20.
- 9:16 is a small 16:9 picture centred in a tall frame (about 65% empty); spec 4 fails validation at text scale 1.3.

## 3. Smallest schema additions (data only, no expressions)
| Order | Addition | Fixes | Est. size (guess) |
|---|---|---|---|
| 1 | `group` on elements; steps may target a group; `stagger` seconds | 9 stone steps become 1; step cap | 25 lines |
| 2 | `repeat: {n<=40, dx, dy, rot, about}` generates `id_0..id_n` | stones, gravel, slabs, gear teeth | 30 |
| 3 | `head` on polyline/arc; `smooth` through 3+ points | curved load paths, cycles | 25 |
| 4 | `rotate` field and step (degrees, `about`) | levers, gears, pulleys, tilted beams | 35 |
| 5 | `hatch: {angle, gap}` / `dots` fill, clipped | cross-sections without 18 points | 25 |
| 6 | `label` element: text on plate, `max_width` wrap to 3 lines; validator checks text vs shapes | legibility, no two-text hack | 40 |
| 7 | step `ease`; `follow` (point along a path); `theme` palette | marker on curves, style variety | 40 |
| 8 | circle with fill, no radius cap; `rect.radius` | wheels, pulleys, boxes | 10 |
| 9 | `aspect: "9:16"` (90x160 native); `camera` step (pan/zoom) | Shorts, detail zoom | large; later |
Safety: expand repeat/group before counting; raise the element cap to about 120 after expansion; every field numeric or enum. Pictures only by registry asset id, never a path. Template parameters stay outside the schema.

## 4. Plan
Recipe library: `studio/recipes/<name>.py`, each a pydantic params model plus `build(params, style) -> diagram dict`, then run through `diagram.validate`. The AI writes `{"recipe": "arch_load_path", "params": {...}, "style": {...}}`: labels, counts, spans, source note. Pure-JSON `$var` templates are too weak (no trig), so recipes are reviewed repo code and only the params are AI data. `skills/diagram_recipes.md` lists when to use each. Start with the 4 in `diagram_lab` plus bars, exploded parts, process flow, siphon, slope. Raw JSON stays as the escape hatch.
Originality (YouTube's inauthentic-content wording, OPENED in `drawn_visuals.md`: "looks like it's made with a template"):
- Every recipe requires video-specific strings, numbers and a `source` line; reject generic placeholders.
- Seed variants from the video id: mirror, label side, reveal order, stone count, palette.
- Cap diagram time to a share of runtime; mix with archive images (JUDGEMENT).
Style presets: `theme` maps role names (`load`, `support`, `water`, `new`) to colours, so recipes never hard-code colours. Themes: parchment (now), blueprint (grid background, light lines), night slate, terracotta; one colour-blind-safe set from Okabe-Ito (OPENED in `annotation_research.md`). Layout presets: centred, labels-right, split. Keep one theme per series, vary layout per video.

## Not done
Additions not implemented; line estimates are guesses. No LLM authored raw v2 JSON. 9:16 tested on spec 3 only. Spec 3 dates unchecked.
