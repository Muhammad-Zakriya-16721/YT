# Report v3-13-subtitles (branch v3-13-subtitles off origin/main 6c5812e; NOT merged, no PR)
Labels: VERIFIED = ran it here (test/screenshot). UNVERIFIED = needs real Colab/Drive/GPU or was not run. AskUserQuestion was available; no question was needed: section 8 answered section 5 (all MAIN-decided, see 6).

## 1. Built
Live studio page (static/subtitle_page.js/.css, subtitle_render.js, subtitle_ui.py, subtitle_api.py): saved styles rail (used-in, Chosen, 1-9 keys, New from scratch, Paste as JSON), real beat picture, libass-shaped canvas caption (live) + the real libass frame swapped in after 0.75 s still (badge "Final renderer (libass)"), drag to move / sides = line width / corner = size / arrow keys, safe-area guides, Compare A/B (B, 1, 2), beat picker, transport + waveform from episode.wav, 16:9 / 9:16, zoom Fit/100/50/25/Phone, word track (edit text, times, split, join, delete, nudge 10 ms, amber + difference text, next amber, accept word/line/all, reset paragraph, re-align paragraph), cue strip heat map, tabs Style / Pacing / JSON (line + field errors, Apply disabled) / Docs / Ask AI, Save as new (channel default or this video) / Update (used-in confirm, updates other videos with the unedited copy), Fix all pacing flags, contrast check + Add a box, overlap check (title cards, AI label, claim tag), find and replace, SRT/VTT/ASS download, Shorts style, Look palette swatches, 200 ms cross-fade on style change, Open full inspector. Old Gradio Subtitles tab removed.
Backend: `subtitle_words.py` (per-paragraph edits with the clip's audio hash; `Engine.paragraph_spans` uses them so preview, SRT/VTT, words.json and the final render agree), `subtitle_styles.py` (`styles/subtitles/*.json` through the SyncQueue, one-time copy of old presets, name check, update everywhere), highlight mode `karaoke` (`\kf`). 14 docs pages.

## 2. Tests
python: run_all 96/96 (test_fix_7_notebooks passes here). New: tests/test_subtitles_studio.py (mutation-checked: 8 mutations killed after strengthening; ass `\kf`, name collision, end<=start were first SURVIVED, then fixed). Browser: tests/playwright_subtitles.py 142/142, run 3x. Existing suites: see section 3.
Mutations (all killed): engine hook removed; audio-hash check removed; `\kf` tag; vidguard removed (static check); rename onto another style's name; end<=start; canvas baseline factor (parity fails).

## 3. Existing browser suites (one after another, foreground)
shell3 298/298 (UPDATED: R6 selector list got `#vs-layer .sb` because the old Gradio Subtitles tab it measured is gone), script_step 200/200, inspector 163, home 175, home_features 40, library_settings 179, library_settings2 35, storage 113, shell ok, qol ok, qol_import ok, ui_a ok, fix ok, picks_bugs ok, script ok, media ok, voice 163, voices 79, look 122, scenes 81, scenes2 87, prompts 89, card 102, diagram 96. All green. playwright_subtitles 142/142 run 3x plus once more after the last fixes. Fixed late: a focus()/fill() could scroll the page layer (R1): the page now resets any layer scroll and uses preventScroll.

## 4. Parity canvas vs libass (stated tolerance)
Edges of the caption block within 4 px at 1280 wide (6 for a 100 px sample running off the frame); mean absolute difference of 3 px blurred frames <= 2 (6 for that sample). 14 fixtures, 16:9 and 9:16, serif, box, karaoke, shadow, italic: worst blurred difference 2.35, worst edge 3 px. VERIFIED. Colab ffmpeg/libass build: UNVERIFIED.

## 5. Screenshots
studio-app/design_shots/v3-13/ (1100/1440/1920 layout, tabs, compare, saved, words, json errors, pacing, offline). Viewed: layout 1100, 1440, 1920, top, compare, pacing (before and after the layer-scroll fix).

## 6. Decisions / answers
USER-approved earlier: flat JSON. MAIN-decided (section 8, used as written): Off/Word/Karaoke only (Underline/Pop NOT built, reason in research); canvas + libass frame on pause; saved styles in styles/subtitles with old presets copied; edits per paragraph with audio hash; fonts Inter + Source Serif Pro (no Semi weight); Update everywhere; max_cps 20.
Mine, logged, overrulable: (a) `word` keeps its OLD meaning (flip at word start and stay: verified with a libass frame), `karaoke` = fill sweep; (b) Alt Left/Right nudge only while a word chip has focus, elsewhere they stay the shell's back/next (spec lists both: contradiction); (c) Update everywhere writes other videos' sections.json directly (only unedited copies; Drive copy of those files happens when each video is next opened: UNVERIFIED); (d) word edits store the whole paragraph list (times rounded to 1 ms); (e) estimated timing is preview-only, render shows no captions there (existing behaviour); (f) Inspector presets for subtitle_style still use the old folder.

## 7. NOT BUILT / remains
Underline, Pop, per-word emphasis, Styles page management and style delete (session 14), engine SRT uses sub_options not the style (suggestions), Manage button disabled. Details: notes/suggestions/subtitles.md; research: notes/research/subtitles_2026.md, subtitles_oss_2026.md.

## 8. What to check on real Colab (USER)
1. Word-highlight timing by ear on a real narration (Word and Karaoke).
2. Preview vs final render parity on the Colab ffmpeg/libass build (compare the Final renderer badge frame with a rendered frame).
3. Font serving through the share tunnel (Inter and Source Serif Pro load in the canvas).
4. Waveform speed with a 10-minute episode.wav (peaks cached in subtitles_peaks.json).
5. Aligner run time for one paragraph (Re-align paragraph), and that the edits notice appears.
6. Styles copy to Drive (styles/subtitles/) and come back on a fresh runtime.
7. Clipboard (Copy AI instructions, Copy JSON) inside the iframe.

## 9. Checklist (FEATURE_CHECKLIST_V3)
| Row | Status | Evidence |
|---|---|---|
| A1 edit table | style -> sections.json (existing `_enq`) at once after 650 ms; choice -> subtitle_choice.json (`_enq`); word edits -> subtitle_words.json (atomic, `_enq`); saved styles -> styles/subtitles (SyncQueue); channel default -> defaults/subtitle_style.json (not queued, as Inspector) | VERIFIED tests |
| A2 kill-test of a real server kill | UNVERIFIED (atomic writes; damaged files moved aside: VERIFIED test_subtitles_studio + browser hostile) |
| A3 honest Saved chip | VERIFIED (disk-full answer "Not saved", offline draft kept and applied) |
| A4/A5 two tabs, double click, F5 | VERIFIED (vidguard refusal, double Save = one file, reopen restores) |
| A6 fake Drive | VERIFIED style queue (fake hub); real Drive UNVERIFIED |
| B exports | SRT/VTT/ASS download VERIFIED (names EP01_..-subtitles.*) |
| C Home | not touched (home suites below) |
| D keys, (i) docs, R1/R5/R6/R7/R9/R10/R12/R18 at 1100/1440/1920, reduced motion | VERIFIED playwright_subtitles |
## 10. Anti-slop (R8)
1 no gradient 2 no blur 3 no emoji 4 no card grid 5 left-aligned 6 no blobs 7 kit type 8 no bounce (press scale .965 only) 9 every motion has a job 10 skeleton + words, no spinner-only 11 status = glyph + word 12 native popups none, focus rings checked. VERIFIED by tests + screenshots.
