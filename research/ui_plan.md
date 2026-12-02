# UI plan (2026-12-02) — words-first, desktop-first, staged. Decided by the user:
- Picture review = **words-first transcript** (script as one document, images inline at the words where they appear), chosen for control. Desktop first; phone is not a goal.
- Approval = **AI checks everything thoroughly first** (flags + fixes), then **the user checks everything at the end** (full pass, not only flagged rows).
- Build in **more than 3 stages**, each ending in something usable.
Technical basis: `research/gradio_feasibility.md` (MEASURED locally, not on Colab): `gr.HTML(js_on_load, server_functions)` works for rich custom views; 200 thumbnails load in <1 s with lazy/IntersectionObserver loading; never put full-size originals in `<img>` (885 MB RAM) — always generate 400 px thumbs. Source of truth stays JSON (`visual_plan`, `scene_plan`): every UI action writes the JSON the AI/paste path also uses.

## Stages (one session each; brief written just before the stage starts so it is never stale)
| # | Stage | Usable result | Key content |
|---|---|---|---|
| A | Workflow buttons (`BUILD_UI1.md`, written) | video 1 can be made via buttons | beats table, plan paste, search, picks table, compile, packets, checklist |
| B | Transcript document (read-only) | see the whole video as text + pictures | script paragraphs with beat markers; inline thumbnail/diagram/card at each beat's first word; status chips (ok/needs pick/stale/blocked/flagged); click a beat -> side panel with details; lazy 400 px thumbs |
| C | Edit in the document | fix everything without JSON | change pick (candidate grid with numbers), switch picture/diagram/card, edit card text, diagram JSON editor + live frame, coarse crop/cue region, re-search one beat, undo; each action writes `visual_plan` |
| D | AI check + flags + final review | the approval flow the user chose | app checks (attention list) + AI-check packet/results shown as flags on beats; "Review all" mode: next/prev with keyboard, mark each beat reviewed (app-only `review.json`, not pasteable), export blocked until all are reviewed |
| E | Preview and render | see motion before the final | per-beat/range draft clip, timeline strip, render/cancel/progress, Shorts toggle, readiness checklist |
| F | Media section | add image/video/GIF at a beat | upload cards, probe/normalise, render branch, AI labels, claim tags (after the one-clip Flow test) |
| G | Audio side + new-video wizard | voice flow polished | wizard, voice import, "Heard back" mark per paragraph, stale-audio and estimate fixes, waveform dock |
| H | Design polish | looks like the prototype | 3-column layout, motion, empty/error states, a11y (keyboard alternatives, reduced motion), design tokens from `prototype.html` |
| I | Package and publish | upload sheet | rights/credits sheet, chapters, description, AI-use disclosure checklist, claim-status tags |
Order: A -> B -> C -> D -> E first (they make a full video reviewable); F after the Flow test; G, H, I afterwards. Re-decide the order after video 1.

## Rules for every stage
Stage brief <= 1 page; tests = fake-session handler tests + Playwright screenshots at 1440x900 (looked at); no new feature outside the stage list (extras go to `notes/ui_ideas.md`); stage ends with a short report and the user's own check; reload/reconnect must not lose state (state lives in the server session + JSON files).

## Known risks
Gradio custom HTML is the riskiest part (state sync, Colab proxy latency, reload mid-job: all unmeasured on Colab); stable beat ids are not persistent yet (a script edit renumbers beats) — fine while the script is frozen after the voice; the earlier mockup PNGs are lost, `studio-app/prototype.html` is the design reference.
