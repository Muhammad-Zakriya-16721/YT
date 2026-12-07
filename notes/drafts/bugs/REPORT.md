# Track bugs: hidden bugs and code risks (studio-app/studio + tests)

- Checked: origin/main **a0fe532** (2026-12-07). Unmerged branches (v3-10-card etc.) not included.
- Read-only audit. No code changed. Repro scripts (run here against a0fe532, temp folders only): `notes/drafts/bugs/repro/`.
- Labels: **VERIFIED** = reproduced by a script, or shown by the cited lines; **PLAUSIBLE** = follows from the code but not reproduced; **UNVERIFIED** = depends on something I could not check.
- Not covered: deep JS review of every page (I sampled escaping, toasts, request shape), render.py internals, real Colab/Drive behaviour (other track).

## TOP 10

| # | id | sev | finding | status |
|---|----|-----|---------|--------|
| 1 | B1 | critical | A new video with the same channel + EP + title as an archived ("On Drive only") or soft-deleted video overwrites that video's Drive copy | VERIFIED (repro) |
| 2 | B2 | high | Two tabs / a stale tab: page actions carry no video id, so they change whichever video the server has open | VERIFIED (repro) |
| 3 | B3 | high | A damaged `media.json` is read as empty; the next upload reuses id `m1`, old entries vanish, beats show the wrong picture | VERIFIED (repro) |
| 4 | B4 | medium | Same "damaged = empty, then overwrite" pattern for prompt overrides, Voice/Script marks, Inspector history | VERIFIED (code) |
| 5 | B5 | medium | Archive / Archive all run inside the web request (copy + hash + read back from Drive) | VERIFIED (code); timeout effect UNVERIFIED |
| 6 | B6 | medium | Archive and the background Drive sync use the same temp file name on Drive and are not kept apart | PLAUSIBLE |
| 7 | B7 | medium | Sync hub status reads a dict that the copy thread changes without a lock | PLAUSIBLE |
| 8 | B8 | medium | `run_all` is always red: `test_fix_7_notebooks` tests the old notebook design | VERIFIED (ran it) |
| 9 | B9 | medium | Browser suites use about 1,000 fixed sleeps: the known flakes come from these | VERIFIED (counted) |
| 10 | B10 | medium | `new_video` into a leftover folder drops `look.json` and the chosen format | VERIFIED (code + repro listing) |

## Full ranked list

### B1 critical: same-name new video overwrites the Drive copy of an archived or deleted video
- Proof: duplicate check looks only for `project.json`: `studio-app/studio/session.py:83-84`, `studio-app/studio/script_step_api.py:301`. An archived stub folder holds only `manifest.json` (`storage.py:353-385`), a soft-deleted video has no local folder at all (`storage.py:749-`). The leftover-folder branch then moves the new `project.json` into the stub (`session.py:103-106`), and the sync queue only skips `manifest.json` (`storage.py:1100`).
- Evidence (repro `same_name_overwrites_drive.py`): archive "EP01 Aqueduct" -> create "EP01 Aqueduct" again -> accepted, state flips to `local`, and after the sync runs Drive's `project.json` holds `['BRAND NEW text.']`. Same for soft delete: Drive `EP03_Twin/project.json` becomes the new text and the Drive manifest's `deleted_at` is gone.
- Failure scenario: after a Colab reset every Drive video is a stub; the user starts a video whose title/number matches an old one (or two titles that slug the same, e.g. "Aqueduct!" / "Aqueduct?"). The old script and paragraph records on Drive are replaced; a later Restore of the old video fails its sha check. This breaks the standing rule "Drive copy never deleted" (ORCHESTRATION_V3 2026-12-04/2026-12-07 entries).
- Fix: one helper `name_taken(root, drive_root, channel, ep, title)` = local folder exists in any state, or a trash item has that id, or the Drive folder exists; use it in both create paths and refuse with "already exists (on Drive only / in Recently deleted)". Cost **S**.

### B2 high: page actions are not tied to the video the page shows
- Proof: one global `Session` per app (`app.py:238`); every page server function goes straight to it, e.g. `scenes_ui.py:13-14` -> `scenes_api.act` (`scenes_api.py:788-815`) uses `S.dir` with no check of which video the page loaded. No page sends a video id (grep of `static/*.js`). Only the Script draft has conflict detection (`script_step_api.py:96`).
- Evidence (repro `two_tabs_and_damaged_media.py`): open Alpha, then open Beta (second tab), then "tab 1" drops a picture on Alpha's beat 1: `ok: True`, file lands in **Beta**/media, Alpha/media empty.
- Failure scenario: Colab backup iframe + share tab, or a tab left open from yesterday: tags, removals, overrides, uploads land in another video silently. `notes/FEATURE_CHECKLIST_V3.md:8` requires "Two tabs: no lost update".
- Fix: every page keeps the `video.path` from its last `state` and sends it with each write; `act()` refuses with "This tab shows another video. Reload." when it differs. Cost **M** (one check per api module, one line per page call).

### B3 high: damaged media.json resets the media list
- Proof: `studio-app/studio/media.py:321-327` returns `{"next": 1, "items": []}` on any read error; `import_file` then writes that back (`media.py:375-396`).
- Evidence (repro): media.json truncated -> next upload -> items before `['m1']`, after `[('m1', 'media/m1_ab5cc4f1.png')]`. The old `m1_85947a0a.png` is orphaned and every beat that used `m1` now shows the new picture, with its source/licence fields.
- Failure scenario: a hand edit, a partial Drive restore, or a future bug leaves invalid JSON; one upload later the registry (sources, licences, AI labels) is gone and the render uses wrong pictures.
- Fix: on a parse error move the file to `media.json.damaged`, refuse writes with "Not saved: media list damaged" (library.py already does this: `library.py:49`). Cost **S**.

### B4 medium: same pattern in other per-video files
- Proof: `scenes_api.py:31-37` (`scenes_ui.json`: prompt overrides, pending purge list), `script_api.py:24-31` (`script_ui.json`: heard/stale/undo marks), `inspector_api.py:29-34` (`inspector/applied.json`, history), `session.py:~698` (media prefs).
- Failure scenario: as B3; the next save writes the defaults plus one change over the damaged file, so the user's prompt overrides or heard marks are lost without a message.
- Fix: one shared `store.read_json(path, default, damaged="aside")` used by all of them (also removes the duplicated helpers, see B19). Cost **S**.

### B5 medium: archive runs inside the request
- Proof: `storage_api.py:131-140` (`archive` calls `storage.archive_video` directly), `storage_api.py:284-296` (`sto_archive_many` / `sto_archive_finished` loop over videos in one request). Restore already runs as a background job (`storage.py:564-604`).
- Failure scenario: archiving a video with a 600 MB render copies, hashes and reads it back from Drive; the page waits minutes. If the share tunnel or browser gives up (timeout value UNVERIFIED), the page shows a failure while the archive continues; pressing again says "already being archived".
- Fix: run archive through the same job class as restore (`RestoreJobs`), page polls progress. Cost **M**.

### B6 medium (PLAUSIBLE): archive and sync share a Drive temp name
- Proof: both copy to `<drive dir>/.tmp_<name>`: `storage.py:309` and `store.py:318`. Archive takes only the per-video lock (`storage.py:399`), which the hub thread does not take (`storage.py:1117-1125`). The hub checks size only (`store.py:325`).
- Failure scenario: close a video right after edits (files still queued), archive it at once: both threads write the same temp file; one renames it while the other is still writing. Archive's sha check refuses (nothing removed), but the hub can mark a damaged Drive file as done; size-only compare never re-queues it; a later restore stops with "Drive copy damaged".
- Fix: unique temp names (`tempfile.mkstemp(dir=...)`) in both, and have archive pause that video's queue while it runs. Cost **S**.

### B7 medium (PLAUSIBLE): unlocked dict shared between threads
- Proof: `store.py:341-343` changes `self.failed` outside `self._lk`; `storage.py:1160-1163` iterates `q.failed.values()` under the hub lock only. `store.py:277-281` changes `pending` without the lock (startup only today).
- Failure scenario: a copy fails while the page polls: `RuntimeError: dictionary changed size during iteration` in the poll; the storage chip shows an error for that tick.
- Fix: update `failed` under `_lk`, copy it under `_lk` in `status()`. Cost **S**.

### B8 medium: run_all is permanently red
- Proof: `tests/test_fix_7_notebooks.py:11-18` asserts `kernel.proxyPort`, `share=False` default and `auth=(`; `make_app.py:51` now launches `share=True, login=(...)` (commit f0a0e95). Ran it: `AssertionError: studio-app/colab_app.ipynb`.
- Failure scenario: every merge report reads "85/86, the known one"; a second real failure in the same file family is easy to miss.
- Fix: rewrite the test for the current design (share=True only with login, password printed never stored, iframe backup cell) or delete it. Cost **S**.

### B9 medium: fixed sleeps in browser suites
- Proof: counts of `time.sleep`/`wait_for_timeout`: script_step 155, voice 128, shell3 106, storage 96, scenes2 86, qol 70, voices 70, scenes 56 (`tests/playwright_*.py`). Known flakes: script_step 199/200, scenes2 file chooser, voice "could not be played" (ORCHESTRATION_V3 2026-12-05..07).
- Failure scenario: slower machine or busy CPU -> random fails -> reruns cost time and weekly budget.
- Fix: expose one test hook (`Studio.idle()` = no request in flight and last state applied) and replace sleeps with `wait_for_function`. Cost **M** in total, **S** per suite.

### B10 medium: leftover-folder branch drops files
- Proof: `session.py:99-101` writes `sections.json` (format) and `look.json` into the staging folder, but the leftover branch moves only `script.txt` and `project.json` (`session.py:103-106`) and then deletes the rest.
- Evidence: in repro B1 the new video folder had no `look.json`.
- Failure scenario: a 9:16 video becomes 16:9; a new video is treated as "made before Look" (skippable banner) instead of the Look era.
- Fix: move every staged file (B1's fix removes the stub case; this branch still exists for real crash leftovers). Cost **S**.

### B11 low: login lockout can be triggered by anyone with the link
- Proof: `gate.py:10-11`, `gate.py:120-123` (global counter, lock up to 15 min). Already marked `shortcut:` in the code.
- Failure scenario: someone who has the share URL sends wrong passwords; the owner cannot sign in.
- Fix: slow each wrong try (e.g. 1-2 s, per attempt) instead of blocking everyone, or accept the right password during the lock after a short delay. Cost **S**.

### B12 low: gate fails open
- Proof: `gate.py:148-152` installs no gate when user or password is empty; `app.py:264` passes whatever `login` is, with `share=True` allowed.
- Failure scenario: a notebook edit passes `login=None` or an empty password -> public link with full file access.
- Fix: `launch()` refuses `share=True` without a non-empty login. Cost **S**.

### B13 low (PLAUSIBLE): Wikimedia contact may follow redirects
- Proof: `net.py:127` calls `requests.get` with default redirects; `assets.py:197` does it right (`allow_redirects=False`, re-check). requests keeps the User-Agent on a redirect (UNVERIFIED against requests docs in this thread).
- Failure scenario: a Wikimedia URL that redirects off-host sends the contact address in the User-Agent. Search is on hold, so low.
- Fix: same redirect handling as `assets.py`. Cost **S**.

### B14 low: background poster rebuild is not tied to a video
- Proof: `media_api.py:36-49`: `_deriving` keyed by media id only; `S.media()` read when the thread runs.
- Failure scenario: switch video while posters rebuild: `m3` of video B is skipped or derived from the wrong folder state.
- Fix: key by `(S.dir, mid)` and pass the `Media` object into the thread. Cost **S**.

### B15 low: media lock held during ffmpeg
- Proof: `media.py:375-396` makes poster and preview inside `with self.lock`.
- Failure scenario: a 500 MB clip's preview takes minutes; every other media edit/upload of that video waits.
- Fix: register under the lock, build derived files after it (they are rebuilt on demand anyway). Cost **S/M**.

### B16 low: wrong exception type on a bad schema
- Proof: `store.py:98` `data.get("schema", 0) > SCHEMA` raises `TypeError` for `"schema": "1"`; callers catch `(OSError, ValueError)` (`storage.py:156`, `store.py:470`).
- Failure scenario: one hand-edited project.json breaks archive / defaults with a raw error.
- Fix: check `isinstance(int)` as `validate_project` does (`store.py:126`). Cost **S**.

### B17 low: one bad preset breaks the list
- Proof: `store.py:442-448` loads every preset without a try.
- Failure scenario: one damaged preset file -> the whole presets list fails in the Inspector.
- Fix: skip and report the bad file. Cost **S**.

### B18 low: `store.restore_project` is unsafe and app-unused
- Proof: `store.py:407-422` copies straight onto `dst` (not temp + rename) and overwrites when sizes differ even if local is newer; used only by `make_full.py:161`, `make_integration.py:108`.
- Fix: mark test-only or remove from `store.py` (review list, no deletion now). Cost **S**.

### B19 low: duplicated JSON read helpers
- Proof: `inspector_api._read`, `scenes_api._prefs`, `script_api._ui`, `shell_api` (~99-109), `steps._read_json`, `media._load`, `library` (~49-67): seven slightly different copies; only library handles damage safely.
- Fix: one helper (see B4). Cost **S**.

### B20 low: oversized files
- Proof: `storage.py` 1166 lines, `session.py` 992, `scenes_api.py` 815; JS lines up to 1,331 chars (`shell.js`), 50-81 lines over 300 chars per page file.
- Failure scenario: hard reviews, merge conflicts (shell.js conflicts noted in ORCHESTRATION_V3 2026-12-04, 2026-12-07).
- Fix: split by concern when next touched; format JS once after in-flight branches merge. Cost **M**.

### B21 low: legacy code still mounted (review list, no deletion)
- `studio/spike.py` (only `make_spike.py`); old Gradio tabs `app.py:70-142` + `visuals_ui.py` (336 lines, no test) hidden by CSS (`shell.css:73-86`); `_safe` returns "ERROR:" strings into a hidden status box (`app.py:25-32`). Most wait for sessions 12-17 to replace them.

## Ideas (proposals only; nothing built)

1. `name_taken()` + B1 test (create over a stub, over a trash item, over a Drive-only folder). Cost S, risk low.
2. Video id guard for every page call (B2) with a "This tab is out of date, reload" banner. Cost M, risk low (one more field per call).
3. `store.read_json(..., damaged="aside")` used everywhere + a fuzz test that truncates each JSON file of a video and checks that every op refuses instead of overwriting. Cost S, risk low.
4. Archive as a background job with the restore progress UI (B5). Cost M, risk medium (storage code was hardened in 4 rounds; re-run storage suites).
5. `Studio.idle()` test hook and a sleep-free helper in `tests/insp_common.py` (B9). Cost M, risk low.
6. Add `pyflakes` (unused imports, undefined names) to `run_all.py`. Cost S, risk low (no new runtime dependency; dev only, ask before adding).
7. One JS formatting pass after v3-10 merges (B20). Cost S, risk medium (big diff, conflicts with in-flight branches).
