# Cold-AI critique of phase1_plan_v1.md (visual_plan / visual_picks)

Method: split demo_script.json by hand (6 one-sentence paragraphs, so 6 beats), wrote `visual_plan` for all 6, then `visual_picks` for b02 (diagram) and b03 (invented candidates K7F2, Q91A, M3XD, 8TCW). The diagram validated first try (rc=0). Only the diagram could be machine-checked: `visual_plan`/`visual_picks` are not in `spec.SECTIONS` yet. Scratch: /tmp/cold_ai/.

## Size
Draft about 1,500 words (3.5-4k tokens) plus diagram reference 800 words (2k tokens): about 6k tokens, fine for a chat AI. But it is a design doc, not AI instructions: the rules an AI needs are scattered over §1.0-1.5. Write one short page per round.

## Ambiguities / contradictions
1. "a beat = 1-2 sentences, target 4-9 s" vs "Split each paragraph": every demo paragraph is 1 sentence of about 3-6 s, so b01 and b06 are under 4 s. May short beats merge across paragraphs? The AI also has no `est_s` unless the packet lists it (I guessed about 14 chars/s). Fix: packet lists `id, paragraph, text, est_s, hints`; "never re-split; a beat never crosses a paragraph".
2. "`shots` 1-4 (default from est_s ≈ one per 3.5 s)": no rounding rule (5.5 s gives 1 or 2?). Do card/diagram beats take `shots`? Two shots of a diagram is undefined. Fix: "shots = round(est_s/3.5), min 1; omit unless overriding; picture beats only".
3. `hold`: example note "keep b03's picture, new framing" but compile says "previous asset with next auto crop". Hold after a diagram/card, or of a non-adjacent beat, is undefined. I avoided it. Fix: `{"show":"hold","of":"b03"}`, `of` must be a picture beat.
4. `must_show/queries/avoid/era/place`: required or optional? Examples omit them on diagram/card beats; may they be ""? What is `must_show` for if ranking is title-word overlap only (§1.2)? How to pick queries? Fix: list what each source holds (Cleveland/AIC art objects, Wellcome prints, Wikimedia photos/maps) and say "1 broad + 1 specific query".
5. §1.3 ids "K7F2", "Q91A" vs §1.2 "base32": base32 has no 0/1/8/9, so Q91A is impossible. Name the alphabet and fix the examples, or the AI will "correct" ids.
6. Cells "C3:F6": inclusive or not? Single cell "C3"? Fix: state inclusive, show the fractions the app computes.
7. Cells are "over the picture's own aspect" but crops must be 16:9 (else "cropped around the centre"). A C3:F6 detail on a 4:3 photo is 4:3 and gets trimmed, maybe cutting the target. Fix: app expands the cells to 16:9 around their centre, and the grid image shows it.
8. `emphasis`: `label:""` clashes with cue name "label"; colour/duration/anim (in `Annotation`) not mentioned; `at` is "words in the beat" here but "matched in the paragraph" in spec.py; "max 2 cues" exists only in §5. Fix: list every allowed field with default, put the max in the schema.
9. `visual_plan` has "name":"ep95", `visual_picks` has none. Same envelope for both.
10. `{"picks":[],"fallback":"diagram"}`: who writes the diagram, and when? Is the plan's `diagram_brief` echoed in the round-2 packet?
11. Diagram `duration` is required but the draft never says what to use. STYLE needs the last 1.5 s still and a new element every 0.7-1.5 s; a 4.8 s beat leaves about 3 s of motion. I chose 5 s by guess. Fix: "duration = est_s rounded up to 0.5 s; 3 elements max under 6 s".
12. Abstract beats (b01 "moved water by gravity alone", b06 "still stand today"): the rule is not stated. Fix: "show a representative; do not hunt for a literal match".

## What an AI without vision cannot do
Judge candidate sheets, read grid cells, judge anachronism, check a box lands on the arches. The draft only says "leave geometry empty". Fix: instructions say "no image access: pick by title/date only, never output `detail`/`emphasis`"; add `"vision":false` to the picks envelope and have validation reject cells without it.

## Where I would hallucinate
Candidate ids (unknown ids are rejected, good); cell coordinates for unseen images; `era`/`place` ("Nimes, 1st century", unverified free text: say "leave empty unless the script states it"); diagram numbers such as real Roman gradients (say "no numbers unless the script gives them").

## Concrete changes
1. One page per round, with a filled example for each beat kind, using the demo beats.
2. A table: field | required for | default | may be empty.
3. Define the id alphabet, cell grammar (inclusive), `shots` rounding, `hold.of`, diagram duration rule.
4. Make "no vision" a declared mode. Put "the app computes all URLs and coordinates" in the AI instructions, not only §0.
