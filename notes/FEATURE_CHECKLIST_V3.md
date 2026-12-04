# Feature & function checklist for build sessions AND verifiers (MAIN, 2026-12-04, user request: "all features/functionalities checking is important")
Rule 0b applies. Label every line VERIFIED (ran it, evidence) / UNVERIFIED / NOT BUILT / BROKEN. Do not tick a box from reading code alone: run it (Playwright, unit test with fakes, or a manual script) and keep the evidence (test name, screenshot, log line). A "visual looks right" is not a function check.

## A. Saving per video (auto-save)
1. List every kind of edit on every page you touched (script text, paragraph edit, heard/redo marks, inspector Apply, presets, review flags, media, hint dismissed, last-opened step, sort/filter prefs). For each: is it written to disk at once (atomic write) or only on a button? Write the answer as a table (edit -> file -> when -> synced to Drive via `_enq`?).
2. Kill-test: change something, kill the server process (no clean shutdown), restart, reopen the video: is the change there? Test with a half-written file (truncate project.json): app must show an error row/state, not crash, and keep the raw file.
3. The "Saved hh:mm" chip must tell the truth: "Saving..." while writing, "Not saved: <reason>" on failure (disk full, read-only), never "Saved" before the write succeeded.
4. Two tabs / double click / rapid edits: no lost update, no corrupted JSON.
5. F5 reload and reconnect after a stop: same video, same step, same paragraph restored.
6. Drive: each file type above is queued (`_enq`/`_enqueue`); list the ones that are NOT (known: Inspector history). Test with a fake Drive that fails/slow/size-mismatch: pending count visible, retried, nothing lost.

## B. Export / import per video and per file
1. Inventory what exists TODAY and where the user can reach it from (Home row, Video home, step pages, Package): episode.wav/mp3, subtitles srt/vtt, words.json, preview.html, visual_plan JSON ("Download current JSON"), scene plan, render mp4, whole-project export (`store.export_project`), "Import project JSON" (+ menu), Copy JSON.
2. For each: click it for real. File arrives, opens, name is sensible (EP03-title-kind.ext), size > 0, path-safe (no `..`, no other video's files: try a crafted id), works at 1100/1440/1920, works with a video that has no audio/render yet (honest disabled state with reason, R18).
3. Round trip: export a video's project, import it as a new video: identical script, settings, sections; media/audio included or clearly NOT included (say which).
4. Anything the user would reasonably expect that does NOT exist (per-video "Export all files as zip", per-file download from a Files list, copy path, open folder on Drive) = list it as GAP for MAIN/user; do not build silently.

## C. Home / Video home functions (session 3)
1. Lists: 0 videos (empty + first-run guide), 1, 100 (list column scrolls alone, page does not; search < 50 ms), 2 channels, very long title, unicode/RTL title, same title twice, a folder without project.json, a corrupted project.json, a video with some files missing. Each must render a row or an honest error row; never a blank page or console error.
2. Strips: 8 segments labelled; counts identical in Home row, Video home, frame row 2 "n/8 done", footer; compare programmatically for >= 6 fixture states (the old mismatch bug).
3. Continue card: goes to the right step and says in words what is next; blocked video goes to Video home with the reason.
4. New video / New short: ALWAYS blank Script step, even right after a half-done video (acceptance test 1); `N` / `Shift N` keys; from every page.
5. Search / filter (counts) / sort (needs work first, name, last edited) remembered across F5; `/` focuses search; Up/Down/Enter/Del keys; focus ring visible.
6. Hints only for the OPEN video, never video A's hint on video B (acceptance test 5).
7. Locked-step Preview: read-only, zero state-changing calls (assert from the network log), no inputs, shows what the step does + exact missing items + "Go to <blocking step>"; every locked step 3..8 at 3 widths; keyboard reachable.
8. Storage chip placeholders (Local live; On Drive only / Restoring designed, Archive disabled with reason).
9. Offline/stopped server: Home shows the cached list honestly (R11), controls that need the server are really disabled with a visible reason, no toast storm.
10. Opening a video while a job runs, switching video mid-generation, deleting/renaming the folder under the app: refused or handled with a clear message.
11. Perf: Home list API with 100 videos < 300 ms (measure), no per-row heavy file reads on every poll.

## D. Cross-cutting (every session)
Keyboard map from the spec works (run each key); `?` shortcuts overlay lists them; (i) buttons present on every control group + Read docs enabled; reduced motion; no page scroll R1; equal margins R6; contrast; screen-reader labels; no native dialogs; no secrets in logs/screenshots (wikimedia_contact, user email).
