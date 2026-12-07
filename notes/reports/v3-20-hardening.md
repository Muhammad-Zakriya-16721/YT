# Report v3-20-hardening (branch v3-20-hardening, off origin/main 9219668; NOT merged; no PR)
Labels: VERIFIED = ran it here (test/screenshot). UNVERIFIED = needs real Colab/Drive or was not run. Venv: /tmp/gv (gradio 6.33.0, fastapi 0.139.2). Chromium via executable_path.

## 1. Fixed
| Id | What | Test (mutation-checked: fix broken -> test fails) |
|---|---|---|
| B1 | `storage.name_taken()` used by `Session.new_video` and the Script create check: refuses local project, archived stub, Recently deleted, Drive-only folder. Messages: "already exists (on Drive only / in Recently deleted)". A folder with neither project.json nor manifest.json is crash residue and stays allowed (B10 branch). | tests/test_hardening_names.py VERIFIED |
| B10 | Leftover-folder branch moves every staged file (sections.json, look.json...), project.json last | same file VERIFIED |
| B2 | `vidguard.py`: pages send `_vid`, server refuses writes for another video ("This tab shows another video. Reload."), reads never refused, answers stamped with `vid`. Wired in card/look/prompts/scenes/script/voice/shell(inspector)/media. NOT guarded: Script *new video* page (not tied to an open video), Voices, Library, Home (ids explicit). A call without `_vid` is not checked. | tests/test_hardening_vidguard.py VERIFIED (server + static check that every page file sends it); no browser test with two real tabs |
| B3/B4/B19 | `store.read_json(path, default, kind, sticky)`: damaged -> raw file moved to `<name>.damaged`, DamagedFile (ValueError) refuses the op. media.json is sticky (keeps refusing while the `.damaged` copy exists). Used by media, scenes prefs, script_ui, inspector history/applied, media_prefs, shell ui_prefs. Not converted: steps._read_json (display only), library prefs, looks.py (own handling). | tests/test_hardening_damaged.py (truncate 6 files, each op refused, raw kept, media second try refused) VERIFIED |
| B6 | unique `.tmp_<uuid>_name` in archive copy and sync copy | test_hardening_misc VERIFIED |
| B7 | `failed` written and read under the queue lock (`failed_counts()`) | VERIFIED |
| B16 | text schema -> ValueError | VERIFIED |
| B17 | damaged preset skipped in `list_presets` and the Inspector list | VERIFIED |
| B12 | `launch(share=True)` without a non-empty (user, password) raises before anything starts | VERIFIED (mutation: the call started a server instead of refusing) |
| C3/C4/C7/C10/R2/R7 + paid line | make_app.py -> colab_app.ipynb (+ copy in deliver/): GPU check and Python<3.13 check first; cell 3 `demo.block_thread()` in try/finally (hub.flush(300), log copy, drive.flush_and_unmount); closing cell flushes and prints the result; RotatingFileHandler log + show_error; "last tested" stamp; paid-plan line | tests/test_fix_7_notebooks.py rewritten (B8), 5 mutations killed. Text only: real Colab UNVERIFIED |
| C5 | USER answer: mechanism only. Install uses constraints.txt (zip or Drive) if present, else today's line; fallback to today's line if it fails; after launch `pip freeze` -> `VoxCPM_Studio/constraints.candidate.txt` (never overwrites). No pins. UNVERIFIED | in test_fix_7 |
| C8 | `sync_stubs(errors=)`: a Drive listing error per channel is skipped and reported; app starts; shown as an event/toast + Settings > Storage list. No persistent Home banner. | test_hardening_misc VERIFIED |
| Backup | Own no-login instance (`share=False`, port 7861), share instance closed first, iframe only, no proxy link; text says owner-only access is UNVERIFIED | test_fix_7 |
| D | Export prompts: button reads "Export all prompts (with hidden instructions)", file header line + "(built, with hidden instructions)" per prompt | playwright_prompts VERIFIED |
| B5 | Archive as a background job: `sto_archive_bg` / `sto_archive_poll`, same `archive()`, one job at a time, failed videos listed, others continue. Page (single, Archive all, Home bulk) uses `Studio.archiveJob`. Old sync ops kept. | tests/test_hardening_archive_bg.py (mutation: sync run -> fails), test_storage* 5 files, playwright_storage 113/113 VERIFIED |
| B9 | `Studio.idle()` hook (calls through Studio.guard and the shell act, busy markers). 9 sleeps replaced in playwright_prompts (3/3 runs 89/89). A first attempt replacing 44 broke 3-5 checks (animation/debounce waits), so only the safe ones were converted. Calls made directly by script_step/library/voices pages are not counted by the hook. The hook itself has no mutation test. | VERIFIED partly |
| UX-01 | toasts bottom-right, cap 2, no toast for the Look paste result (inline line exists) | playwright_qol adapted (cap) VERIFIED; screenshots |
| UX-02 | Starting look = USER-approved: select of saved looks (default = last used, stored as defaults/last_look.json), create calls `looks.choose`, missing look refused before anything is made, dead "Propose 3 looks" removed. Pre-gate: a chosen look satisfies the Scenes gate (`look_chosen`); the Look step itself stays locked until Voice is done (step order). | tests/test_hardening_look.py (mutation killed), playwright_script_step 200/200 |
| UX-03 | one string table: `Studio.T.later` (JS), `steps.COMING_LATER` (py) = "Coming later"; "session" wording removed from shell, library, scenes, inspector, steps, voices ("One primary action:") | suites green |
| UX-04 | `look` in SECTION_OF_STEP | playwright_inspector 163/163 |
| UX-05 | disabled Next = dashed border, no fill | screenshot |
| UX-06 | disk bar = (total-free)/total, "X free of Y", "almost full" under 10 % | playwright_storage |
| UX-07 | prompt builder footer: "N of M beats have a prompt", "Optional" not "Missing" | playwright_prompts |
| UX-08 | scenes H1 smaller type, 6 lines before any cut | screenshots (no visual regress check at very long beats) |
| UX-09 | voice chips icon-only below 1280 px | screenshot voice_1100 |
| UX-10 | step Back hidden on sub pages | playwright_shell3 298/298 |
| UX-12 | step-done toast replaced by one pulse on Next (reduced motion respected) | shell3 |
| UX-13 | Library "Used in N" plain text, button "Add to a beat..." | playwright_library_settings 179/179 |
| UX-16 | `.fin:focus-visible` 2 px ring | CSS only; no dedicated test |
| UX-17 | Number/Channel label style matches the other fields | screenshot |

## 2. Test results (this branch, foreground runs)
Python: 93/93 test files exit 0 (parallel run, includes the rewritten test_fix_7 and 5 new files). Browser: scenes 81, scenes2 87, voice ok, look 122, voices ok, home 175 (one run had a gradio AbortError console message on first try; rerun 175/175: INTERMITTENT, cause UNVERIFIED), home_features 40, shell ok, shell3 298, script_step 200 (run last), script ok, prompts 89 (3 runs), card 102, media ok, inspector 163, storage 113, library_settings 179, library_settings2 35, qol 80, picks_bugs, fix, ui_a, qol_import ok. Test edits for new wording: inspector, prompts, scenes2, library_settings, script_step, qol (toast cap).
Screenshots 1100 + 1440 before/after: studio-app/design_shots/v3-20/{before,after}/ for Script new form, Voice, Look, Scenes, Prompts, Voices, Storage settings (same fixture video, no per-fix staged states, e.g. no toast stack shot). Viewed by me: script_new 1440 and voice 1100 only; the other 26 were taken, not all looked at. UX-01 toast position was not screenshotted with toasts on screen.

## 3. Skipped / not done
UX-11 (two names for a look), UX-14 (collapse greyed search controls), UX-15 (one input/H1 token), UX-18 (hidden-instructions block position), UX-19, UX-20, UX-21, UX-22 (blank footer lead; the "Ready" text comes from another path I did not trace). B13, B14, B15, B11, B18, B20, B21 untouched. Persistent Home banner for C8. B9 only in the prompts suite. See notes/suggestions/hardening.md.

## 4. Risks
- vidguard: pages that loaded before this build send no `_vid` until their first answer; guard is opt-in per call.
- read_json moves the raw file at first detection; later reads see "missing" and use defaults (media excepted). No repair UI.
- make_full.py output (colab_full_test.ipynb) NOT regenerated: still the old SETUP (no GPU/Python first step). colab_app_test.ipynb unchanged too.
- colab_app.ipynb flow after Stop on cell 3: Drive is unmounted; the backup cell re-mounts. UNVERIFIED on Colab.
- Archive job state is in memory: a worker restart mid-job leaves the video as before (archive_video verifies before removing; v3-19 crash tests still pass).

## 5. Colab check list for the USER (all UNVERIFIED until you run it)
1. Run all with a GPU: GPU/Python lines print before the install; install finishes.
2. Cell 3 prints link + password and stays "running". Log in over the share link (C6 still unproven: login behind gradio.live).
3. Make a change, press Stop on cell 3: it prints "all files copied...", then "Drive upload finished". Check Drive has the file; rerun, the video comes back.
4. After a good run: in Drive rename `VoxCPM_Studio/constraints.candidate.txt` to `constraints.txt`.
5. Backup: Stop cell 3, run the backup cell: app appears in the box (no password), new-tab link must NOT be offered. Note who else can open the in-page address (unknown).
6. `studio.log` appears in `VoxCPM_Studio/` after Stop. Archive a large video: dialog shows "n of m" progress.

## 6. Feature checklist (FEATURE_CHECKLIST_V3, rows touched)
A2/A4: two tabs = B2 guard VERIFIED at server level; damaged-file kill tests = B3/B4 VERIFIED for 6 files; others UNVERIFIED. A6: unique temp names VERIFIED. B/C/D rows for pages not touched: not re-audited (suites green). D: R12 focus ring added for inspector inputs only; R1/R6 not re-measured beyond the suites that assert them (shell3, scenes, look, voice, home green).
