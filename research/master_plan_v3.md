# Master plan v3 (2026-12-02) — supersedes phase1_plan_v2 / user_media_plan where they differ
Inputs: all `research/*` reports of 2026-12-02 (audit = `plan_audit.md`). User answers are in `notes/yt-history-channel-notes.md` (authoritative).

## Decisions (user)
- Pace: first 2 videos = 1 long per 3 days + Shorts; afterwards 1 long + Shorts every 2 days. Pipeline must get human time per video low; measure it on video 1.
- NO big diagram engine. Keep current JSON diagrams (+ the 2 presets). Escape hatch for good diagrams/animations: made OUTSIDE the app by Claude/Gemini (code -> rendered PNG/MP4) and imported through the media path; optional code slot only later, opt-in, sandboxed. Do not build groups/repeat/rotate/recipes now (diagram_engine_v2.md is parked reference).
- Visuals mix: mostly coded diagrams; archive images for documented topics; 3–5 Flow clips/video; stills from ChatGPT. Flow: one Pro account (user says no watermark; to verify with 1 test clip).
- AI label auto; legend/disputed segments = said aloud + on-screen tag. BY-SA stays excluded (verify_licences_v2). Wikimedia contact: throwaway/project email, stored in a settings file (NOT in code) — user still has to give it.
- First video: engineering (documented). Skills drafted so far: `skills/06-package.md`; `01-script.md` in progress.

## Build order (smallest first, each step tested + committed)
1. SLICE 1: `studio/visual/beats.py` (sentences via splitter, tok0 from prepare_paragraph, est_s, sha, persistent int ids) + minimal `visual_plan` section (beat, sha, show picture|diagram|card, queries, picks=ids from finder, diagram, card, shots) + `compile.py` -> scene_plan via `set_section` under lock, `Scene.beat` field, block on stale sha. No pool/demotion/evidence/grid/media.
2. Run video 1 end-to-end with Claude as the AI; log human minutes, coverage, JSON failures; draft skills 02–05 from it.
3. Sources (Commons tactics + limiter + UA from settings, Rijksmuseum, Met; size rules for 1440p/vertical: AIC max 1686 px).
4. Media import backend (after Flow test): probe/normalise/render branch/labels/credits; app-only `review.json` for human ticks.
5. Packets/AI buttons, claim_status in script stage, originality gate, pool/demotion.
6. UI last (after Colab test).

## Corrections adopted from the audit
Ids: archive candidates `12.3`; media items are uploads with their own ids `M1..` bound to a beat. `hold` dropped (use repeat of a pick with a different crop). Ticks never live in pasteable sections. Compile never overwrites untagged/manual scenes. `credit_entries` must include media. Re-framed crops count as new visuals only with a detail/cue.

## Tests the USER runs once (Colab/phone)
Flow 1 clip (watermark, download options, ffprobe, private YouTube upload label); 200 MB upload via share link; `ffmpeg -version`; 60 Commons searches at 1.5 req/s (count 429s).
