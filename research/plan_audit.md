# Plan audit: phase1_plan_v2 + user_media_plan (2026-12-02)
Read all named files; spot-checked `studio-app/studio` (S); notes = N. Y met, P partly, N not addressed.

## 1. User directives vs the two plans
1. **JSON-first**: "AI … scripting + image finding/choosing; app executes via JSON" (N:294); "NAMED saved presets is required" (N:93);. **P**: `visual_plan` pastes once in `spec.SECTIONS`; packets have no button before Phase 3; `style_bible` not in `PRESETABLE`; no scripting packet.
2. **No always-visible pills**: "remove always-visible L4/Drive/timing pills; info cards opened by a button" (N:298). **P**: media §6 specifies an always-visible "7 of 12" strip, per-card time header, credit budget.
3. **2-3 images per 10 s** (N:313). **P**: `shots=round(est_s/3.5)` gives 2-3.8; weak beats get crops of pick 1; a short clip freezes up to 4 s (media §4): the "slideshow" complaint again.
4. **Zoom/highlight/box/check marks**: no verbatim quote in notes (only "Annotation layer built", N:327); record it. **P**: v2 §6 gives 9 coarse regions; visual_pipeline_plan promised grids.
5. **1080p + 1440p** (N:341). **P**: Commons is fetched at 1600 px (S/assets.py:118); fetch warns below 0.8x width = 2048 px at 1440p (S/session.py:219). v2's ">=1600 px" rule is 1080p-only.
6. **Shorts 9:16** (N:353). **P**: v2 silent; the long-side rule is wrong when vertical is judged on the short side (S/session.py:218); no long-to-Short path.
7. **Render time irrelevant** (N:341), **voice consent note** (N:38): **Y**.
8. **Two accounts** (new = real work, old = Claude's tests, N:237). **N**: no word on where Drive data, Flow plan, fixtures live.
9. **"1 video per 2 days + shorts"** (N:341) vs "10-14 min biweekly" (N:267). **N**: unresolved; no plan budgets human minutes.
10. **"No guessing; verify facts"** (CLAUDE.md). **P**: no claim-check stage (N:331); media plan did not re-open its pages (line 2) vs WORKING_RULES 15.
11. **First videos produce `skills/*.md`** (CLAUDE.md). **N**: skills come last (v2 §12), after 7 build steps.
12. **AI media for legends**: only second-hand ("the user's point", media §0). Record the quote.

## 2. Contradictions and gaps
**Between the plans**
- Ids: `12.3` (v2 §4), `m12.1` (media §2), file `m12_1.mp4`. Media items are uploads, not candidates.
- `show`: v2 picture|diagram|card (`hold` became `reuse_of`), but visual_pipeline_plan (named in CLAUDE.md) still has `hold`. Media adds `show:media`, `media_request`, `claim_status`, absent from v2's field table.
- Flow stills are "annotated/zoomed as normal pictures" (media §4), but `Scene.media` excludes asset/crop/annotations and `Asset` needs a pinned https URL (S/spec.py:112-128). `"own"` already sits in `ChannelLook.sources`/`Asset.source` (spec.py:73,112), though v2 drops it.
- `claim_status` is set after voice, but "narration must say aloud it is legend" forces a script edit: audio reset, `changed` beats block compile. It belongs in the script stage.
- Human ticks (licence seen, text reviewed, legend said, media accepted, "what is new") have no store; every write path is an AI-pasteable section, so ticks are forgeable. Needs app-only `review.json` keyed by (beat sha, item).
- No build step draws the on-screen credit (v2 §5) or AI label (media §5). `credit_entries` reads `sc.asset` only (S/session.py:337): media uncredited. `Seg` has no media field; media scenes warn "no image yet" (S/timeline.py:164).
- Separate busy flags (`_vt`, media jobs); `shot_target_s` 4.0 vs v2's 3.5.

**Against code**
- `visual_plan` keeps app-owned `next_id/tok0/sha` in a pasteable section; a schema change drops it on open (S/session.py:82).
- Beat tag in `Scene.note` is free text, UI-editable, AI-forgeable: add `Scene.beat`.
- A source missing from `SOURCE_HOSTS` gets no host pin (spec.py:128); Rijksmuseum/Met need entries.
- `finder.run` writes another `candidates.json` shape (finder.py:95) and burns cell numbers, not `12.3`.
- `SyncQueue.flush` waits 60 s; media files are up to 500 MB.
- Paragraph count is frozen (S/session.py:123): adding a sentence needs a new video.
- Colab ffmpeg version is not in notes; media chain tested on 6.1.1 only.

## 3. Assumptions and top-10 risks
Unstated: AI has vision and image upload; ~100 beats/video; human time under ~3 h/video; voice before visuals; Commons allows ~200 req/min; Flow output is monetisable, watermark-free.

1. Round trips + review exceed the time budget. *Test*: run rounds 1+2 by hand in a chat on 20 beats; time it, note upload limits, bad JSON; x5.
2. Coverage: about 1 in 5 technical beats has a picture (N:360), so videos turn diagram-heavy and templated (inauthentic-content risk). *Test*: `finder.run` on the first real script; pass = 50% of beats with 2+ clear 1600+ px candidates.
3. Design untested end-to-end; v1 to v2 changed nine core items; media unreviewed. *Test*: step 0.
4. Scripts contain wrong facts. *Test*: check 20 claims against primary sources.
5. Flow unknowns: watermark, commercial terms, download size/fps, quota (~16 s/day free), Veo 3.1 retires 2026-12-05. *Test*: one clip, `ffprobe`, read Terms.
6. Colab ops: 500 MB upload via proxy, Drive copy speed, ffmpeg filters. *Test*: 200 MB upload; time a 500 MB Drive copy; `ffmpeg -version`.
7. Source access: Commons 429, Met bot wall. *Test*: 60 Commons searches at 1.5 req/s from Colab; count 429.
8. Commons PD labels are uploader claims. *Test*: verify provenance of 20 files.
9. Silent wrong picture after script edits. *Test*: v2 §10 round trip on real aligned audio.
10. Gates rubber-stamped (~100 ticks) or forged. *Test*: count ticks in video 1.

## 4. Build order
Wrong as written: dry run is step 8, media after step 4, skills last.
0. **No code, ~1 day**: video 1 with existing tools. Script with `sources`; voice; `finder.run` on ~20 beats; Claude writes `scene_plan` JSON (assets, diagrams, `starts_at`); draft; final. Log human minutes, coverage, JSON failures; draft skills 01-03. Meanwhile the user runs risk tests 5-7.
1. **Smallest build**: `beats.py` (`tok0`, `est_s`, `sha`) + `visual_plan` (beat, sha, show, picks from finder numbers, diagram, card, shots); compile via `set_section` under lock; `Scene.beat`; block on stale sha. No pool, demotion, evidence, vision, geometry, media.
2. Commons tactics, limiter, UA, Rijksmuseum, 1440p/vertical size rules (per step-0 coverage).
3. Packets/AI buttons if the user pastes into a non-tool AI; `review.json`.
4. Media backend after Flow answers: normalise, render branch, overlays, package credits.
5. Pool/demotion/evidence, licence re-read, originality ratio. 6. UI after the Colab test.

Defer: grid/vision geometry, `own`, SigLIP, Europeana/LoC, `reuse_of`, `clear`, play-to-fit, 9:16 media.

## 5. Questions for the user
1. Cadence: (a) long every 2 days, (b) long weekly + Shorts every 2 days, (c) long biweekly. **(b)**: unmeasured.
2. Image choice: (a) AI with vision, you skim by exception, (b) you approve each, (c) AI by title only. **(a)**: fits the cadence.
3. AI media: (a) legends only, (b) also atmosphere, (c) none in videos 1-3. **(c) plus one pilot clip**: Flow terms unknown; lead niche is documented.
4. AI label: (a) all AI media, (b) photoreal only. **(a)**: one rule.
5. CC BY-SA: (a) excluded, (b) allowed with credit. **(a)** until coverage numbers say otherwise.
6. Commons licence check: (a) tick every pick, (b) only uploader-claim PD and CC-BY, (c) trust API re-read. **(b)**.
7. Wikimedia UA contact: (a) repo URL, (b) throwaway email, (c) your email. **(a)**: notes say never use your email unasked.
8. Do re-framed crops count as new visuals? (a) yes, (b) only with a detail or cue, (c) never. **(b)**.
9. Shorts: (a) derive from the long plan, (b) separate script. **(a)**.
10. Accounts: (a) real work and Flow on new, old runs synthetic fixtures, (b) copy projects per test. **(a)**.
