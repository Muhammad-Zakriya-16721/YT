# 07-image-prompts: three visual looks + one prompt per beat

Checked 2026-12-02; Flow changes fast. Tags: **[O1-O4]** opened today (O1 developers.openai.com/api/docs/guides/image-prompting, O2 deepmind.google/models/gemini-image/prompt-guide/, O3 blog.google/products-and-platforms/products/gemini/prompting-tips-nano-banana-pro/, O4 deepmind.google/models/gemini-omni/prompt-guide/). **[R]** = in `research/chatgpt_images_facts.md`, `flow_facts_prompting.md`, `verify_flow_v2.md`, `youtube_policy_ai_media.md`. **[J]** judgement. **[U]** no source found.

## 1. Purpose and inputs
Turn a narrated video's beats into (a) THREE candidate visual looks, then (b) one paste-ready prompt per beat for ChatGPT Images or Google Flow (Nano Banana images; Omni/Veo clips).
Inputs (ask if 1-3 are missing):
1. Beat table `id | paragraph | sha | est_s | text` (01-script).
2. Topic and era (place, years).
3. Per beat: claim status (documented / disputed / legend / speculation / frame) and tool (`chatgpt`, `flow_image`, `flow_clip`).
4. Beats marked clip by the user.
5. Video aspect: 16:9 or 9:16.

## 2. Output
One JSON object, nothing else. `block` is our one added field: the look as a paste-ready string.
`{"looks":[{id,name,description,palette,medium,lighting,negatives,block,sample_prompt}],"chosen_look":null,"beats":[{beat,kind,prompt,aspect,tool,notes,claim_status,ai_class}]}`
- `kind`: `still|clip|animate_still|diagram|none`. `none` = no AI media; `prompt` is `""`, `notes` says what to show instead (archive picture, app diagram, title card).
- `chosen_look`: `null` until the user picks, then the look id.
- `ai_class`: `photoreal` if a viewer could mistake it for a real photo or film, else `stylised`; unsure = `photoreal`.
- `notes`: settings, 2-4 anachronism traps.

## 3. Procedure
1. **Analyse.** Per beat, name the one thing a camera could see (place, object, person, machine).
2. **Propose 3 looks**, each with a reason tied to topic, era and tone, differing in MEDIUM, not just colour; at most one photoreal. Documented engineering: reconstruction or technical-illustration looks. Legend/disputed: clearly stylised media (fresco, woodcut, ink, paper cut-out) so it cannot pass as evidence [J]. Write each `block` (R3) and a `sample_prompt` for beat 1. Return `chosen_look: null` and stop.
3. User picks. Set `chosen_look`.
4. **Write prompts** (R1-R15; dialects in section 5), then run section 6.
5. **Anchor.** Tell the user to generate beat 1 first and attach the best result to every later prompt, with its role named [O1, O2].

## 4. Hard rules
**Look and consistency**
- **R1** Every prompt contains the chosen `block` character for character. Test: string search. [O1: "restate critical constraints if the result drifts"; "Repeat the appearance constraints"]
- **R2** From beat 2 on, name the anchor image and its role: "Image 1 is the style reference: match its palette and medium." [O1, O3: one role per image]
- **R3** A block has, in order: medium, 3-5 named colours, lighting (direction, time, quality), framing or lens cue, texture. Concrete words, not "epic". One word per idea; no synonym swaps between beats [J]. [O1: camera specs are "cues for appearance, not a guarantee"]
- **R4** One subject, one action per prompt [J].
- **R5** Name materials, tools, garments, with place and year from the script. [O1: "Name the place and date"; O2: use "historical eras"]

**Accuracy**
- **R6** Use only era, place, objects and dates the script or its sources state; add no named people, battles or inscriptions [J, 01-script R1]. List 2-4 anachronism traps in `notes` (Roman: no stirrups, gunpowder, glass windows, steel tools). Google lists no history failure modes [R, U]: human review is the control [O1: "inspect clothing, staging, and surroundings"].
- **R7** People are invented and anonymous. No real person's likeness; no living or recently dead person; ancient named figures only as stylised art [R, J].
- **R8** Legend, disputed, speculation: `ai_class` stylised, `notes` say "illustration of a legend/disputed account, not evidence", narration says the status aloud [R]. Never sepia "found photo", fake archive stamps or source-like captions [R, J].
- **R9** Diagram or cutaway: "scientifically accurate cross-section" [O3]; list every part in order; ask for NO labels (captions are added in the app). Parts and numbers come from the script; check each part [O1, O3]. Exact figures: use the app's diagram, `kind: none`.

**Text and marks**
- **R10** Every prompt ends with a text ban in the tool's form (section 5); writing-prone surfaces (milestones, banners, shields, scrolls, signs, books) are "blank, unmarked". [O1: "ask for no extra text"; O3: small text "may not work perfectly"]
- **R11** Never ask for words in the image; captions are added in the app [R].

**No concrete visual**
- **R12** Abstract beat: ONE of a representative object or place from the script, a diagram (R9), or `none`. Never invent a filler scene.

**Clips**
- **R13** Clip or animate_still only for beats the user marked clip. One idea, "In a single continuous shot, no scene cuts" [O4, R]; motion small and named: "Only this changes: ..." [R S11]. "Make it move" is weak [R S13].
- **R14** One aspect per prompt, matching the video. Flow video documents only 16:9 and 9:16 [R]; Flow image ratios are not listed [U]: state the ratio in the prompt [O2, O3] and check the file. Both ratios double credits [R].

**Honesty**
- **R15** Set `ai_class` on every beat. The user ticks Studio "AI use = Yes" if any beat is photoreal or borderline [R]. Never call results "real" or "archival".

## 5. Tool dialects
**ChatGPT Images** [O1, R]: sections Scene / Subject / Details / Composition / Style / Constraints. Say "16:9 landscape" or "9:16 portrait" and use the ratio menu (menu items [U]); check real shape. API 1536x864 / 864x1536 (our arithmetic). Direct negatives work: "No text, no letters, no watermarks, no logos, no modern objects."
**Flow images (Nano Banana)** [O2, O3, R]: one paragraph; ratio in the prompt; negatives as absences: "a scene with no modern objects, signs, lettering or logos". Name each reference's role; consistency "may vary" [O3].
**Flow clips** [R S9, S12]: Veo order camera, subject, action, context, style. Omni has no negative field: write "Do not show text or modern objects." in the prompt.
**animate_still**: "Start from the provided image. {slow push-in | locked-off camera}. Only this changes: {smoke rises, dust drifts, cloth moves in wind}. Keep composition, figures and architecture unchanged. In a single continuous shot, no scene cuts. Do not add objects, text or morphing." [R S12, O4]

## 6. Self-check (all yes)
JSON parses; `chosen_look` null or a real id; every non-`none` prompt contains the `block` (script it); every prompt has ratio and text ban; 2-4 traps per beat; no real person named; legend/disputed beats stylised or flagged; clips only where marked; one idea per beat.

## 7. Per-image review (user, every file)
1. Text, numbers, fake symbols; zoom into corners for any visible mark.
2. Anachronisms: clothing, tools, materials, architecture, glass, plastic, wires.
3. Hands, extra limbs, faces, cloned crowd figures.
4. Matches the anchor: medium, palette, light direction.
5. Matches the narration line; nothing else dominates.
6. Diagram: each part and order match the script.
7. Aspect right; subject survives the app's crop.
8. Photoreal: AI label, "AI use = Yes". Legend that looks like evidence: reject.
Rejected: add "previous result had X" to the prompt.

## 8. Worked example A: documented (Roman roads, 4 beats, 16:9, ChatGPT)
Beats: 1 "The Via Appia was begun in 312 BCE" (still); 2 "A Roman road was built in layers" (diagram); 3 "Milestones marked each Roman mile" (still); 4 "The word road tells us nothing about the policy behind it" (frame, abstract, so `none`). Validated JSON:
```json
{"looks":[{"id":"L1","name":"Reconstruction painting","description":"Sober museum-style reconstruction; fits documented engineering.","palette":"travertine, umber, olive, slate","medium":"matte gouache","lighting":"low raking sun from left","negatives":"no text, no modern objects, no watermark","block":"Matte gouache reconstruction painting, travertine cream, umber, olive and slate palette, low raking sun from the left, soft shadows, visible brush texture. No text, no modern objects, no watermark.","sample_prompt":"Roman laborers paving a road, 312 BCE, 16:9. Style: Matte gouache reconstruction painting, travertine cream, umber, olive and slate palette, low raking sun from the left, soft shadows, visible brush texture. No text, no modern objects, no watermark."},{"id":"L2","name":"Engineer's ink and wash","description":"Technical plates; suits cutaways and tools; clearly an illustration.","palette":"sepia, pale blue","medium":"pen and wash","lighting":"flat even","negatives":"no text, no modern objects, no watermark","block":"Pen and watercolor wash on bone paper, sepia ink and pale blue palette, flat even light, clean linework. No text, no modern objects, no watermark.","sample_prompt":"Roman laborers paving a road, 312 BCE, 16:9. Style: Pen and watercolor wash on bone paper, sepia ink and pale blue palette, flat even light, clean linework. No text, no modern objects, no watermark."},{"id":"L3","name":"Documentary photoreal","description":"Most immersive; needs AI label and closest anachronism checks.","palette":"ochre, grey, sky blue","medium":"photoreal photograph","lighting":"golden hour","negatives":"no text, no modern objects, no watermark","block":"Photorealistic documentary photograph, 35 mm look, ochre, stone grey and sky blue palette, golden hour side light, natural grain. No text, no modern objects, no watermark.","sample_prompt":"Roman laborers paving a road, 312 BCE, 16:9. Style: Photorealistic documentary photograph, 35 mm look, ochre, stone grey and sky blue palette, golden hour side light, natural grain. No text, no modern objects, no watermark."}],"chosen_look":"L1","beats":[{"beat":"1","kind":"still","prompt":"Scene: central Italy, 312 BCE. Subject: anonymous Roman laborers setting basalt paving stones on a new straight road. Details: wooden rammers, gravel baskets, linen tunics. 16:9 landscape, wide. Style: Matte gouache reconstruction painting, travertine cream, umber, olive and slate palette, low raking sun from the left, soft shadows, visible brush texture. No text, no modern objects, no watermark.","aspect":"16:9","tool":"chatgpt","notes":"Generate first; use as anchor. Traps: stirrups, steel tools,","claim_status":"documented","ai_class":"stylised"},{"beat":"2","kind":"diagram","prompt":"Subject: scientifically accurate cross-section of a Roman road, layers bottom to top: compacted earth, large stones, gravel, paving stones. No labels, arrows or text. Image 1 is the style reference: match palette and medium. 16:9 landscape. Style: Matte gouache reconstruction painting, travertine cream, umber, olive and slate palette, low raking sun from the left, soft shadows, visible brush texture. No text, no modern objects, no watermark.","aspect":"16:9","tool":"chatgpt","notes":"Layer order must match the script's sources.","claim_status":"documented","ai_class":"stylised"},{"beat":"3","kind":"still","prompt":"Subject: a plain cylindrical stone milestone beside a paved road, blank and unmarked. Image 1 is the style reference. 16:9 landscape, medium shot. Style: Matte gouache reconstruction painting, travertine cream, umber, olive and slate palette, low raking sun from the left, soft shadows, visible brush texture. No text, no modern objects, no watermark.","aspect":"16:9","tool":"chatgpt","notes":"Reject if any marks appear on the stone.","claim_status":"documented","ai_class":"stylised"},{"beat":"4","kind":"none","prompt":"","aspect":"16:9","tool":"chatgpt","notes":"Abstract frame beat: app title card or archive map.","claim_status":"frame","ai_class":"stylised"}]}
```

## 9. Worked example B: legend (Archimedes and the burning mirrors, 3 beats, 16:9, Flow)
Beats: 1 "The story says Archimedes burned Roman ships with mirrors" (legend, still); 2 "Sources disagree on whether this was possible" (disputed, abstract); 3 "In the tale, a sail begins to smoke" (legend, animate_still).
Looks: **L1 Fresco** (plaster texture, terracotta, ochre, faded blue, flat light; looks like wall art). **L2 Woodcut** (black ink on cream, hatching, one red accent). **L3 Oil painting** (dusk, warm against cold). Recommend L2.
Beat 1 (`flow_image`, stylised): "A woodcut print of ancient Syracuse harbor, 212 BCE: anonymous soldiers on a city wall angle polished bronze shields toward a wooden warship at sea. Wide shot, 16:9. Style: woodcut print, black ink on cream paper with one red accent, dense hatching, bold outlines, flat light. A scene with no text, lettering, modern objects or logos."
Beat 3 (`animate_still`, `flow_clip`, 16:9, 6 s): "Start from the provided image. Locked-off camera. Only this changes: thin smoke rises from the ship's sail, sea ripples gently. Keep composition and figures unchanged. In a single continuous shot, no scene cuts. Do not add flames, objects, text or morphing."

## 10. Failure list
Block paraphrased, not pasted. Mood words instead of material and light. Two subjects in one prompt. Text on milestones, shields, banners, books. Named real people. Stirrups, plate armor, glass windows, modern paving on ancient scenes. Legend rendered photoreal or as "found photo". Clips with big motion. Invented scene for an abstract beat. No anchor image. Ignoring a corner mark.
