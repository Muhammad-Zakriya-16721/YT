# UI ideas (appended by build sessions; one line each; not built unless approved)
- A1: Plan box (A6) must call apply_paste(..., strict_section=True); other boxes keep accepting multi-section pastes (channel_look + scene_plan in one paste is existing behaviour).
- A2: AUTOMATE/MANUAL: when a source is rate_limited, offer "retry rate-limited beats in N s" (auto, opt-in switch) AND a manual "Search again" for just those beats; job file already records per-source retry_after.
- A3: partial-search resume is cheap now (search_job.json stores planned beats + searched beats): one "Resume search" button after interrupted/cancelled/failed that runs only the unsearched beats. (Deferred item; needs approval.)
- A3: optional auto-search right after a visual_plan Apply (switch, default off) so the manual path (Search button) and automatic path both exist.
- A3: finder.find does not check cancel between queries itself (the net.Client does, during waits/requests); fine for real latency, a fake finder in tests finishes its beat.
- A4: AUTOMATE/MANUAL: "Draft: allow gaps" compile can be automatic before a Draft render (switch "auto-gap draft") while Final stays strict and manual-only; the DRAFT marker lives in the placeholder scene note ("DRAFT: no image picked for beat N").
- A4: low-res check needs candidate width/height; Wellcome results have width/height None (not judged). A fetch-time size check (already exists in fetch_images) covers them later.
- A5: picks packet drops "N results hidden: looked like instructions" (clean_candidates drops at save time and keeps no count); store the dropped count per beat in candidates meta if you want it shown.
- A5: packets omit style kit / visual_defaults lines (deferred to A2); add them to plan_packet when those exist.
- A5: COPY_JS (clipboard + select-all fallback) is untested in a browser until the A8 Playwright pass with clipboard permission denied.
- A5: optional automation: "Copy plan packet" could also write the packet to Drive (visual/packets/) so an AI session with file access can read it without paste; manual copy stays the default.
- A6: page chrome (Open video row, Status box, Paste accordion) uses ~380 px of a 900 px window, so the picks table sits below the fold; a compact top bar (video dropdown + status on one line) would give the steps the room. Not done: "no redesign".
- A6/A7 AUTOMATE/MANUAL: after Apply of a plan, an optional "search right away" switch (default off). The manual Search button stays.
- A7: pick-by-click on a contact sheet needs image coordinates; for now a row click in the results table selects the number, "Use this result" confirms (two deliberate steps, fewer wrong picks).
- A7: the dataframe cannot colour rows by state; word + glyph carry the state. A custom HTML table would allow red/amber rows and per-row buttons (Stage A2).
- A8: checklist ticks 7/8 (Draft/Final) only know renders finished in THIS session (render_state is memory only). Persisting a tiny render_meta.json (kind, finished-at, plan hash) would let the tick survive a restart and show "out of date" (spec 2.12 needs mtime/hash logic; the brief says no mtime logic).
- A8: Info card sits in the narrow left column; a modal or the main column would read better at 1440.
- A8 AUTOMATE/MANUAL: "Compile" could auto-run after the last pick (switch, default off) and a one-button "Draft render" at the end of step 5; manual compile stays for control.
- UI: scenes picked from one search page twice (same image in two beats) shows as a warning only; an optional hard block for Final is a one-line change in checks.py.
- FIX PASS (Colab test 1): sheets for beats of a cancelled search are built on first view (network, up to ~1 min for 12 thumbnails on Wikimedia's 1.5 s gap): show "building sheet..." in the viewer, or build sheets in a background job.
- FIX PASS: allowed_paths exposes the whole project folder to anyone who can reach the URL; with share=True the random password (auth) is what protects it. A narrower option: copy only sheets and final.mp4 into a served folder.
- FIX PASS: ranking is word matching on title/creator/date only. A cheap upgrade: boost results whose Commons categories/description (not fetched now) contain the query words; or send the top 12 titles to the AI in the picks packet already sorted (done by numbering).
- FIX PASS: the repeat threshold (3 beats) and 'matches' words are shown in the viewer only; the picks packet rows are unchanged (6 columns, golden file). Adding a 'matches' column to the packet would help an AI choose; needs a golden update.
- FIX PASS: Colab full-tab: if proxyPort links 404 from a new tab, the supported way is the SHARE cell (gradio.live link + password). Not testable here.
- UI-MAIN M3: after a successful drop, focus/scroll to the next beat without media (media_import_ux card spec) and a global multi-file drop that assigns by file name (m12_1.mp4, beat7_...) with an "unassigned" tray: not built (not in the M3 list).
- UI-MAIN M3: tool (ChatGPT / Flow image / Flow video) and Look are per video; a per-beat tool override (some beats as a clip, others a still) and a per-channel default Look would fit later (look text from skills/07-image-prompts.md).
- UI-MAIN M3: cards are rebuilt (gr.render) when the video, the tool/Look or the filter changes; actions update one card in place. With 100+ beats the rebuild may feel slow on Colab: measure; if so paginate or lazy-render the cards.
- UI-MAIN M2: a media PICTURE is one slow-zoom shot for the whole beat (no automatic split into generic crops like archive images); a long beat on one still may look static: split with two beats, or ask for a clip.
- UI-MAIN M2: claim tags drawn: legend, disputed, speculation (documented draws nothing). The brief named Legend/Disputed; speculation was in the allowed values so it also gets a tag.
- UI-MAIN: Gradio's Checkbox toggles on Enter; Ctrl+Enter is now caught in the capture phase so it never toggles a focused checkbox or inserts a line in a code box.
- UI-MAIN: archive "Add as an extra picture" could not be reproduced in the real browser (1.1 + 1.3 stayed picked); a regression check is in tests/playwright_picks_bugs.py. If it still replaces on Colab, send the Picks table and the plan JSON after the click.

## M3 final-look redo (2026-12-02)
- Bug found by the browser test: "Save settings" must read all fields before the first server reply (a redraw reset the other fields). Fixed; also unsaved field edits + open Adjust sections survive a poll redraw.
- Idea: Gradio max-width 1280 leaves a band at 1440; widening the container (app.py) would use the space but affects all tabs.
- Idea: "Out" point field and "Open Flow" link left out (no verified URL / no Out in spec).

## S0 app shell (2026-12-03)
- Top bar has "Saved just now" omitted (no real save-state data), no Settings button (nothing behind it).
- Info card is still the raw JSON of Session.info (key/value rows like ms_S8 need GPU/Drive/timing data that is only partly available).
- Idea: Home "Import project JSON" and channel/voices library sidebar of ms_S1 not built (no backing features).
- Idea: Voices/Subtitles/Preview/Package are still the old Gradio layouts (restyled only); real redesign per screen later.
- Idea: Escape closes Info; `window.studioPaste()` toggles the Paste JSON panel (top bar + Visuals header share it).

## Script page (2026-12-03)
- Paragraph titles do not exist in the data: the editor header shows the video title and "paragraph n of N"; a title per paragraph would need a spec field.
- "Ready" status merged into "to hear" (audio present, not yet marked). Stale keeps only the old DURATION: the engine deletes the audio reference on edit, so the old take cannot be replayed.
- "Make audio" for one paragraph switches the audio flag off for the others that have none until "Make audio for the rest" turns every flag back on.
- Idea: waveform for stale audio would need the engine to keep the old wav; reorder/add/delete paragraphs (FLIP is built into the kit, backend freezes the count).
- Idea: keyboard H/R need focus outside text boxes; a global shortcut layer for the whole app later.

## QoL pass (2026-12-03)
- Skipped/partial: timed Undo only for "clear Heard mark" (regenerate/discard would need delayed execution or keeping the old wav); per-project "panel state" not stored (selected paragraph + rail filter are); history merges duplicates only while the toast is on screen; finish-time hint is not asserted by a test (needs a calibrated GPU).
- Finding: Gradio RE-MOUNTS gr.HTML components after a lost connection and re-runs js_on_load. shell.js/script_page.js now undo their own global listeners/timers on re-run; home.js and media_cards.js still register document listeners without cleanup. The editor draft is kept in localStorage and restored after a re-mount.
- Finding: Gradio custom CSS is emitted both plain and scoped under .gradio-container (higher specificity), so overrides of page rules need !important or a stronger selector.
- Finding: a `<footer>` tag is hidden by the Gradio-footer rule; kit `.vs-seg` had min 72 px per option (now --vs-seg-min).
- Idea: one shared "listen through" for the Visuals page captions; notifications history persisted server-side; a "since you were away" summary after a reconnect.

## Added during IA v3.1 design pass (2026-12-03), not requested verbatim; justified, optional
- "What is next" hint bar under the step row (dismissible per video).
- First-run guide with time estimates and a demo script.
- Ctrl K palette lists only valid actions with disabled reasons.
- Scenes: licence-safe search candidates row; "Next beat that needs media" (J).
- Look: test prompts on 3 beats, per-video single-field override, compare two looks.
- Library: duplicate detection by hash; Settings: backup/export all projects as zip.
- Inspector: per-field reset, export/import preset as JSON file.
