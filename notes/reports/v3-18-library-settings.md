# Report v3-18-library-settings (branch v3-18-library-settings; head sha = `git log -1`; NOT merged)
1. BUILT: Library page (kind chips, filters, rows, detail, Add files with licence rules, duplicate warn + Use existing, Use in a beat, edit licence, delete with confirmation + Undo, empty/error/offline states), Settings page (Appearance, Notifications, Shortcuts (searchable), Connection incl. Drive copy + "N files not on Drive yet", Wikimedia contact (info only), Backup zip, reserved Storage card, About), Inspector sections `app_prefs` + `library` (schemas, 5 docs pages, apply branches in `settings_api.py`), `library.py`, `backup.py`, `library_api.py`, R20 (Saved chip + leave warning).
2. TESTS: run_all 67/67 files (new: test_library, test_backup, test_settings_api); playwright_library_settings 164/164 + playwright_library_settings2 30/30 (1100/1440/1920); playwright_shell3 298/298 (R6 selector extended to the real pages), inspector 162/162, qol/script/media/qol_import/ui_a/fix/picks_bugs/shell all pass. UPDATED existing: shell3 (R6 content selector += .lbs/.sts: placeholders replaced), qol (palette bound 6 -> 12: two new Inspector sections).
3. MUTATIONS: 17 python + 6 browser detected; 2 weak tests found and fixed (R6 measured the grid box; backup trash/dot-folder exclusion untested). One mutation exposed a real bug (library/settings.json would have been excluded from backups by the settings.json rule: file renamed `library/prefs.json`).
4. SCREENSHOTS: studio-app/design_shots/v3-18/ (48, 1080 high at 1920, no stale toasts); all looked at. Visible nit left: at 1100 the Sort select wraps to a second row.
5. ANTI-SLOP (R8): 1 no purple/blue gradient OK; 2 no blur OK; 3 no emoji/icon fonts OK; 4 no identical-card grid OK (rows); 5 not all centred OK; 6 no blobs OK; 7 type tokens OK; 8 no hover bounce OK; 9 no animation without a job OK; 10 no spinner-only waits OK; 11 colour + glyph + word OK (R9 test); 12 no native popups, 2 px focus ring OK (tests).
6. UNTESTED on real Colab: real Drive (shared folder is on Drive there; writes of large library files and Drive sync of `shared/`), zip download of a large backup through the share link, GPU row (no data source), clipboard in the iframe, `exports/` disk use on the VM.
7. QUESTIONS: asked/answered 4 + extras (notes/questions/library_settings.md), all USER-approved via MAIN. NOT asked, my choices (tell me if wrong): Settings one section per nav item; Library settings fields (allowed licences, default licence, warn duplicates); AI-made needs ChatGPT/Flow; backup zip in `<root>/exports/` latest only; contact section info-only; library prefs file name.
8. SUGGESTIONS/GAPS: notes/suggestions/library_settings.md.

## Feature check table (FEATURE_CHECKLIST_V3 A, B, D + MAIN's list). VERIFIED = run, evidence named. 
| Item | Status | Evidence |
|---|---|---|
| Upload CC0 / PD / CC BY (author+title+link) / Own / AI-made / Other (source+note) | VERIFIED | test_library (all but PD), browser seed adds PD, Own via dialog |
| Unknown licence blocked, CC BY-SA refused (also "cc by sa 4.0"), empty source refused, nothing left on disk | VERIFIED | test_library refused(...) + temp-file check; browser: licence list has no CC BY-SA |
| Duplicate (sha256) warns + Use existing, never blocks | VERIFIED | test_library; playwright_library_settings dup dialog + "Add enabled" |
| Use in a beat = thin wrapper on media import; Used-in real | VERIFIED | test_library (media entry, sha8, beats list); browser: row "Used in 1", filter |
| Delete used file asks confirmation (acceptance 2), unused deletes, Undo | VERIFIED | test_library (refused without confirm; soft delete + undo_delete); browser delete dialog, Keep it, Delete anyway, Undo toast restores files |
| Licence + credit reach Package (acceptance 1) | VERIFIED for the Package description credits | test_library: CC BY credit line "- Dusk arches (Ann Lee), Flickr, CC BY. https://..." from `Session.credit_entries()` (fixed: user media was never credited before). GAP: the compile-step credits list (`checks.credit_lines`, scene plan only) still omits user media; the Package PAGE (session 17) is not built so `package_text()` end to end is UNVERIFIED |
| Render not blocked after Use in a beat | VERIFIED (found+fixed BROKEN) | ai_class was empty -> media_blockers blocked render; test_library asserts none |
| Library with 0 / 1 / 200 files | VERIFIED 0 and 1 (browser), 200 backend (list < 1.5 s); 200-row UI scroll/"Show more" UNVERIFIED |
| Huge file / wrong type / name collision / unicode name | VERIFIED backend (hostile PNG header refused, text-as-png refused, no temp left; two "same.png" get distinct ids/files; "日本語 🏛️ <b>x</b>" stored, file name ASCII). 500 MB limit with a real 500 MB file UNVERIFIED; unicode/HTML name rendering in the browser UNVERIFIED (esc() used) |
| Damaged index | VERIFIED (found+fixed BROKEN) | silent empty list + overwrite risk; now error + `index.json.damaged` kept (test_library) |
| Each pref persists server-side, survives F5 and server restart | VERIFIED | browser: F5 with localStorage cleared; test_settings_api: new Session reads same prefs + storage + library settings. "Drive" = shared folder; real Drive UNVERIFIED |
| Reduced-motion override beats system (acceptance 1) | VERIFIED | browser: system reduce + Settings Full -> VS.reduced() false; System -> true |
| Contact never in log/screenshot/export (acceptance 2) | VERIFIED with dummy `contact-secret@example.invalid` | not in zip bytes (test_backup, browser download), not in any page DOM (library, connection, contact, backup, about), 0 hits in both browser test logs, no input exists, not in any tested API answer (test_settings_api). Screenshots: not greppable; DOM clean |
| Backup: checkboxes, size estimate, manifest (path,size,sha256,app,date), zip opens, contents match manifest, excludes settings.json/voices/ui_prefs/cache/derived/trash | VERIFIED | test_backup + browser download of the real zip, hashes recomputed |
| Backup with a video missing files; restore round trip | VERIFIED | test_backup: missing media file; extract -> Session opens -> project + sections identical. A Restore BUTTON: NOT BUILT (suggestion 6) |
| Offline / stopped server | VERIFIED | Library: controls really disabled (found+fixed: page layers were never disabled); Settings: switches editable, queue flushes on reconnect, nav stays usable; stopped (502) tested for both pages, one dialog, <= 1 toast |
| Drive copy row + "N files not on Drive yet" | VERIFIED with a fake sync queue (copying/retrying, 3 pending). Real Drive UNVERIFIED |
| R20 Saved chip + leave warning | VERIFIED | chip sequence Saving… -> Saved hh:mm; "Not saved: the server is not reachable · Retry"; beforeunload prevented while a pref is unsent or Drive state is not ok; silenced by the leave-warn switch; Library add/delete/edit call the chip |
| Keyboard map | VERIFIED | Ctrl K, ?, Esc, /, Up/Down/Enter, U, Alt . (Inspector on a video step, none on global page); the Settings list names each. N and Alt Right/Left are shell keys (session 1 tests) |
| (i) + Read docs | VERIFIED | every (i) on Library, Settings Appearance/Notifications/Backup opens text and Read docs is ENABLED; one opens a docs page |
| Reserved Storage card + keys | VERIFIED | card with reason, no live controls; keys storage.auto_archive/video_idle_minutes/models.{voice,checker,aligner}.idle_minutes in JSON, changing them refused ("reserved") |
| Per-video save/auto-save sections (A) | N/A for these pages (global). Edits -> file: prefs -> shared/ui_prefs.json at click (atomic); library add/delete/edit -> library/index.json + files (atomic); library settings -> library/prefs.json; Inspector history of app_prefs/library -> shared/inspector/history (not queued). Kill -9 test NOT RUN; corrupt prefs/index files tested (defaults / explicit error) |
| Export/import (B) | N/A except backup (above); no per-video zip, no import: GAP |

## Round 2: MAIN independent verification (8 items + cheap wins), all done on this branch (checklist FEATURE_CHECKLIST_V3, R20, rule 0b)
| # | Item | Status | Evidence |
|---|---|---|---|
| 1 | Library filters wrap at 1100 | FIXED, VERIFIED | chips + 3 selects on one row at 1100/1440/1920 (test: row centres within 3 px, nothing overflows), screenshot library_1100 |
| 2 | Detail panel at 1100 (chip, (i), 80-char name) | FIXED, VERIFIED | wraps with `overflow-wrap:anywhere`, chip wraps inside the panel, 10 px margin test at 3 widths, shot library_longname_1100/1440/1920 |
| 3 | Add dialog after a refused file | FIXED, VERIFIED | refusals no longer offer "Retry" of the same file; the drop zone returns with the real error text; "Try again" only for network failures; 0-byte refused in the browser AND by the server; wrong type / hostile header now refused at the upload step (`check_upload` probes) not at Add |
| 4 | Density no-op on Library | FIXED, VERIFIED | Compact shortens rows (test: height drops > 8 px), thumbnails smaller, Settings rows tighter |
| 5 | Backup enabled with 0 files | FIXED, VERIFIED | disabled with a visible reason + tooltip (browser test with `channels/` and `library/` moved away) |
| 6 | Settings fixed 860 px column | FIXED, VERIFIED | section max width 1240, nav grows to 300; test: >= 1100 px at 1920 (appearance, connection, backup) and centred at every width |
| 7 | Add dialog form visible before a file | FIXED, VERIFIED | `[hidden]` now wins over the grid rule; test asserts no field/select is visible before a file |
| 8 | Weak test (Own without ai_class) | FIXED | test_library: all six licences use-in-beat -> origin, ai_class, label, no media blocker; mutation "Own without ai_class" DETECTED |
| w1 | Backup warns on missing audio / corrupt project.json / damaged index | DONE, VERIFIED | `backup.warnings()` + warning box; test_backup + browser (corrupt project.json named before building) |
| w2 | Damaged library index disables Add/filters | DONE, VERIFIED | browser: disabled with reason, raw file kept, repair re-enables |
| w3 | Undo after F5 | DOCUMENTED | trash kept one day in library/.trash; stated in docs page library-page.md. No UI to restore after the toast |
| w4 | Button inside role=option row | FIXED | rows are plain list items with `aria-current` (no listbox/option role) |
| w5 | 'Other' credit lacks 'not verified' | FIXED, VERIFIED | Package credit/licence note says "(licence not verified)" (test_library, mutation detected) |
| extra | Found by looking at screenshots: chip stayed "No internet" after reconnect when the last save state was 'ok' (shell.js `drawRow1`) | FIXED, VERIFIED | test: Saved hh:mm after offline and back; mutation DETECTED. Affects every page using Studio.save('ok') (Inspector too) |
Tests after round 2: see the final numbers in the last message of this session (run_all, playwright_library_settings 178, playwright_library_settings2 35, shell3, inspector and the other suites).
