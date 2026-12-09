# BUILD_V3_12_GIF (GIF studio): build session of the IA v3.1 plan. Self-contained brief. Branch `v3-12-gif` off CURRENT `origin/main`. Depends on sessions 2 and 8 (MERGED). Sources "card or diagram animation" need sessions 10 and 11: if one is not merged when you start, build that source disabled with the reason and say so (corrected wave list: W10 = 12 with 15, after 11).

> (Draft of 2026-12-07, finalised by MAIN 2026-12-09: see section 8.)

## 0. HARD RULE 0b (USER, 2026-12-03) - verbatim
Never guess, assume, infer a preference, or silently pick when something is unclear, missing or contradictory (in docs, specs, code, user intent, tool behaviour). Verify from files/tests/sources, or ASK the user with AskUserQuestion (max 4 per call, recommendation first) and wait. Never stall silently either: if blocked, ask right away. Label every claim VERIFIED / UNVERIFIED. Sub-sessions ask via AskUserQuestion if they have it, else via `notes/questions/<page>.md` + stop; the folders `notes/questions/` and `notes/suggestions/` are explicitly allowed for you to create.

## 0b. Question routing: ask the USER with AskUserQuestion when you have it (the user may be away for hours: keep working on other parts while waiting; never guess); otherwise MAIN answers your questions; unanswered design choices MAIN decides ("MAIN-decided", logged, overrulable). Never decide irreversible/destructive/cost/licence choices: park them in `notes/questions/gif.md`. Run test suites ONE AFTER ANOTHER (parallel browser runs give false failures).
## 0c. Research rule: today is December 2026. For anything about browsers/Clipboard API/File API/Gradio/Colab/ffmpeg/libass/YouTube behaviour, check online (docs, release notes, help pages) instead of relying on training data; save findings with links to `notes/research/gif_2026.md`. Label UNVERIFIED what only real Colab can prove.
## 0d. TOKEN BUDGET (USER, 2026-12-06: weekly limit is tight)
- Stop at ~300k tokens of context. If you near it, commit, push, write progress + what remains in your report file, message MAIN, and stop (MAIN continues in a fresh session).
- No polling loops. Run each browser suite ONCE, as one foreground call with a long timeout (<=590 s; split longer suites). Never re-run the whole suite after a fix: re-run only the failed check, and the full suite once at the very end.
- Do not re-read big files you already read; grep for the lines you need. No extra polish rounds beyond the scope list and verifier items.

## 1. Questions and suggestions (mechanism)
- FIRST message: state whether `AskUserQuestion` is in your tool list. Then ask section 5.1 (max 4 per call, recommendation first, self-explanatory) BEFORE building the parts they block; build unblocked parts meanwhile. If unavailable: `notes/questions/gif.md` (question, 2-4 options, recommendation, what it blocks), push, message parent (MAIN) with `send_message`, continue other work.
- ALL improvement/QoL/automation ideas go (what, why, cost, risk, where) to `notes/suggestions/gif.md`. Small safe improvements to what you build are WELCOME and should be built (quality bar below); anything big or uncertain is written down. Never silently pick between options. Section 4.2 lists candidates: mark each BUILT / NOT BUILT (why) in the suggestions file.
- Do not edit `research/`. In `notes/` only create/append your own files: `notes/questions/gif.md`, `notes/suggestions/gif.md`, `notes/reports/v3-12-gif.md`, `notes/research/gif_2026.md`, `notes/research/gif_oss_2026.md`.
- Shared files (`shell.js`, `frame.css`, `steps.py`, `vs/ui.js`, `vs/ui.css`, `inspector.*`, `home.js`): minimum edits only; keep your page in its own files.

## 2. Read first, in order
`CLAUDE.md`; `notes/ORCHESTRATION_V3.md` (end: MAIN-decided items, user answers, "search stays on hold", OSS standing rule); `design/ia_v3/RULES.md` (R1-R20); `notes/FEATURE_CHECKLIST_V3.md` (MANDATORY: run sections A, B, C, D for this page, report each row VERIFIED/UNVERIFIED/NOT BUILT/BROKEN with evidence); `design/ia_v3/BUILD_PLAN.md`; `spec/00_shell.md`, `spec/section_inspector.md`; reports of the sessions named in 4.4 in `notes/reports/` (page patterns, `Studio.save`, drawers, kill-test, mutation checks you must follow); `notes/research/`. `spec/gif_studio.md` (contract incl. acceptance 1-3), mockup `design/ia_v3/png/V3_15_gif_studio.png` (preview frame is drawn empty: known gap in `design/ia_v3/OPEN.md`), `research/login_colab_gif.md` section 4 (TESTED ffmpeg chains and sizes: the source of the defaults), `studio/media.py` docstring (accepted formats and caps), `notes/suggestions/library_settings.md` 16, card/diagram editor reports (sessions 10, 11).

## 3. Facts (checked 2026-12-07 at main 754aa4d; UNVERIFIED until you re-check what you rely on)
- VERIFIED no GIF-making code or page exists: `grep -ril gif studio-app/studio/*.py` hits only media import/normalise (media.py), library kinds, render/ui text; no `gif_*.py`, no `exports/` writer.
- VERIFIED `research/login_colab_gif.md` line 41: TESTED chain `fps=15,scale=640:-1:flags=lanczos,split[a][b];[a]palettegen=stats_mode=diff[p];[b][p]paletteuse=dither=bayer:bayer_scale=5:diff_mode=rectangle -loop 0` on a 4 s 1280x720 synthetic clip; sizes 0.85 MB default palette, 1.30 MB two-pass bayer, 1.10 MB 128 colours no dither, 0.59 MB 480 px at 10 fps; "size follows width x fps; dither effect depends on content"; practical caps 480-640 px, 10-15 fps, under ~10 MB. Line 42: YouTube does not accept GIF uploads; GIF to MP4 TESTED with `-stream_loop 2 -pix_fmt yuv420p`, even size.
- VERIFIED `studio/media.py`: accepted kinds image/video/gif (line 27), `MAX_GIF_FRAMES = 3600` (line 25), refuses ffconcat/playlists/audio (docstring), `normalise_cmd` handles VFR, rotation, HDR tone-map, VP9 alpha, GIF loop; fit modes hold/loop/slow (line ~241, GIF default loop).
- VERIFIED `studio/library.py`: `KINDS = ("image", "video", "gif")` (line 19); licence rules in the docstring (CC BY-SA never; unknown blocks; CC BY needs author + title + link); `add`, `check_upload`, duplicate warning by sha256.
- VERIFIED shell sub-page pattern: `view.sub` (shell.js line 256, used by the Prompt builder) is how a page under a step is opened and wired (line 288).
- VERIFIED on `origin/v3-10-card`: the card editor shows Make GIF disabled ("built in session 12"), `cards.render(doc, W, H, t)` draws a card at time t (generated.frame calls it). Diagram frames: `diagram.render_frame(d, t, W, H)` (main).
- UNVERIFIED: how jobs are polled for a non-voice background task today besides render (`Studio.conn` poll drives render and voice; read `shell.js` poll near line 461 before adding a job kind).

## 4. Scope
### 4.1 What the spec and mockup require (the contract)
- Page "GIF studio" (mockup header: Back to Scenes, "Esc closes. Settings are remembered per video."), opened from Scenes, the card and diagram editors, Library, and the Render result (Render is session 16: leave a documented entry function it can call).
- Source picker: a clip from this video (beat N, length) / card or diagram animation (reveal order as frames) / pictures in order (seconds each) / upload mp4, webm, mov, gif / the whole draft, cut a range.
- Preview: real GIF-quality preview at the chosen settings; Loop / Ping-pong / Reverse; transport with time; Trim: start + length, max 10 s, `[` `]` set in/out.
- Options: width 320/480/640, fps 8/12/15, dither (custom select, (i) help), palette (per clip = default), colours 64/128/256, Loop forever switch.
- Estimate card: size, frames, colours, "Under the 10 MB limit" check with a bar; updates live (model first, then a real encode). Over limit: warning with a suggested lower setting.
- Presets: Small / Balanced / Best (+ sizes for THIS clip) and saved presets ("My loop for lower thirds").
- Make GIF (primary, background job with R4 progress), Download, Save to Library, Use in this video (as MP4); MP4 note text ("YouTube does not accept GIF files...").
- Right tabs Options / JSON / Docs / Ask AI / History; Advanced = Inspector section `gif` (id `gif_studio`). Keys Space, `[`, `]`, `Ctrl Enter`.
- Encode failure: log excerpt + Retry. QoL: COMBO "Best that fits 5 MB" picks settings; remembers last settings per video.
- Writes `exports/*.gif` and the MP4 copy. Acceptance: (1) estimate within 20 % of the real size on 3 clips; (2) GIF->MP4 copy is even-sized yuv420p; (3) the 10 MB cap is enforced.
### 4.2 Beyond the spec: improvements, QoL, automations, combos (candidates; build the small safe ones, log the rest)
Format: what (why) | cost S/M/L | risk | source. Cost/risk are this draft's estimates, UNVERIFIED.
1. Two-stage estimate: model first, then a 1 s sample encode at the chosen settings scaled by length; show which one the number came from (this is what makes acceptance 1 reachable on real content) | S-M | low | spec "model, then real encode"
2. Cache by hash (source + trim + settings): the same GIF is never encoded twice; preview encodes reuse it | S | low | render clip cache idea
3. "Use in this video" fills the beat: loop count from the beat length, reusing media.py fit modes (loop/hold/slow) | S | low | media.py
4. Auto-trim to the beat's narration window when the source is a clip of this video | S | low | new
5. Speed 0.5x-2x and crop to 1:1 / 9:16 for social posts | M | low | new
6. Frame strip under the trim bar (thumbnails every 0.5 s) for precise in/out | M | low | new
7. Batch: one GIF per card/diagram of the video with the same preset | M | low | new
8. WebP/APNG export as smaller alternatives (where would they be used? ask before building) | M | medium | research
9. Copy GIF to clipboard: browsers generally write PNG only; check online before offering | S | medium | research
10. Text overlay on the GIF using a card style | M | medium | new; overlaps the card editor, probably a suggestion
### 4.3 Edge cases and hostile inputs (each needs a test or a written reason why not)
- Source shorter than the trim; trim length 0; trim past the end; a 1-picture "pictures in order"; a card with no animation (1 frame) and a diagram with 0 reveal steps.
- Upload: ffconcat/playlist/audio-only refused (media.py rules), > 3600 GIF frames, 8K source, odd width/height (MP4 copy must pad/scale to even), VFR, rotation metadata, alpha, HDR; a file renamed to .gif that is not a GIF.
- Settings at the top (640 px, 15 fps, 256 colours, 10 s) on a noisy clip: cap enforced, the suggestion picks a lower setting that really fits (test it).
- Disk full mid-encode: no half file in `exports/` (write .part then rename); Cancel mid-job; leaving the page mid-job; two encodes at once; double click Make GIF.
- Library save: duplicate sha warns; licence fields required (see Q2); file names with slashes/unicode; two GIFs with the same name in `exports/`.
- Offline: Make/Save disabled with reason, preview of an already-made GIF still plays; reconnect resumes job state.
- Reduced motion: the preview does not autoplay (or shows a still + Play): ask if unclear (Q5).
### 4.4 Reuse from earlier sessions (do not rebuild)
- media.py probe / limits / `normalise_cmd` for every source; `render.pipe_frames` for card/diagram frames (session 10 used it for layered cards).
- library.py `check_upload` / `add` for Save to Library (licence fields, duplicate warning).
- Session 1 kit: R4 progress motion 1 (equaliser + verb + elapsed + measured fill), custom selects with (i), Saved chip; session 2 Inspector for section `gif`.
- Prompt builder (9) sub-page wiring (`view.sub`) and Back to Scenes returning to the same beat; Scenes (8) beat picker and upload path.
- Sessions 10/11 frame functions (`cards.render`, `diagram.render_frame` + `states`) and their editors' disabled Make GIF buttons (enable them, one small edit each).
### 4.5 OSS check (user-approved standing rule, ORCHESTRATION_V3.md 2026-12-07)
Time-boxed (about 10 percent of budget): GIF tooling (gifski (licence!), gifsicle, ffmpeg palettegen/paletteuse, browser-side encoders such as gif.js / WebCodecs-based encoders): quality/size per MB, Colab fit, licence -> `notes/research/gif_oss_2026.md`: licence, size, Colab/CSP fit (no CDN, one-file page), ideas to copy, adopt-or-not recommendation. Report only; ask the USER before adding any dependency. Session 10's `notes/research/card_oss_2026.md` (branch v3-10-card) is the format to follow.

## 5. USER DECISIONS that bind
- SIZE LIMITS. Spec has a hard 10 MB cap (acceptance 3) and a COMBO "Best that fits 5 MB". (a) RECOMMENDED: hard cap 10 MB; the combo target defaults to 5 MB and is editable (1-10 MB), remembered per video; (b) both fixed as written. Blocks: estimate card + combo.
- LICENCE of a GIF saved to the Library. (a) RECOMMENDED: inherits the source's licence and credit (own render = Own; Library source = its licence; several sources = the strictest, CC BY credits listed); (b) ask the user per save with the Library form. Licence choice = user decision. Blocks: Save to Library.
- PREVIEW. Spec wants a real GIF-quality preview. (a) RECOMMENDED: debounced server encode of a short window (max 2 s around the playhead) at the exact settings, cached; (b) encode the whole trimmed range on every change (slow on Colab); (c) CSS approximation (not "real"). Blocks: preview.
- STORAGE of `exports/*.gif` and the MP4 copy: (a) RECOMMENDED: per video, through the video's SyncQueue (`_enq`), listed in the Files panel (session 19); (b) local only. Blocks: Drive copy.
- REDUCED MOTION: should the preview autoplay when reduced motion is on? (a) RECOMMENDED: no, show the first frame + Play; (b) autoplay anyway (it is the content, not decoration).
- MAIN merges after verification; you do not merge. Wikimedia contact email never asked/read/printed/committed; the user's own email never in commits or outside services. Hidden AI preambles readable only in Inspector Advanced and Styles detail (R13). No time estimates anywhere unless measured. Real-Colab test is the USER'S: leave a short "what to check on Colab" list in the report: real encode times for 480/640 px on the Colab CPU, estimate accuracy on 3 real clips, download of a 9 MB GIF through the share tunnel, Drive copy of exports/.
- Quality bar (USER): every little thing polished: smooth purposeful animation (transform/opacity, reduced-motion respected via the kit tokens), hover/click/focus feedback, (i) buttons with docs pages, honest empty/error/offline/loading states, nothing clipped at 1100/1440/1920 (R6), no AI slop (R8), improvements and QoL welcome. Fix every defect you find yourself; nothing left behind except what another session owns (name it). If you cannot finish: stop at the token budget, push, and write exactly what remains in the report.
### 5.1 Open questions the build session must ask the user (AskUserQuestion; recommendation first)

## 6. Gates
LESSONS from sessions 8.1/8.2/9/10: no fixed `time.sleep` for state that settles asynchronously (wait on a state predicate; a redraw after a click eats keys); wait helpers must swallow evaluate errors while the page navigates; page keys must ignore a hidden palette list (look/voice key-guard bug, fixed in 8.2); run every new browser suite 3x and it must pass 3x before you report; keep scope finishable: if the token budget (0d) ends first, push and list exactly what remains. In this environment Playwright needs `chromium.launch(executable_path="/opt/pw-browsers/chromium", args=["--no-sandbox"])`. Playwright (Chromium) R1-R12, R14, R16, R18, R20 at 1100/1440/1920; every new test must fail without its fix (mutation-check, list mutations). `python3 tests/run_all.py` in `studio-app/` green (known old failure on main: `test_fix_7_notebooks`; say if still so); all existing browser suites (shell3, inspector, home, home_features, library_settings*, storage, script_step, qol, qol_import, script, media, ui_a, fix, picks_bugs, shell, `playwright_voice`, `playwright_voices`, `playwright_look`, `playwright_scenes`, `playwright_scenes2`, `playwright_prompts`, `playwright_card` (once session 10 is merged)) stay green or are UPDATED (say which and why). Run suites ONE AFTER ANOTHER with the venv python (gradio 6.32; `/tmp/gv` if present; else `pip install gradio==6.32.0 "fastapi<0.140"`); `shell3` and `script_step` each need ~8-10 min alone: foreground chunks. Hostile cases: section 4.3 plus empty, huge files, double click, offline, two tabs, reload mid-job, disk full, deleted look. Screenshots of every state at 1100/1440/1920 into `studio-app/design_shots/{branch.split('-')[0]}-{nn}/`; LOOK at every one and compare with the mockup, never dismiss a visible defect. Do NOT rebuild the notebook/zip.

## 7. Report (<= 12 lines + checklist table, also `notes/reports/v3-12-gif.md`)
Branch + head sha; built; tests (counts); screenshots dir; anti-slop table; checklist A-D table; 4.2 table (BUILT / NOT BUILT); UNTESTED on real Colab + the Colab check list; questions asked/answered (USER-approved vs MAIN-decided); suggestions pointer; what remains (if any). Push; do NOT merge; `send_message` to parent (MAIN) with sha and numbers.


## 8. ADDENDUM by MAIN (2026-12-09, supersedes the draft header)
- This is no longer a draft. The facts in section 3 were checked at main 754aa4d on 2026-12-07; main has moved a lot (sessions 10, 11, 13, 18-25 merged). Re-check EVERY VERIFIED line against current main before relying on it, and say in your report which ones changed. Read `notes/reports/v3-10*.md`, `v3-11*.md`, `v3-13-subtitles.md`, `v3-21.md` to `v3-25.md` first.
- USER, 2026-12-09: "I need the whole pipeline done/complete". Build all of the scope; log each item BUILT / NOT BUILT with a reason. Do not shrink to a skeleton.
- Questions (section 5.1): ask them with AskUserQuestion (max 4 at once, recommendation first). The USER has delegated: MAIN answers questions that arrive in the parent chat on the USER's behalf, preferring the recommended option plus small safe improvements. Keep working on everything that does not depend on the answer.
- Token budget lifted. COMMIT AND PUSH after each green chunk (`git push -u origin v3-12-gif`). Run suites in the foreground, one at a time, each <= 590 s (shell3 and script_step need ~10 min alone; use `timeout 580`). Plain scripts, not pytest: `python3 tests/run_all.py` plus the `playwright_*` files with `launch(executable_path="/opt/pw-browsers/chromium", args=["--no-sandbox"])`. Venv: create your own (`pip install gradio==6.32.0 playwright pillow numpy ...`).
- Rules that apply: vidguard (`vidguard.run`/`Studio.guard`), `store.read_json(..., damaged="aside")`, toasts max 2, `Studio.idle()` test hook, R21 (no placeholder wording: "coming later / not built / not reported"), kit open/selected rule, no nested scrollers (R1), the voice model is never auto-unloaded (`idle.NEVER_AUTO`), `steps.NOT_BUILT` drives Next/Continue.
- Real runtime facts (VERIFIED on a Colab T4, `notes/COLAB_CLI.md`): ffmpeg/libass checks must work on Python 3.13 Colab VMs; RAM is 12.7 GB, so no big in-memory frame lists (stream frames); GPU is free of the voice model only when the USER unloads it.
- Ideas outside the scope go to `notes/suggestions/gif.md`; small safe QoL is welcome and gets listed in the report.
- Commit trailers: `Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>` and `Claude-Session: <your session url>`. No PRs. Report: `notes/reports/v3-12.md` (BUILT / NOT BUILT, counts, flakes, overrulable choices, Colab re-test checklist for the USER). When done, send_message to parent session_01UUs9afMrq7UqghsTNt77JD with a short summary.
