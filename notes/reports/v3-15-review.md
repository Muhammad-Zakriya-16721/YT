# Report v3-15 Review (branch v3-15-review; head = `git log -1`; NOT merged, no PR)
Labels: VERIFIED = ran here (headless Chromium, fake engine, real ffmpeg); UNVERIFIED = needs real Colab.

## 1. Built (all BUILT unless stated)
Review page (`static/review_page.js/.css`, `review_ui.py`, `review_api.py`, `review_core.py`): checks card ("Checks ran first", honest wording, Re-run, details per group), beat list with state glyph + word + one line, filters All / Notes / Flags / To do / Changed, centre frame with caption painted by SubRender and source chip, findings with Why? and Fix links (Scenes / Voice / Subtitles at the beat, Back to Review chip), Approve (A, moves to next open beat, wraps, ends at the checklist), Flag (F, reason required, Other needs a note, same beat twice = one flag), J/K, Space plays the beat, W / Watch = in-browser sequence player (beat pictures + combined narration + captions, chapters, seek bar, mark watched or "watched another way"), checklist, Approve all clean beats (footer, count, confirm, Undo), Continue anyway (typed reason, kept, in the Markdown), Skip Review (reversible), older-video banner, copy packet + strict paste, Markdown export, Ctrl K actions, `?` keys, Inspector section `review` (levels per check, long-still limit, reset switches), docs step-review / review-settings / review-packet. `steps.py`: "review" removed from NOT_BUILT; done = all approved + no flag + no blocker + watched; older rendered videos and skipped videos are never gated (Q5). Files: review_state.json, ai_report.json (atomic, via `_enq`). Decision keys = content hash (text, media, subtitle words + clip, style), so re-numbering keeps approvals and any change resets only that beat.

## 2. Tests (all foreground, one after another)
- tests/test_review.py 175 checks OK. run_all 104/104 after the merge (test_fix_7_notebooks passes now).
- tests/playwright_review.py 167 checks (14 sections): 3 full runs before the last two features all passed (162/162); after Continue anyway + merge: 112 + 55 passed once.
- Existing suites on my branch: shell3 298/298 (also after merging origin/main), home 179, home_features 40, inspector 163, shell4 79, storage 113, script_step 231, library_settings 171, settings2 35, qol OK, qol_import OK, script OK, media OK, ui_a OK, fix OK, picks_bugs OK, shell OK, voice 208, voices 80, look 153, scenes 141, scenes2 91, prompts 89, card 102, diagram 96, gif 155, subtitles 142, styles 188, models 35.
- Flakes seen: subtitles 1 run "Connection errored out" console line (clean rerun 142/142); models 34/35 once (rerun 35/35). Not investigated.
- Not re-run after the final merge: every suite except run_all, shell3, home, inspector and playwright_review (main only added a selector line to shell3).

## 3. Existing tests UPDATED (why)
test_steps, test_home_api, test_home_consistency, test_looks, playwright_shell3, playwright_home: Review is built (state "locked" not "notbuilt", Next from Subtitles goes to Review, counter tops out at 6, Pantheon-type older video has Review open and optional). shell3 R6 selector has `#vs-layer .rv`. playwright_qol: a `mouse.click(700, 760)` landed in a textarea after one more hidden component shifted the legacy Script tab; replaced by blur().

## 4. Mutation checks: NOT RUN
My mutation script and hand mutations were blocked by the auto-mode permission check (twice), so no mutation of the new tests was run. (One mutation, `gate_on` always True, was left applied by an interrupt and restored with git checkout; no test result from it.) The new tests have not been shown to fail without their fixes except where I saw them fail while developing: stale beat-detail cache (flag reopen), missing busy marker, paste dialog lookup, damaged report, render-file signature (older rule).

## 5. Facts re-checked vs brief section 3
NOT_BUILT had "review": changed. No approvals/flags storage existed: now exists. No AI API: still true (packet path). review.json (no_label tick) is read, never written. Scenes already blocks missing origin / AI class / photoreal label, so those blockers only appear when state changes while Review is open; Review-only blockers: CC BY-SA, incomplete CC BY credit, missing archive licence.

## 6. Overrulable choices (MAIN-decided, USER-approved unless noted)
Q1-Q5 as recommended. Mine: watch stays valid unless the beat count or total length changes; "Mark as watched" after the end or "I watched it another way" (confirm); long-still limit 20 s (judgement); card called "Checks ran first"; clean = no notes, no blockers, no flag; note max 1000 characters (longer is refused, not cut).

## 7. NOT BUILT
Local vision model (parked, notes/questions/review.md); "Approve all notes"; per-note dismissal; Library licence form / card label deep links; copy-summary button (Markdown download instead); clips synced to narration in the player; online research and OSS file; mutation checks; the other suites after the merge.

## 8. Anti-slop (R8) and checklist
No gradients (flat tones), no blur, no emoji, left aligned, kit icons, press scale only, motion has a job and respects reduced motion (tested: 0 running animations), status = glyph + word, no native popups. Checklist A: decisions are atomic files queued for Drive, honest Saved chip incl. disk-full "Not saved" (tested), two tabs and double click tested, F5 restores beat; kill-test with SIGKILL NOT run (UNVERIFIED), Drive retry UNVERIFIED. B: Markdown export tested (name, content). C: counts equal across footer, row 2, Home (disk vs open tested); locked preview unchanged. D: keys, ? overlay, (i) docs, reduced motion, R1/R5/R6/R9/R10/R12/R18 at 1100/1440/1920 tested; screenshots in `studio-app/design_shots/v3-15/` (viewed: open, flag, checks, watch, older, inspector, 1920).

## 9. Real-Colab checklist (USER, UNVERIFIED)
1. Whisper-based audio-sync notes on a real narration (here no clip had a result). 2. Whole-video player through the share tunnel: seeking in episode.wav, picture loading, caption fonts. 3. Keyboard flow (A F J K W Space) in the Colab iframe, clipboard copy of the packet. 4. 300-beat video speed on the 12.7 GB VM.

## 10. Counts and numbers
300 beats: first view 0.5 s, cached state 76 ms, one approve + move on 0.47 s, approve all clean 1.7 s (Playwright).
