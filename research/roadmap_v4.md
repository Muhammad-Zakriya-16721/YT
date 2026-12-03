# Roadmap v4 (2026-12-02) — decisions after the user's last answers. Planning only; nothing here is built.
Rule from the user: stages are NOT competing versions. Each stage builds on the previous one; the user tests a stage, then the next starts. No placeholder tabs for unbuilt stages.

## Decided (user)
Compile: strict by default + "allow gaps" draft switch. Extras wanted: pick-time size warning, duplicate-image detector, credits preview, missing-contact banner — and the user wants me to think of MORE features and improve each. After Stage A schedule: skills 02–05, AI label + Legend/Disputed tag, new-video wizard + per-paragraph task deselect, estimate + info cards on the Script tab — plus any I find. Tabs: keep the code's names until a stage needs new ones. Words-first picture review, AI-checks-then-user-reviews-everything, desktop-first.

## Stages
| Stage | Content | Gate |
|---|---|---|
| A | `BUILD_UI1.md` (5 step cards, packets, search job, picks, compile + allow-gaps, checklist, info card, 4 extras) | user runs video 1 round 1 through it |
| A2 | the deferred power features (sort/search/zoom/rebuild sheets/raw JSON/history/reset), style kit (measured from video 1), key map | user tests A2 |
| B | Words tab: transcript document read-only (prototype exists in `design/wordsfirst_proto/`) | |
| C | Edit in the document (swap pick, show type, card text, diagram JSON editor + live frame, coarse crop/cue region, re-search one beat, undo) | |
| D | AI-check flags + "Review all" (app-only review.json; export locked until all reviewed) | |
| E | Preview/render in UI: per-beat draft clip, timeline strip, progress, Shorts toggle | |
| S | **Shorts maker (my addition)**: pick a beat range of a finished long video -> audio slice from episode.wav, scene-plan subset, vertical render; the user publishes a long video + Shorts every 2 days, so this is core, not optional | |
| L | AI label + Legend/Disputed/claim-status tags (decided, zero code today) + labels on screen + package checklist | before any AI media or legend video |
| W | New-video wizard + per-paragraph task deselect + estimates/info cards on the Script tab + "Heard back" mark | |
| F | Media section (Flow/ChatGPT/own image-video-GIF), after the one-clip Flow test | |
| H | Design polish (3-column, motion, a11y) | |
| I | Package & publish sheet | |
Skills 02–05 are written from video 1's real run (Stage A's end), not guessed.

## More features I propose (each small; the user picks per stage; NOT approved yet)
1. **Work log** (auto): time stamps per step per video, shown in the Info card only — to measure the real human time per video (the audit's top risk; target 3 days/video first, then 2).
2. **Image history across videos**: warn when an image was used in the last 3 videos (YouTube templated-content risk; the audit's originality gate).
3. **"What is new in this video" line** (one text field, saved with the project, required before Final): the cheapest enforceable originality check.
4. **Project export/import zip** (script, plans, candidates, rights) as a safety net beyond Drive sync.
5. **Run summary** after compile: counts of photos/diagrams/cards, shots per 10 s, sources, licences — feeds the style profile.
6. **Thumbnail helper** (stage T, later): frame + title text -> 1280x720 candidates; CTR matters and nothing in the plan covers thumbnails.
7. **Retention notes**: after upload paste the retention graph facts into the project notes, so skills improve from real data.

## How we build (user's question: sub-session vs md + copy-paste)
Option 1 (preferred, to confirm at first use): I start the build session myself with the Remote-session tools (`create_session` + `send_message`; they exist in this session), give it `BUILD_UI1.md`, read only its final report, then verify myself with a short script (fetch branch, run tests, grep for forbidden things) and merge. No copy-paste for you; my context stays small because I never read its transcript. Cost: the build session's tokens + my short verification.
Option 2 (fallback): you start the session with a one-line prompt, paste me its acceptance block; I verify the same way. Same cost for me; extra manual step for you.
Either way the briefs (`BUILD_*.md`) must be self-contained, with an acceptance block, so verification is cheap. The user's worry that md briefs cost more tokens is partly right: writing them costs once, but each build session then starts small instead of dragging this session's huge history, which is cheaper overall.

## Milestones (answer to "when will the UI be done?", 2026-12-02; estimates, not promises)
Observed: Stage A (8 sub-parts) took the build session ~45 min wall time, ~$6.4 of usage, plus my verification (~15 min). The real bottleneck is the user's test + feedback loop between stages (hours to a day), not coding.
- M1 "usable for video 1 visuals" = Stage A fix pass (pictures visible, Wikimedia picks work, better candidates, full-screen link). ~1 hour after the user's re-test.
- M2 "review in the Words view" = stages B + C + D (read-only document with thumbnails; edit picks/types/diagrams in place; AI flags + Review-all). ~3 stages, ~1 day of sessions with tests in between.
- M3 "full publishing loop" = E (preview/render in UI) + S (Shorts maker) + L (AI labels/claim tags).
- M4 "polished, complete" = W (wizard, Heard-back), F (media upload), H (design polish to mockups), I (package sheet). Several days; order can change after video 1.
Stage B depends on BUG-1 (images not displayed on Colab) being fixed first.

## 2026-12-03 correction: S0 App shell comes first (user: build overall structure/design, then sections). Order now: layout fix -> S0 shell (whole app in final look, top bar, Home, tabs, Info card) -> M4 Words view -> M5 review -> then fill/upgrade screens (Script S3, Preview S5, Package S7, wizard S2, ...).
