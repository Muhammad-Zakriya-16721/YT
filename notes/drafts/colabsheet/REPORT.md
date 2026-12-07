# Track colabsheet: one Colab run order + legacy list (2026-12-07)
Checked against origin/main `a0fe532`. Read-only: no code, test or notebook changed. VERIFIED = I saw it in a file (file:line) or ran a quick read-only check. UNVERIFIED = needs real Colab or is my reasoning.
Sources merged: `notes/COLAB_TEST_V3.md` (C1-C22), `notes/reports/v3-08a-scenes-page.md:25` (8a.1-5), `v3-08b-scenes-prompts.md:25` (8b.1-6), `v3-09-prompts.md:24-25` (9.T1-5 trial sheet, 9.U list); also the Colab lines of v3-05/06/18/19 where they add something.

---
## PART 1: RUN ORDER (for you)
Everything here is UNVERIFIED until you run it. Tag in [brackets] = where the check came from.

### Before you start (Claude/MAIN does this, not you)
0. Ask for a fresh `voice-studio-core.zip` built from main `a0fe532` or newer. The zip is not in the repo (`.gitignore` has `*.zip`), so an old zip on Drive would silently run old code.
0b. Use **`studio-app/colab_app.ipynb`** only. NOT `deliver/colab_app.ipynb` (stale: no `fastapi<0.140` pin, old restore loop) and NOT `colab_full_test.ipynb` (stale, see F2).

### Set up (once, ~10 min)
1. Drive `My Drive/VoxCPM_Studio/`: upload the new zip, replacing the old one. `settings.json` only if you want image search later (search is on hold, so optional).
2. Open `colab_app.ipynb`, Runtime > Change runtime type > GPU (L4, else T4) > Run all. Allow Drive. Write down how long cell 2 (model load) took.
3. Cell 3 prints link + `Username: studio` + password. Open the link in a NEW tab. Do every check below in that tab unless it says "frame".

### A. Start [C1-C3]
4. Login: ONE wrong password shows an inline error; then the right one opens the app. Do not try 5 wrong ones: that locks the login for everyone, 30 s doubling up to 15 min (`studio/gate.py:10`).
5. Home loads; Drive videos show "On Drive only"; Saved chip shows a time. F5 keeps you on the same page.

### B. Script [C4-C5]
6. New video; paste a script with Ctrl V (or the demo button). Reload while typing: the draft comes back. Drive `channels/...` has the script file.

### C. Voices page [C6-C10, v3-06]
7. Import a real 5-30 s WAV, confirm rights, save, play it from the list. Saving slow? (voices go straight to Drive, not through the sync queue.)
8. Record with the mic: works, or a clear "blocked" message with the import fallback.
9. Save with an existing name: "Replace this voice?" card.
10. "Make test sentence" (first call slow), then Compare with a second voice. "Suggest" transcript works.
11. Delete a voice, Undo. Drive `voices/_trash` shows the move.

### D. Voice step [C11-C13, v3-05]
12. Pick the voice, Make clip (note warm-up time), Make all, Listen through.
13. Play, seek in a long clip, speed 1x/1.5x.
14. Same paragraph, two seeds: do Take 1 and Take 2 sound different?

### E. Look [C16-C18]
15. Choose a look; Next to Scenes enables. Copy test prompt into your image tool: look kept? Hidden preamble in the pasted text but NOT on the page?
16. Copy AI instructions to a chat AI, paste its answer back: 3 proposals appear.
17. An older video (made before Look): "Not chosen", Scenes still opens with a skippable banner.

### F. Scenes [8a, 8b] (new: not in COLAB_TEST_V3)
18. Add a picture with Choose file, then paste an image with Ctrl V (copy one from a web page or a screenshot) [8a.1, 8b.2].
19. Upload one big file (300-450 MB): progress ring moves to the end. Then a file over 500 MB: a clear refusal (limit is set in `studio/app.py:262`) [8a.2, 8a.5].
20. Upload many: 5-10 files including one big one; progress dialog [8b.3].
21. Replace a beat's picture, then Undo. Wait until "n to Drive" is 0, check the file is on Drive [8a.3, 8b.4].
22. A video with 40+ beats: how fast do thumbnails appear while you scroll? [8a.4, 8b.5]
23. Copy prompt on a beat, paste it in your image tool. If copy is blocked, what does the toast say? [8b.1]
24. Ctrl K > "Go to beat 6", then press U: does the file chooser open? (tests saw an intermittent miss here: `notes/ORCHESTRATION_V3.md:95`)

### G. Prompt builder [9]
25. Copy the brief (Both, 5 per part) into ChatGPT and Claude: pure JSON back? Which part size arrives without being cut off? [9.T1]
26. Paste the answer with the Paste button; if the browser blocks it, Ctrl V into the box. Any entry wrongly rejected? [9.U, 9.T2]
27. Paste a very large answer (all beats at once) [9.U].
28. Apply, then Undo; Drive copy of `scenes_ui.json` updates [9.U].
29. 3 image prompts in your image tool, 3 video prompts in your video tool: usable without edits? Length limit hit? Text drawn into the image? [9.T3]
30. "Copy all N missing" into the same tools: numbering understood? [9.T4]
31. Download the .md export: does the file arrive? [9.U]
32. Change the look, go to Scenes: copied beats show "out of date" [9.T5].

### H. Library + Settings [v3-18]
33. Add a large file to Library; Settings > Connection shows "N files not on Drive yet" going to 0.
34. Settings > Backup zip: download a large backup through the link.

### I. Storage, GPU, risky ones last [C14, C15, C19-C22, v3-19]
35. In a notebook cell run `!nvidia-smi`, press "Unload now" in the app, run `!nvidia-smi` again: does GPU memory drop? Next clip loads again.
36. Archive one finished video, restore it; read the sha message. Note how long restoring a ~1 GB video takes.
37. Two tabs on the app: a mark in one shows in the other.
38. Close the tab with an unsaved change: does the browser warn?
39. While a clip is being made, unmount Drive briefly (`from google.colab import drive; drive.flush_and_unmount()` then mount again): "n to Drive" pending, nothing lost after.
40. Frame check (only now): run the backup cell (same app inside the notebook). Repeat 23 (copy), 18 (Ctrl V) and 8 (mic) once there. The iframe is the only place Colab's own permissions apply.
41. Run the last cell (Drive copy). Note what "all copied" and "not on Drive yet" print.
42. Restart runtime, Run all again: videos and looks are back, last-opened first [C19].

Optional: Safari or Firefox for 23 and 25 [8b.6]. Optional, separate runtime: `colab_app_test.ipynb` T1/T3/T4 measurements (skip T2: image search is on hold).

### Send back
Check numbers that failed, what the page showed (screenshot helps), anything slow, and the times from steps 2, 12, 36.

---
## PART 2: TOP 10 findings
| id | sev | finding | proof | fix | cost |
|---|---|---|---|---|---|
| F1 | high | `deliver/colab_app.ipynb` is stale: no `fastapi<0.140` pin, still has the old restore loop, no `hub.flush`. `HANDOFF_MAIN.md:18` says deliverables are in `deliver/`. Opening it would hit the known fresh-venv 500 error (UNVERIFIED on Colab, `ORCHESTRATION_V3.md:69`) and old storage behaviour. | VERIFIED: grep count of `fastapi<0.140` = 0 in all 3 `deliver/*.ipynb`, 1 in `studio-app/colab_app.ipynb`; `cmp` says deliver copies differ (except full_test) | Point the user to `studio-app/colab_app.ipynb` (done in run order) and have MAIN refresh or remove `deliver/` copies | S |
| F2 | high | `colab_full_test.ipynb` (both copies) is stale for v3: no gradio/fastapi pin, launches with Gradio `auth=` (`make_full.py:246-247`) instead of the own gate `login=` (`studio/app.py:236`), no `hub`/`drive_root`. `CLAUDE.md` still names it as the build target. | VERIFIED: pin count 0; `make_full.py:213,246` | Do not use it for the v3 test; MAIN to rebuild or retire (user decision) | M |
| F3 | medium | `voice-studio-core.zip` is not in the repo and the notebook only prints a file count, so an old zip on Drive runs old code without warning. | VERIFIED: `.gitignore` `*.zip`; `make_app.py:13-18` | Run order step 0; idea I1 (print build sha) | S |
| F4 | medium | `COLAB_TEST_V3.md` covers sessions 1-7, 18, 19 only; Scenes (8a/8b) and Prompt builder (9) are merged but had no run sheet. | VERIFIED: `notes/COLAB_TEST_V3.md:1`; merges at `ORCHESTRATION_V3.md:92,94,98` | Part 1 sections F and G | S |
| F5 | medium | `test_fix_7_notebooks.py` fails on main because it still asserts the old notebook design (proxyPort link, `share=False`, `SHARE = False` guard) that `make_app.py` replaced. Known to MAIN as "old". | VERIFIED: ran it alone: AssertionError at `tests/test_fix_7_notebooks.py:11` for `studio-app/colab_app.ipynb`; design at `make_app.py:51-52` | Rewrite it for the new design or retire it (MAIN) | S |
| F6 | medium | Clipboard/mic iframe worries in 8a/8b/9 reports apply to the backup cell only; the main path is the share link in its own tab. Testing only in the share tab would miss the frame case; testing only in the frame would raise false alarms. | Backup cell `make_app.py:58-60`; MDN note in `notes/research/scenes_2026.md:9`; app adds no iframe of its own (grep of `studio/` for iframe: none). Tab-vs-frame difference itself UNVERIFIED on Colab | Run order: share tab first, frame once at step 40 | S |
| F7 | low | v3-08a check "Gradio default upload limit unset" is outdated: the app sets `max_file_size="500mb"`. | VERIFIED `studio/app.py:262` | Run order step 19 tests the 500 MB edge instead | S |
| F8 | low | Wrong-password test can lock the user out: the lockout is global (5 fails, 30 s doubling to 15 min). | VERIFIED `studio/gate.py:10-11` | Step 4 says one wrong try only | S |
| F9 | low | Voices are written straight to Drive, not through the sync queue, so a Drive hiccup during save is not retried. | `notes/reports/v3-06-voices.md:23`; `ORCHESTRATION_V3.md:88` | Step 7 asks for slowness; step 39 covers hiccups for videos only. A voice-save hiccup check is not in any report (gap) | M |
| F10 | low | Key-after-palette race (U after Ctrl K) flaked in tests; cause UNVERIFIED. | `ORCHESTRATION_V3.md:95` | Step 24 checks it for real | S |

## PART 3: full ranked list (beyond the top 10)
| id | sev | finding | proof | fix | cost |
|---|---|---|---|---|---|
| F11 | low | `colab_app_test.ipynb` T2 checks image-search sources while search is on hold; a FAIL there is noise. | `make_app.py:89-98`; `ORCHESTRATION_V3.md:49` | Ignore T2 results for now | S |
| F12 | low | `COLAB_TEST_V3.md` step 1 says the voice comes from "the old integration test"; the Voices page can now import a WAV, so the integration notebook is no longer needed for setup. | `notes/COLAB_TEST_V3.md:6`; `v3-06-voices.md` import feature | Run order step 7 imports instead | S |
| F13 | low | Drafts folder is queued to Drive but no manifest; not covered by any Colab check. | `notes/reports/v3-04-script.md:29` | Step 6 checks the script file on Drive; a draft-only check is optional | S |

That is all I found; no padding.

---
## PART 4: legacy / compatibility-only list (REVIEW ONLY, nothing deleted)
| item | what it is | evidence | note |
|---|---|---|---|
| `colab_spike.ipynb`, `make_spike.py`, `studio/spike.py` | first UI plumbing gate | `make_spike.py:1,16` | `studio/spike.py` imported only by `make_spike.py` |
| `colab_link.ipynb`, `make_link.py` | old link test | file list | superseded by share=True + gate |
| `colab_acceptance*.ipynb`, `make_acceptance2.py` | old acceptance runs | file list | **keep `make_acceptance.py`**: `make_app.py:3-5` imports its `md`/`code` helpers |
| `colab_consistency*.ipynb`, `make_consistency*.py`, `colab_asr_bench.ipynb`, `make_asr_bench.py` | one-off measurements | file list | results already recorded in notes (UNVERIFIED that all are) |
| `colab_integration.ipynb`, `make_integration.py` | made `narrator_v2` | `COLAB_TEST_V3.md:6` | no longer needed for setup (F12) |
| `colab_full_test.ipynb`, `make_full.py` | full test of the pre-v3 app | F2 | stale; `test_fix_7` still reads it |
| `deliver/*.ipynb` | copies of notebooks | F1 | stale (Dec 4) |
| `colab_ipa_test_cell.py`, `prototype.html`, `OVERNIGHT_REPORT.md` | old one-offs | file list | not referenced by app code (grep) |
| `tests/test_fix_7_notebooks.py` | checks old notebook design | F5 | fails on main |
| `tests/shell_compat.py` (`legacy_voice`, `legacy_scenes`) + suites that use it: `playwright_fix, media, picks_bugs, qol, qol_import, script, shell, shell3, ui_a, voice` | drive old Gradio pages through the v3 frame | `tests/shell_compat.py:1-3`; `v3-05-voice.md:21`; `v3-08a-scenes-page.md:7` | they test paths users no longer reach |
| `script_page.js` legacy Voice mode | dead in the app, reached only by tests | `notes/reports/v3-05-voice.md:21` | |
| Old Gradio tabs in `studio/app.py:70-140` (Script, Subtitles, Visuals, Preview, Package) | pre-v3 UI | `studio/app.py:72,77,93,121,135` | Subtitles/Visuals/Preview/Package still serve unbuilt steps (13-17): keep until those land; the Script tab is behind the v3 Script page |
| `models.py:52-55` compatibility properties `model`, `checker`, `aligner` | "older code reads models.model" | `studio/models.py:52` | grep found no caller of `models.model`/`.aligner`; `models.checker` used by `make_full.py:102` only (dynamic access not ruled out) |
| `scenes_api.py:117` strip of "(Adjust)" | text from the legacy Adjust panel | `studio/scenes_api.py:117` | |
| Root `BUILD_UI1/UI2/UI3_*.md`, `BUILD_SLICE1.md` | history | `CLAUDE.md` | already marked history |
| `test_fix_1..6_*.py` | old bug-fix suites | names | still pass per run_all; keep unless MAIN says otherwise |
Not legacy, keep: `storage.legacy_manifest` (reads pre-manifest Drive videos, `v3-19-storage.md:38`), `steps.NOT_BUILT` (`studio/steps.py:16`).

---
## PART 5: ideas (proposals only; nothing built)
| # | idea | cost | risk |
|---|---|---|---|
| I1 | Zip writes `BUILD.txt` (git sha + date); notebook cell 1 prints it, so a stale zip is obvious | S | low |
| I2 | `make_app.py` also writes the `deliver/` copies (or `deliver/` notebooks are removed), so there is one source | S | low |
| I3 | In-app "Colab check" page: this run order as tick boxes, results saved as one JSON to paste back to Claude | M | low |
| I4 | Notebook prints the cell-2 load time and GPU name into a small results block automatically (half of "send back") | S | low |
| I5 | Login page shows "locked for N s" countdown instead of letting the user guess | S | low (if not already there: UNVERIFIED) |
