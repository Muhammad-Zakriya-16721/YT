# Review of the USER's first real-Colab run (feedback 2026-12-08)
Reviewed on origin/main **ee41faf** (contains sessions 1-10 + 11 diagram + 20 hardening). Read-only: no code, test or notebook changed. Branch `review-colab-feedback-2026-12-08`.
Labels: **VERIFIED** = reproduced here (script in `notes/reviews/repro/`, screenshot in `notes/reviews/shots/`) or file:line read; **UNVERIFIED** = plausible but not reproducible without Colab/GPU. Venv `/tmp/gv` (gradio 6.32.0, fastapi<0.140), Chromium via Playwright, fake TTS engine. The Wikimedia contact was never read.
"Fixed by 11/20?" = does the bug still reproduce on ee41faf. **Answer for every item below unless stated: NO, still reproduces** (sessions 11/20 touched toasts, Starting look, Colab cell, hooks; none of the Next/Voice/Look/Scenes bugs).

## Executive summary (15 lines)
1. **The dead, label-less "Next" button is one bug, VERIFIED**: after *Start process* the Script page leaves `aria-busy="true"` on the shared footer button (`script_step.js:342`, never cleared: `:361` navigates without `footerSync`, `shell.js drawFoot :398-408` never removes it). The kit then makes the label transparent (`vs/ui.css:72`) and a capture-phase guard swallows every click (`vs/ui.js:429`). Alt+Right is dead too. Affects every step of every video created in that tab, until F5. Fix = 3 lines + a test.
2. **Ctrl+Enter regenerating Beat 1 is a zombie handler, VERIFIED**: the old Script/Audio page (`script_page.js:163`) still listens on `document` and clicks its hidden `#sp-make` for ITS stale paragraph. The spec has no "Ctrl+Enter = Next" (Next is Alt+Right); Ctrl+Enter is only Start (Script), Apply (Inspector), save (Look).
3. **Idle "Unload all" does not kill the server** (code: refs dropped + gc + `empty_cache`, no process exit). Verified real hazard: the next video open reloads the voice model (97.6 s on the USER's Colab) **inside `Session.lock`** (`session.py:169`, `models.py:159`). Most likely cause of the "stop" (UNVERIFIED): the old notebook cell returned at once, so Colab's idle timeout applied; main already blocks (`demo.block_thread`, commit d4edb07). The idle card text "(a few seconds)" is wrong.
4. **"GPU: not reported by this build"** is a hard-coded `None` (`settings_api.py:58`); real data already exists in the app (`gpu_mb`, torch, nvidia-smi). 11 placeholder spots listed in section C.
5. **Open Colab** goes to the colab home (`shell.js:140`); **no official API gives the notebook URL/ID from inside a runtime** (searched, nothing). Honest design: USER pastes the notebook link once (stored on Drive).
6. **Voice**: play icon never swaps (CSS keys off `aria-pressed`, code sets `data-state`), wave moves only on `timeupdate`, per-clip progress exists in the API (`gen`) but the page never reads it, a take plays on a second audio element so the main player stays idle, takes capped at 3 and the oldest auto-deleted (`takes.py:13,88`).
7. **New-voice drawer**: a click outside closes it and wipes the clip, words and name (`voice_page.js:410,428`); "Hi" is accepted for a 26 s clip (`voices_api.py:189` checks only non-empty); a Whisper "suggest words" backend already exists (`voices_api.py:200`) but the drawer has no button. dB numbers are computed correctly (tested) but "peak 0.68" is a linear value, not dB.
8. **Look**: pasting JSON fills the form but "chosen" needs a *saved* look id (`looks.py:339`); the explanation is below the fold; thumbnails are non-interactive `<figure>`s. **Scenes**: dropped picture overflows its zone, three nested scrollers at 1100x700, 12 more items. **Render**: old Gradio tab; session 16 replaces it.
9. **Systemic**: only 3 CSS rules in the whole app style an *open* trigger (`aria-expanded`); gear, "+", bell, connection chip, row menu, quick-actions show **zero** change when open (measured). Native number spinners in 7 places. One token-level fix proposed (section D).
10. Fix plan: 5 sessions v3-21..v3-25 (section G); 12 USER questions (section H); Colab-MCP automation list (section F).

---
# A. Per-item entries
Format: **saw** (USER) / **verified** / **cause** / **fixed?** / **fix, cost, risk** / **severity** / **decision**. Cost S < half day, M ~1 day, L > 1 day.

## A1. Global
### G1 Loading animation (img01)
- Saw: black screen, tiny brown isometric loader, "Loading...". Verified: the string "Loading..." is in Gradio's own bundle (`gradio/templates/frontend/assets/statustracker-*.js`); the studio has no splash of its own (grep: none). Slowing the JS in Chromium shows "Loading..." for ~1 s before the shell appears (`shots/g_splash_2.png`). Cause: Gradio's pre-hydration screen, not styled by us.
- Fixed? No. Fix: inline studio splash in the `head` (logo arc + verb "Starting Voice Studio" + elapsed seconds, `role=status`, reduced-motion variant) and hide Gradio's loader; remove it from `Studio.boot` (`shell.js:569`). S, low risk. Severity low. Decision: Q12 (what should it look like).

### G2 Red box in row menu (img02): empty "(i)" bar
- Verified by code: `home.js:207` always prints the header "Open at step (i)" then `p.steps.map(...)`; for an On Drive only video with no stored summary `p.steps=[]` (`home_api.py:138-143`, `no_summary`), so the header is followed by nothing (the USER's Demo/Demo 2 rows say "no step summary stored", img17). Fixed? No. Fix: when `steps` is empty hide the header and show one disabled line "Restore to open at a step" (real reason, R18); also "Duplicate as blank script: Open it first" should say why in words. S. Severity low.

### G3 "Open video home" while on Home (img02/17)
- Verified: `home.js:83` (Continue card) and `home.js:208` (row menu). "Video home" is the spec's per-video overview page (spec/video_home.md), not the app Home, so the button is correct but the name misleads. Fix: rename to "Open video overview" (or "All steps of this video"), same in Ctrl K and docs; keep the spec term in notes. S. Decision Q9 (name).

### G4 Native number arrows (img03) "almost everywhere"
- Verified by grep: native `<input type=number>` with browser spinners at `storage.js:181` (Settings > AI models and idle minutes), `card_page.js:242`, `diagram_page.js:229`, `inspector.js:287`, `look_page.js:302` (Compare beat), `scenes_page.js:150` (Start at). Only `script_page.js:61` and `script_step.js:81` use the kit `.vs-stepper`. Native `<select>` still in legacy `media_cards.js:28` (R5 says none). Fix (kit): global rule `input[type=number]{-moz-appearance:textfield;appearance:textfield}` + `::-webkit-inner-spin-button,::-webkit-outer-spin-button{-webkit-appearance:none;margin:0}`, and use `.vs-stepper` wherever a number is the main control (idle minutes, beat, seconds); keep a plain number field with no arrows for pixel values. M (7 places + tests). Severity medium (looks broken, all pages). No decision.

### G5 "Opened = highlight" everywhere (img04 and "all means all")
- Verified (measured, `repro/f3.py`): with the mouse away, `aria-expanded=true` changes **nothing** computed on gear, "+" menu, bell, connection chip, row kebab, Ctrl K. The 0.07 background seen earlier was only hover. Only 3 CSS rules style an open trigger (`frame.css:25` switcher, `vs/ui.css:115` select, `:307` info button). See table D1 and kit fix D2. Fixed? No. Severity **high** (USER stressed it), cost M (one kit rule + audits). Decision Q3 (which "on" colour).

### G6 Search too small, no hover
- Verified: Home search `.hp .srch` 220x32 px, border changes only on `:focus-within` (`home.css:13-14`), no `:hover`; switcher search `.sw-search` (`frame.css:180`) same; Voices `.vsp-q` flex 320. Fix: kit `.vs-search` (min 280 px, 40 px high at >=1440 wide, hover = border line3 + background raise, focus = clay ring, clear button when text, `/` hint) used by Home, Voices, Library, switcher, palette. S-M. Severity low-medium.

### G7 "GPU: not reported by this build" and no placeholders (Settings > Connection)
- Verified: `settings.js:71` prints the text; `settings_api.py:58` sets `"gpu": None` and never fills it. Yet Settings > Storage already shows "GPU memory in use: 5911 MB" (`storage_api.py:112` `gpu_mb`, img03). Real sources (all from inside the runtime): `torch.cuda.get_device_name(0)`, `torch.cuda.mem_get_info()` (free/total), `torch.cuda.memory_allocated()` (models), `nvidia-smi --query-gpu=name,memory.used,memory.total,utilization.gpu,temperature.gpu --format=csv,noheader,nounits` (the notebook already runs `nvidia-smi -L`, `make_app.py` cell 1), runtime uptime (`SERVER_START` exists), Drive free space (`shutil.disk_usage` of the Drive mount), local disk free (already in `storage_api.state`), pending Drive copies (exists). Official docs for the torch calls: https://docs.pytorch.org/docs/stable/cuda.html (UNVERIFIED here: torch is not installable in this sandbox; the two functions are used in `models.py:15-21` already for `memory_allocated`). Fix: Connection card rows = Server up since + uptime; GPU "Tesla T4 · 5.9 / 15.1 GB used · 38 %"; Drive "ok · 0 waiting · 41 GB free"; when torch is absent (CPU test) say the real reason "No GPU in this runtime". S. Severity medium. See C for the no-placeholder rule.

### G8 "Channel name + numbering": what does numbering mean, where is (i)
- Verified: `script_step.js:81` (Number stepper) and `:78-80` (Channel select) have no (i). Meaning (VERIFIED `store.py:40-47`, `script_step_api.py:299`): channel = one folder per channel under `channels/`; number = episode number (1-999) that becomes `EP01_<title>` in the folder name; two videos in the same channel may share a number only if the titles differ (`storage.name_taken`).
- Proposed (i) text, shown on a combined label "Channel and episode number": "**Channel** groups your videos: one folder per channel, so 'History' and 'Engineering' stay apart. **Episode number** counts the videos of that channel (EP01, EP02, ...). It is the first part of the video's folder name, for example History / EP03_aqueducts-of-rome, and it sorts your list in order. Pick the next free number. You cannot rename it later (the folder name is built from it)." (the last sentence is true today: title field says "Renaming is not built yet", `script_step.js:78`; Q: keep or build rename). S.

### G9 Shift+Enter splits, Enter = new line, blank-line rule stays
See section A5 (script editor). 

### G10 Idle: unload all stopped the server; one small model must stay
See B2 (b). 

### G11 / G13 "Server stopped: toasts, loading, boxes, tabs worked; buttons say not reachable and are disabled" 
- USER: good. Nothing to change. (Covered by tests R11; one honest gap: the dialog text says "Run the last cell" (`shell.js:139`), but on main the launch cell is the 3rd and **blocks**; the last cell is only the closing/backup cell. Wrong instruction; see G12.)

### G12 "Open Colab" opens colab.research.google.com
- Verified: `shell.js:140` fixed `href="https://colab.research.google.com/"`. Research (searched 2026-12-08): no official Colab API/doc returns the current notebook's URL or Drive file ID to code running in the runtime. Found only: an EBRAINS wiki page saying there is no native way to get the notebook file name from inside it (rev 2021, may be old) and Google's *Colab API* `runtimes.get` (https://developers.google.com/colab/api/reference/rest/v1beta/runtimes/get), which describes runtimes of the requesting user, not a notebook ID. Browser side: the app runs in a top-level tab of `*.gradio.live` (share link), so it has no access at all to the Colab tab (different origin; reading another window's `location` throws a cross-origin DOMException, MDN/WHATWG general rule). Inside the Colab output iframe `window.top.location` is cross-origin too (UNVERIFIED for Colab specifically; the search found no Colab doc).
- Undocumented tricks people mention (Jupyter `/api/sessions` on the runtime agent, `google.colab._message.blocking_request('get_ipynb')`): **UNVERIFIED, undocumented, could break any time**; `_message` returns notebook JSON, not a URL. A Colab-connected Claude could test them once (section F) but I would not ship them.
- **Safest, honest design**: (1) Settings > Connection gets "My notebook" = a field where the USER pastes the Colab notebook link once (stored in `VoxCPM_Studio/settings.json` on Drive next to the contact; never logged); (2) the notebook's launch cell prints "Notebook link: paste it into Settings > Connection once" with a one-line cell snippet that tries nothing undocumented; (3) "Open Colab" uses the saved link, else opens colab.research.google.com/ and the dialog says why ("the app cannot know which notebook you use; paste its link in Settings"). Cost S, low risk. Decision Q7.

### G14 Every Colab restart = new share link; what does Reconnect do?
- Verified (code + FAQ in `notes/drafts/colab/REPORT.md`): after a stop the dialog correctly says "This page will not reconnect by itself" (`shell.js:139`), "Check again" polls the OLD address `/healthz` (`shell.js:26-28`); an old address can never come back after a new runtime. So *Reconnect cannot work across a restart; it can only help for a network blip or a restart that keeps the same share URL (not guaranteed; Gradio share links are random per launch, https://www.gradio.app/guides/sharing-your-app, UNVERIFIED expiry details)*.
- Honest UX: the stopped dialog says "A restarted notebook always has a NEW link. Open the notebook, run it, open the new link." and offers: Open Colab (G12), Copy steps (fix wording: "Run the notebook (Runtime > Run all); the 3rd cell prints the new link and password"), "Check again" (labelled "Try this link again", for blips only). Persisting the last link is pointless (it is dead) and storing the new one on Drive for the *old tab* to read is impossible (the old tab cannot reach Drive without a server). Optional S+: the notebook writes the new link to `VoxCPM_Studio/last_link.txt` on Drive and the USER keeps one Drive bookmark; UNVERIFIED value. Q8.

### G15 Old window: Demo 3 not shown in the new tab/window
- Verified by reading (`vidguard.py`, `app.py:257`, `shell.js:263`): (a) the server holds ONE open video (`S.dir`); a second tab on the SAME server sees it. (b) A tab left on video A while another tab opened B: its writes are refused with "This tab shows another video. Reload." (session 20, B2). (c) After a Colab restart the new server starts with **no video open**; only the last-opened video is copied back from Drive (`app.py:257`), it is not opened; the route "page + step + video" lives in the old tab's `sessionStorage` (`shell.js:263`), which a new tab does not have. So the new tab opens on Home and Demo 3 is a row ("Local · copied", img17), not the open video. That matches "didn't show/load" (UNVERIFIED which of (b)/(c) the USER hit).
- Honest UX: on a fresh server with a last-opened video, Home shows a calm line "Last time you worked on Demo 3 (Voice step). [Continue]" (the Continue card exists, img17) and the old tab's stopped dialog says "Your video is safe on Drive; open the new link and press Continue". Optionally auto-open the last video on start (USER choice, Q8b). S.

## A2. Voice page
### V1 Bottom-right Next has no label and does nothing (img05/13/14, also Look/Scenes) **[root cause VERIFIED]**
- Repro `repro/a2.py`: create a video with Start process -> land on Voice -> `#ft-next` has `aria-busy="true"`, computed label colour `rgba(0,0,0,0)`, arrow svg opacity 0, cursor `progress`; click does nothing (`view` stays `voice`; `studio:view` event never fires). Screenshot `shots/next_busy_bug_crop.png` = exactly img05/13/14 (orange button, only "Alt →").
- Cause chain: `script_step.js:342` sets busy+disabled while creating; `:361` `M.starting=false; Studio.go('video','voice')` never calls `footerSync()`; `shell.js drawFoot` (:398-408) sets `disabled`/target but never clears `aria-busy`; `vs/ui.css:72` `.vs-btn[aria-busy="true"]{color:transparent}` + `:73` icon opacity 0 (kbd has its own colour, hence "Alt →" survives); `vs/ui.js:429` `closest('[aria-busy="true"],...') -> stopImmediatePropagation` kills the click; the Alt+Right shortcut does `b.click()` (`shell.js:555`) so it is killed too. Hidden because the suite checks busy only *during* Start (`playwright_script_step.py:305`), never after landing.
- Fixed? No. Fix: (1) `drawFoot` always `next.removeAttribute('aria-busy')` unless a page footer owns it; (2) `script_step.js` calls `footerSync()` after `M.starting=false`; (3) rule: shared shell controls are never set busy by pages (page uses its own label/spinner); (4) test: after Start, `#ft-next` has no `aria-busy`, label visible (contrast >= 4.5), click goes to the next step; Alt+Right works. S, low risk. Severity **critical**: blocks the whole flow in the tab where a video was created. Workaround today: F5.
- Ctrl+Enter should mean Next? **No spec basis** (VERIFIED: grep of `design/ia_v3/spec/*.md`: every page lists `Alt Right` next step; `Ctrl Enter` = Start on Script (`script_step.js:524`), Apply in Inspector (`section_inspector.md:34`), save quick fields in Look (`look_page.js:352`)). Q1: do you want Ctrl+Enter = Next on the other steps? My recommendation: no (Ctrl+Enter is "do the primary action of this page": Voice = Make clip, Look = save, Scenes = copy prompt; Next stays Alt Right and the button).

### V1b Ctrl+Enter regenerated Beat 1 while Beat 2 was shown **[VERIFIED]**
- Repro `repro/i4.py`: paragraph 2 selected; mouse click Make -> job for paragraph index 1 (right); plain Enter on focused Make -> 1; **Ctrl+Enter -> index 0**. Cause: `script_page.js:163` (old Script/Audio page, session <=3) is still registered on `document` (`:363`) and on Ctrl+Enter clicks its hidden `#sp-make`, which makes ITS `sel` (paragraph 0). The new Voice page returns early on Ctrl (`voice_page.js:494`) and never stops it. Fixed? No. Fix: remove the legacy `script_page.js` key handler (or guard `Studio.view().step`), and add a test "Ctrl+Enter on Voice starts no job except the displayed paragraph". S. Severity high (silent wrong action).
- Check the rest of the old page: its single keys H/R/N/Space are blocked only because `spMode==='voice'`; list in `script_page.js:160-169` all dead code on v3 pages. Delete the old page when session 16 lands (Q: part of v3-21).

### V2 Play/pause button did not change
- Verified (`repro/i1.py`): clicking play sets `.vs-swap[data-state=pause]` and `data-playing=1` (`voice_page.js:193`) but **both icons keep opacity 1/0** (before and after). The kit swap CSS only reacts to `[aria-pressed="true"]>.vs-swap` (`vs/ui.css:94-96`); `#vp-play` never gets `aria-pressed`. Same code on old build. Fixed? No. Fix: `setPlaying` sets `aria-pressed` on `#vp-play` (and the Look/Scenes/Voices play buttons: check each) + test "icon computed opacity swaps". S. Severity medium. Also R2 hover/pressed colours exist (`voice_page.css:118-121`).

### V3 Play bar not smooth/immersive
- Verified: the played fraction is applied only in `timeLabel()` which runs from `au.ontimeupdate` (`voice_page.js:508`); browsers fire `timeupdate` a few times per second (HTML spec says at least every 250 ms; UNVERIFIED exact rate here), so the bars step. No particles/glow exist; RULES motion design 2 ("head and glow": bars near the head scale 1.08, play/pause cross-rotate, fade on end) is only partly built (swap broken, head scale not driven per frame). Reduced motion: `voice_page.css:113,127,133` handle it.
- Fix: while playing, a `requestAnimationFrame` loop reads `au.currentTime`, sets the head position with `transform`, scales the 2 nearest bars, 60 fps, stops on pause/end/hidden tab; optional subtle particle layer (canvas, <= 24 dots, opacity/transform only, off under reduced motion/low power/`document.hidden`). M, medium risk (perf at 260 bars: use one transform on a head element, class toggles by index range). Severity low-medium. Decision Q5 (how much "immersive": particles yes/no).

### V4 No progress while a clip is made (USER stressed)
- Verified (`shots/i_gen_1.png`, 10 s fake generation): the UI shows verb "Remaking with narrator_v2" + clock "0:06" (overlapping the bottom of the waveform: layout glitch), the button "Making..." and a queue row "Para 1 making 0:04"; the right-hand ring/bar counts **clips** (1 of 2), not progress inside the clip. No per-clip bar, no percentage, no ETA.
- Real data that exists: engine `gen[pi]` 0..1 computed from model iterations (`jobs.py:395-398`, `estimate.ProgressModel`), `overall` and `eta_s` in the snapshot (`jobs.py:129`), per-job `elapsed`. `voice_api.py:220` already sends `gen` per paragraph in `state`, but **`voice_page.js` never reads it** (grep: no `.gen`). `eta_s` is sent only once the calibration exists (`voice_api.py:231`, i.e. after the first real clip on a runtime); the first clip has no ETA. Missing: queue position text per waiting clip, "model loading" phase for a cold voice model (loading kind is in `poll_part.loading`, `storage_api.py:254`, shown elsewhere).
- Fix: R4 motion design 1 (equaliser + ledger): under the player a thin bar `scaleX(gen)` with sheen, verb, mono elapsed, "about 12 s left" when `eta_s`, "Loading voice model, ~100 s" when cold; the bar also in the paragraph row and the footer; completion: bars collapse to a check. Also fix the verb/clock overlapping the wave. M. Severity **high** (USER repeated). No decision except Q5.

### V5 The highlighted areas in img05/img08
- Paragraph filter chips: a chip with count 0 is clickable and gives "No paragraph matches this filter. Show all" (img08; `voice_page.js:129-130` sets `data-zero` but keeps it active). Fix: zero chips are `disabled` (with reason "Nothing here") and the list auto-falls back to All. S.
- "Stopped at paragraph 2: it has no audio. Dismiss" (img05) while the progress ring says 2 of 2 clips ready: the Listen-through message stays until Dismiss (`voice_page.js:399-402`), never re-evaluated. UNVERIFIED how it arose (a Listen-through while clip 2 was missing, then the clip was made). Fix: clear/recompute the message when the cause disappears (clip made). S.
- "Heard back" label vs seg "Sounds right / Redo this one / Not heard yet" is fine; key hints row (H, R, N, Space) fine; takes block see V13; footer wording "Done 2 of 2 clips ready, 1 heard back / Optional 1 not heard yet. Next Continue to Look." mixes status and next: proposed one line "Voice done: 2 of 2 clips ready (1 not listened to, optional)." + Next button label. Q10 (wording).
- Verb "Remake clip" is shown when no clip exists? (img09 "Remake clip" on a made clip is right.) OK.

### V6 New-voice drawer hid after clicking outside; could not find it again
- Verified (`repro/j2.py`): the scrim has `data-x` (`voice_page.js:410`) so a click outside = `closeDrawer()` (`:433`); reopening runs `DR.data=null; DR.path=null` (`:428`): clip, words, name, checks are **all lost** (screenshots `j_drawer_26s_Hi.png`; after the outside click the drawer is gone, reopen shows empty fields, VERIFIED). The only way back is "New voice..." (Voice side panel) or "New voice" (Voices page); nothing says so. Fixed? No.
- Fix: scrim click does not close when the drawer has content (ask "Discard this voice? / Keep editing" with the kit dialog, R5) or simply ignores the scrim; keep the draft in memory + `sessionStorage` (name, words, mode; the imported file path stays valid on the server), and a visible chip "Voice draft (Testing) - continue" in the Voice side panel. S-M. Severity high (data loss). Q6.

### V7 Are the dB values correct? (img06) **[numbers VERIFIED, wording not]**
- Test (`repro/j1.py`, synthetic speech-like 24 kHz clips, known level and known noise): amplitude 0.68 -> `peak=0.682` (= -3.3 dBFS) OK; noise at -60 dBFS -> measured -60.0, speech frames -7.1 dBFS, difference 52.9 dB (the USER's "53 dB" is exactly what a clip with amplitude 0.68 and almost-silent gaps gives); noise at -40 dBFS -> 33.0 dB; noise at -20 dBFS -> 13.3 dB and a warning; clipped clip -> "16.61 % of samples at the limit"; quiet clip (0.05) -> warning. So `clipcheck.check_clip` (`clipcheck.py:17-38`: 25 ms RMS frames, speech = 90th percentile, noise = 10th percentile) is **numerically right for clips with pauses**.
- Problems: (1) "peak 0.68" is a linear 0-1 sample value, a non-expert reads it as dB; say "loudest point -3 dB (limit 0 dB)". (2) "Level good" only tests peak >= 0.1 (`clipcheck.py:46`): a clip at 0.99 without clipping, or at 0.11, both "good". Better: good = loudest point between -12 and -1 dBFS and average speech level -35..-14 dBFS (my defaults, **not from a source**, label as advice). (3) "53 dB between speech and background" is jargon; say "Background noise is very low (53 dB quieter than your voice)". (4) A clip with digital silence (all-zero gaps) gives 110 dB (`j1.py`), suspicious for denoised/gated audio; cap the display at "> 60 dB: very clean (maybe gated)". (5) A steady tone with no pauses reads as "noisy" (0 dB), and continuous speech with no pauses under-estimates noise: say "needs short pauses to measure". Cost S. Decision none (wording in Q10).

### V8 "Words in the sample" accepted only "Hi" for a 26 s clip; Whisper transcribe button
- Verified (`repro/j2.py`): 26 s clip + words "Hi" + name -> Save worked, voice on disk (`voices/Testing/voice.json`). Cause: the drawer sends `confirmed: true` (`voice_page.js:476`) and `voices_api.confirm_words` (`:189`) only rejects empty text and > 4000 chars; `voice_stats(chars=...)` takes the characters for a pace profile but nothing compares them with the duration. A Whisper helper exists server-side (`suggest_words`, `voices_api.py:200`, UI `guessWords` in `voices_page.js:212`, only on the Voices page, not in the new-voice drawer).
- Proposed flow (USER idea): drawer step 2 "Words in the clip": button **Transcribe with Whisper** (disabled with reason if the checker is not loaded; shows "Listening to the clip ~5 s" with the R4 loader); the box fills with the guess; buttons **Accept** (marks confirmed), **Edit**, **Remove**, **Re-transcribe**; Save is disabled until the words are accepted and pass the length rule. Whisper's output is only a suggestion until Accept (existing rule, `voices.py:230`).
- Length rule (my proposal, thresholds are **my defaults, UNVERIFIED as to source**): speech rate is typically 2-3 words/s for narration (about 120-180 wpm). Hard stop (Save disabled): words/second < 0.8 or > 5 (for 26 s: fewer than 21 or more than 130 words). Soft warning: < 1.5 or > 3.8 w/s ("This text looks short for a 26 s clip. Did you type all the words?"). Count words with the same tokenizer as `spoken_chars`; ignore clips < 3 s. When a Whisper guess exists, also compare: word-level similarity of typed vs guess < 60 % -> warning "The words you typed differ a lot from what Whisper heard". The clip's speech duration (active frames) can replace total duration to be precise (`voicecheck._active_bounds`). Tests: 26 s + "Hi" refused, 26 s + 60 words accepted, 26 s + 400 words refused, Whisper unavailable -> manual with warning. M. Severity high (corrupts every voice made from that sample; VoxCPM needs matching text, `voices.py:251` comment). Q4.

### V9 Voices page (img07) problems
- Verified on main (`shots/j_voices_page.png`) + img07: row menu items render as light-grey boxes (img07) = unstyled buttons in the popover; "Samples: 1 clip, 0:26 · Words confirmed" with the chip wrapping to a 2nd line and colliding with "Rights"; "WORDS IN THE SAMPLE" shows "Hi" (see V8); "Make test sentence" and "Compare with" sit in one row without labels hierarchy; heading text "One primary action: New voice opens a chooser (record or import a WAV)..." is builder language (on main it is shorter: "New voice opens a chooser..."; still reword); "Check this sample" is a lone ghost button. The same drawer-with-scrim data loss as V6 on this page (`voices_page.js:167-181`). Fix list: style popover items with the kit menu (`.menu3` look), grid for the facts block, "Check this sample" runs automatically on select. M. Severity medium. (The red boxes in img07 only mark these areas; I list what is visible.)

### V10 No way back to the step I came from (Voices page opened from the Voice step)
- Verified: Voices/Styles/Library/Settings pages have no breadcrumb; row 2 is hidden there. The route (`vs-route`, `shell.js:263`) remembers only the *current* view. Fix: when a global page is opened from a step (e.g. "Open voice library" in Voice), store `from={vid,step}` in the view state and show "<- Back to Voice (Demo 3)" at the top-left of the page; Esc/Alt+Left also. S. Severity medium. Q (none).

### V11 Deleted voice is in Drive `_trash`
- Verified: delete = move to `voices/_trash` (`voices.py:155-175`), listed under "Recently deleted" with Restore (`voices_page.js:48,205-208`) and an Undo toast; the app never erases it; refusing restore if the name exists again (`voices.py:198`). OK as the USER notes. Gap: Drive `_trash` is never emptied (by design, ruling 2026-12-07); show its size in Settings > Storage. S.

### V12 Playing a take at the bottom does not play/show the main player
- Verified (`repro/i2.py`, `shots/i_take_play.png`): `playTake` (`voice_page.js:264`) uses a second element `auT`, pauses `au` and forces `setPlaying(false)`; the main player stays "0:00 / 0:02, play", the wave does not move (`timeLabel` reads `auT` only for the label, `wave.set` skipped `!playingTake`). Fix: one audio element, change `src` to the take (keep the current clip's URL to switch back), main player shows "Take 2 (not current)" with Use this / back to current. M. Severity medium.

### V13 Takes: scroll, vanishing Take 1, 3-take auto limit, "Keep" button
- Scroll: not reproduced. At 1100x640 with 3 takes `#vp-main` (the middle column) scrolls (682 > 448 px) and the page does not (`i2.py`); nested `.vs-layer` also scrolls (R1 violation, see S-list). UNVERIFIED what the USER hit on Colab (maybe wheel over the nested layer). Add a test "wheel on the takes list scrolls the column".
- Vanishing Take 1: **VERIFIED by design**: `MAX_TAKES = 3` (`takes.py:13`) and `sync()` deletes the oldest non-current take when a 4th arrives (`:88`); after 5 makes only takes 3,4,5 remain (`i2.py` output). That is exactly "3 takes at a time"; the USER wants the opposite.
- Proposal (keep model): every Make creates a take (a "draft take", unpinned) and the current clip is the newest; each take has **Keep this take** (pin: never auto-deleted; only the USER's Delete removes it, with the Undo/trash rule like voices); unpinned takes beyond N are removed oldest first; the current clip is never removed. Show a count "3 kept, 2 drafts". Disk: ~100 KB-1 MB per take, trivial, but Drive sync grows: state it. M, medium risk (takes.json schema `pinned`, sync, Drive). **Q2: how many unpinned takes to keep (my recommendation 5; the USER says "save only the ones I want": 0-1 unpinned + pins)**. Also Take 3 showed `0:00` (img10): a take with duration < 1 s for the same text means a truncated generation; UNVERIFIED cause (real VoxCPM only); show real duration with one decimal ("0.4 s") and flag takes < 40 % of the expected length ("Probably cut off").

### V14 Next did nothing / both voices generated / Ctrl+Enter
- = V1 and V1b. Nothing separate.

## A3. Look page
### L1 After pasting the AI's JSON nothing was clickable; what next?
- Verified (`repro/k1.py`, `k2.py`, `shots/k_look_after_paste.png`): paste applies the look to the video's *working copy* ("Applied to this video."), the form fills, but the footer stays "No look chosen yet" and Next is blocked "Unlocks when Look is done". Cause: `look_facts` -> `look_chosen = bool(chosen and chosen.get("id"))` (`looks.py:339`): "chosen" means chosen **and saved** (`steps.py:7`, spec look.md); a pasted look has no saved id until **Save as new look** (`look_api.py:154-165`). The page does say so: "This look is not saved yet. Press Save as new look: Scenes opens when it is saved." but it is **below the fold**, partly hidden by the footer (screenshot), and "Save as new look" is a ghost button next to "Reset" at the far right bottom.
- Also verified: the three thumbnails are `<figure>` with tabindex -1, cursor auto (`k2.py`): not interactive.
- Fix (flow): after a successful "Check and fill fields" show a **sticky card at the top of the form**: "Look 'Engineering Blueprint' is filled in. Step 1 of 2: check the fields. Step 2: [Use this look] (primary, = save + choose)". "Use this look" = save as new look (name editable inline) + choose + toast with Next; the old buttons stay under Advanced. One primary in the view (R10). The footer Next while unsaved says the real reason "Press Use this look first". Thumbnails: click = enlarge/Test on that beat (the prompt panel switches to that beat); keyboard focusable. M. Severity **high** (flow blocker). Q11: is auto-save-on-paste acceptable (adds a look to the library without the USER pressing Save)? My recommendation: no, explicit button.

### L2 Copy/click animations "a bit up and down"
- Verified by CSS: every `.vs-btn` transitions `transform` with a spring that overshoots (`vs/ui.css:54-56`, `--vs-spring: cubic-bezier(.34,1.56,.64,1)`, 220 ms) and `:active{transform:scale(.965)}`; rows `.lp-row:active{scale(.965)}` (`look_page.css:10`). Release overshoot = visible bounce on large buttons (Copy test prompt 350 px wide). Anti-slop item 8 ("no bounce on every hover/press"). Fix: press scale only on small controls (<= 44 px), release with ease-out (no overshoot) on buttons wider than 120 px; copy feedback = icon swap + label "Copied" (no motion). S (kit). UNVERIFIED: I did not record frames; the USER's description "up and down" matches the overshoot.

### L3 "Until I clicked Save this look it did not let me through" 
- = L1 (gate is by design: spec says Look chosen before Scenes, R17). Matches spec; the UX is the problem.

### L4 Other things seen in img11-13
- Footer on Look: "Test look on 3 beats" ghost + "Unlocks when Look is done" + Back + Next: four items; the reason text duplicates the left "Missing choose a look". Proposed one reason line.
- After choosing (img13) the left list shows only the chosen look; the starters disappear (list not all looks). Q? (show all, mark chosen).

## A4. Scenes page (img14/15) "lots of problems"
Reviewed img14/img15 + my reproduction (`shots/m_scenes_b1.png`, `m_scenes_b2_media.png`, `m_scenes_b2_1100x700.png`). Items (S1..S14), RULES in brackets:
- S1 Footer Next label empty = V1 [R10, R18].
- S2 **Dropped picture overflows its drop zone**: the thumbnail (450-517 px) starts above the dashed box and overlaps the "ALL BEATS AT ONCE" button row (img15 and my 2688x1512 test; the zone height is fixed, the image is not contained). VERIFIED. [R8 anti-slop, layout].
- S3 **Three nested scrollers** at 1100x700: `.vs-layer 672/508`, `.gradio-container 776/508`, `scn-main 981/508`, `scn-side 791/508` (`repro/m1.py`): wheel behaviour unpredictable and a second scrollbar appears (img15 right edge). [R1: only columns scroll]. VERIFIED.
- S4 Right panel fields (Source select, Label text) touch/exceed the panel's right edge (img15; flush at 1904 px in my 1920 shot). [R6 margins].
- S5 "Use as this beat's prompt" button sits on the divider line with no spacing (img15). Spacing.
- S6 The status bar "Ready" at the top is cut off when the main column is scrolled (img15) and the heading "Step 4 of 8 / beat 2" scrolls away: make beat header + status sticky. [hierarchy].
- S7 "ALL BEATS AT ONCE" row: 4 buttons wrap to 2 lines ("Make cards & diagrams" alone), 2 of them disabled-looking (Search on hold) with different widths; the tool row under the picture wraps "Make a GIF" to a 2nd line, disabled, no visible reason (R18: reason exists as tooltip only). Fix: group "All beats" as one menu or a 2-column grid; one reason line when disabled.
- S8 Left beat list: the thin progress bar has a bright outlined segment (current beat) that reads like a focus box (img14/15); counts "2 / 2 ready", chips All/Need media/Blocked/Cards: ok. 
- S9 Order of actions: primary "Copy prompt" (right) vs left "Choose file / From Library / Search again / Prompt builder / Make a card / Make a diagram / Edit the diagram / Make a GIF": 8 equal-weight buttons, no primary (R10 wants one); group by intent (Get media | Make it here | Prompt).
- S10 Fit control "Auto / Fit / Fill" and "On-screen tag / Picture type": the tag select reads "None" / "Choose" disabled before media with a long explanation clipped at the bottom (img14); text "ONCE" selected (stray selection highlight, img15: text selection from a double click; make non-selectable labels `user-select:none`).
- S11 Wording: "A diagram drawn in the app" + "drawn in the app: a schematic, not a picture. Drop a file to use media here instead (you will be asked)" duplicated; "Say where it comes from" vs "On-screen tag" vs "Picture type" vs "Source" vs "Licence" vs "On screen": 5 words for related things (Q: unify).
- S12 Right panel title "PROMPT FOR YOUR IMAGE AI" (img14) but the footer says nothing about copied prompts; Copy prompt shows the key badge `C`; Ctrl+Enter is not offered anywhere here (see V1b).
- S13 Toast "Beat 2: image added (2688x1512)." overlaps the Source/Licence rows of the side panel (my shot): toasts at bottom-right cover content (session 20 moved them right, UX-01).
- S14 After adding media the beat is "Blocked: say where it comes from and whether it is AI" with a red bar; this is a hard block for a picture the USER just dropped: heavy. Offer a one-click "AI-made / My own / Public domain" row in the bar itself. Q.
Severity: S1,S2,S3 high; rest medium/low. Cost M-L (a Scenes polish session). 

## A5. Script editor: Shift+Enter / Enter (USER)
- Verified: the editor is ONE native textarea over a mirror (`script_step.js:4`); no Enter handler exists; Enter inserts `\n` (same paragraph) and paragraphs split at blank lines (`SEP = \n WS* \n`, `:15`, `parse` `:36`). So **Enter = new line in the same paragraph already works**; Shift+Enter currently also inserts `\n` (native).
- Proposed behaviour: **Shift+Enter** inserts `\n\n` at the caret (a paragraph break), removing spaces/tabs before and after the caret on that line, keeping the caret at the start of the new paragraph; with a selection, the selection is replaced by `\n\n`. **Enter** unchanged. Two Enters in a row still make a blank line = new paragraph (rule stays). Use `document.execCommand('insertText', false, '\n\n')` like `script_step.js:187` so native undo works (one Ctrl+Z undoes the split).
- **Open video** (`M.mode==='open'`): the paragraph count is fixed (`countErr`, `script_step.js:205`: splitting a paragraph that already has a voice clip needs a new video). Shift+Enter there must do nothing but show "This video already has voice clips: the number of paragraphs cannot change." (Q?). My recommendation: allow it in New mode only.
- Edge cases to test: selection spanning paragraphs; caret at start/end of paragraph (no empty paragraph created: `\n\n` at end only if the next text is non-empty); IME composition (`e.isComposing` -> do nothing); paste containing `\r\n`; Windows CRLF; undo/redo; mirror nodes (`mirror` spans update incrementally, `tryIncremental` must handle a split: add a test that the incremental path equals a full `parse` after Shift+Enter); mobile keyboards (no Shift+Enter: add the existing "Split here" via Alt+Enter? Q); 2000-paragraph perf (existing check `playwright_script_step.py:438-453`: assert Shift+Enter in the middle of 2000 paragraphs stays < 100 ms); `Studio.idle()` for waits. Hint text under the editor: "Enter = new line, Shift+Enter = new paragraph, blank line = new paragraph". S-M. Severity medium. Q (Open-video behaviour, CRLF).

## A6. Render (img16)
- Verified (`shots/m_render.png`, fixture): the Render step is still the old Gradio tab (JSON box, "Apply settings", Draft/Final/Cancel, `Result`), the error text "ERROR: cannot render: no scene plan yet: paste one, or ask an AI using the scene_plan instructions" comes from `session.py:905` -> `check_ready` which wants the legacy `scene_plan` section, which the v3 Scenes page never writes, so a video with 2/2 beats ready cannot render. Replaced by **session 16** (BUILD_PLAN.md:19, depends on 13 and 15; no brief file exists yet in `notes/`). Home "Continue: Render" (img17, `steps.py`) leads to this dead page. 
- Stop-gap options (Q9): (a) mark Render NOT_BUILT like Review (`steps.py:16`) so Home "Continue" and the footer Next never point to it until session 16 (S, honest: the tab shows "Render (old version)" only if the USER wants to reach it, Advanced); (b) a thin real page: the "Before you render" list from `S.check_ready()` (real data) + Draft/Final wired to `Session.render` + a bridge that writes `scene_plan` from the v3 beat media (`media_ctl`) (M, probably thrown away). **Recommendation: (a) now, 16 later.**

## A7. Other findings (ranked)
1. **High**: Voice drawer data loss on outside click (V6); `script_page.js` zombie handler (V1b); idle-card promise "a few seconds" (B2).
2. **High**: stopped-dialog says "Run the last cell" (wrong on main); `Copy steps` text same (`shell.js:139,140`, `settings.js:70`).
3. **Medium**: Settings > Connection says "Link: Private; changes each time the notebook cell is run." fine, but Idle card/Unload-all are available while a request is pending? `unload_model` refuses while a job runs (`storage_api.py:207`) OK; but not while a *video open / model load* is in progress (`Session.lock`).
4. **Medium**: opening a video after an unload blocks the request ~100 s with no progress (B2); the UI call times out at 20 s (`shell.js:18` callMs) -> 3 failures = "reconnecting" banner although the server is working (VERIFIED by reading; the 8 s fake in `repro/b1.py` shows polls stay fast, but each *act* that needs the lock waits).
5. **Medium**: Gradio's "Loading..." and svelte-i18n console warning (`status must be of type string`) on every page (`a2.py` console).
6. **Low**: hint bar "What is next ... Why this order?" shows on every page, dismissible; fine.
7. **Low**: row-2 "3 of 8 done" while Review/Package "not built" was tooltip text "Review and Package are not built yet, so this counter tops out at 6" (`shell.js:374`): placeholder text (section C).

---
# B. Deep dives requested
## B1 Next button, Ctrl+Enter, key map (item a)
Done in V1/V1b. **Key conflicts found** (grep of every `keydown` in `static/*.js`): Ctrl+Enter = Start (Script, `script_step.js:524`), Apply (Inspector, spec), save fields (Look, `look_page.js:352`), **legacy Make (script_page.js:163, zombie)**; Voice page keys ignore Ctrl/Alt/Meta (`voice_page.js:494`); Scenes `typing||ctrl||meta||alt -> return` (`scenes_page.js:570`); Alt+Right/Left = Next/Back (`shell.js:555`) works only when the button is not busy (V1). Single keys G/H/R/N/E/L/Space (Voice), J/K/C/B/U (Scenes), T/1-9 (Look), `N`/`Shift N` (Home/shell), `/` (search). No conflict between pages because each page checks its own step, **except** the legacy script_page (Ctrl+Enter). Spec key map is in each `design/ia_v3/spec/*.md` "Keyboard" section; the `?` overlay lists page keys via `addHelp`.

## B2 Idle unload and "the server stopped" (item b)
- What "Unload all" does (VERIFIED): `sto_unload_all` (`storage_api.py:374`) loops `unload_model` for voice, checker, aligner (`:203`): refuses while a job runs, else `Models.unload` (`models.py:96-109`): set reference None, clear TTS cache, `gc.collect()`, `torch.cuda.empty_cache()`. **No process exit, no thread kill, no shutdown anywhere on this path** (grep). So unloading cannot itself stop uvicorn.
- What happens next (VERIFIED `repro/b1.py`, fake loaders, voice load = 8 s): the first action that needs a model reloads it synchronously. Opening a video calls `Session._attach` which holds `Session.lock` while `make_engine` -> `Models.get("voice")` reloads (`session.py:169`, `models.py:159`). Real cost on the USER's Colab: **Voice model loaded in 97.6 s** (img03). During that time `poll`/`state` stay fast (0.0 s, they do not take the lock), but every action that takes `S.lock` (open/switch video, search, render, compile) waits; the page's calls time out at 20 s (`shell.js:18`), 3 failed calls = "Reconnecting" banner, which looks like a dead server. The idle card promises "it loads again when needed (a few seconds)" (`storage.js:153`): **wrong** (97.6 s / 24.3 s / 6.3 s per img03).
- Why the server actually became unreachable: **UNVERIFIED**. Candidates: (1) **Colab idle timeout / runtime recycled**: the old notebook cell returned at once (`prevent_thread_lock=True`), so no cell was executing; the Colab FAQ says "Idle timeouts only apply if code execution terminates" (see `notes/drafts/colab/REPORT.md` C3, https://research.google.com/colaboratory/faq.html). The USER was idle 5-10 minutes in the app tab when the idle card appeared. Main already fixed this (`make_app.py` blocking `demo.block_thread()` cell, commit d4edb07), **but untested on real Colab**. (2) a CUDA error during `empty_cache` with another thread on the GPU (no evidence). (3) the share tunnel dropping (gradio.live). A stop on the USER's side is also seen as "Server stopped" by design when `/healthz` fails 8 times or 90 s (`shell.js:18,49`).
- **The USER's rule** ("a little model is always loaded and can never be unloaded"): I cannot show that an always-loaded model prevents a Colab stop (no evidence either way; say so in the UI docs). It is still a safe rule (costs 0.4-0.5 GB, saves a reload). Recommended implementation: server-side `PINNED = ("checker",)` in `idle.py`; `unload_model` refuses it ("Always loaded: the app needs it for every check"); `idle.due()` never lists it; Settings table shows it with a lock icon, "Always on", no policy/minutes/Unload button; "Unload all" renamed "Free GPU memory" and only unloads the big model(s); tests: pinned refused via API and UI, idle card never offers it.
- Which model: **Whisper (486 MB, loaded in 24.3 s)** vs **wav2vec2 aligner (361 MB, 6.3 s)** (numbers from img03). Recommendation: **Whisper**, because a reload costs 24 s vs 6 s and it serves two features (per-clip check and the new "Transcribe with Whisper", V8); the aligner is cheap to reload and used only for captions. Memory difference 125 MB of a 15 GB T4 is small. (Q5)
- New idle prompt (only unloadable models): "**Voice model** is idle (10 min). Unload it to free 5064 MB GPU memory? It takes about **100 s** to load again (97.6 s last time). [Keep for 20 more min] [Unload voice model] [Never ask]" - the number comes from `Models.load_s` (real, measured), never a constant. Default policy for the voice model stays "Ask".
- Also fix: do not reload inside `Session.lock` (load first, then attach; or start the load as a job with progress "Loading the voice model, about 100 s", R4) and have `open` return immediately with a loading state. Cost M, risk medium (engine factory contract, `test_models_lifecycle`). Severity **high** (the USER lost a session).

---
# C. Placeholders: "no placeholder text, real data everywhere" (item c)
Proposed rule (R21): **No shipped string may say a thing is "not reported / coming later / built in a later session / not built yet / on hold".** Each unavailable thing is either (a) hidden, (b) shown with the real reason from real data ("No GPU in this runtime", "Drive is not mounted"), or (c) built. Test: grep of built DOM text in all 3 widths for the banned phrases + a fixtures run of every page. Inventory (grep over `studio/*.js,*.py`):

| # | Where | Text | Real-data proposal |
|---|---|---|---|
| 1 | `settings.js:71`, `settings_api.py:58` | "GPU: not reported by this build" | G7: GPU name, used/total GB (torch / nvidia-smi), utilisation, uptime, Drive free |
| 2 | `shell.js:13,280,288,372` + `PAGE_NOTE` `:107` | "Coming later", "Caption, card and look styles will be managed here" (Styles) | Until session 14: Styles page shows the real saved looks/caption presets/card styles (counts, names) read-only from `styles/` and links to Look |
| 3 | `shell.js:101,374` | tooltip "Review and Package are not built yet, so this counter tops out at 6"; `notbuilt` state "not built yet" | show "3 of 6 steps available" or hide counters caveat; Review/Package tabs hidden until built (Q) |
| 4 | `inspector.js:549` | "Coming later", "The Review step has no advanced settings yet" | hide the Advanced button on those steps (disabled with real reason only if a section exists) |
| 5 | `shell.js:523,565`, `scenes_page.js:183`, `prompts_page.js:11,70`, `settings.js:41` | "Archive search is coming later", "Search comes later. ...", "on hold" | hide the Search tab/button/row; Library + upload are the real sources; Wikimedia contact page only when search exists |
| 6 | `script_step.js:78` | "Renaming is not built yet: the title is part of the video's folder name." | true today; build rename (folder rename + Drive move) or word it as a rule: "The title is part of the folder name and cannot change" (Q) |
| 7 | `scenes_page.js` Variants, "Make a GIF" (disabled) | "Not specified yet", disabled with tooltip | hide until session 12; no dead buttons |
| 8 | Render step (`app.py` Gradio tab) | "ERROR: cannot render: no scene plan yet" | A6 stop-gap |
| 9 | `shell.js:139-140` | "Run the last cell", "Open the Colab notebook" | G12/G14 wording with real cell names |
| 10 | `storage.js:153` | "(a few seconds)" for model reload | real measured seconds (B2) |
| 11 | `voice_page.js` / Voices page | "The voice engine is not available in this session. It runs on the GPU in Colab." (CPU/test only) | OK as a real condition; hide in production runs |
Not placeholders (empty states with a real instruction): "No proposals yet. Press Ask AI for 3 more", "Not checked yet. [Check this sample]".

---
# D. Systemic "opened / selected / current" audit (item f)
## D1 Table (M = measured here with the mouse away, `repro/f3.py`; C = CSS read; S = screenshot; N = not audited)
| Component | Open/selected state visible? | Evidence |
|---|---|---|
| Gear (quick settings) trigger while popover open | **NO** (0 change) | M f3 (aria-expanded=true, computed bg/border/colour identical) |
| "+" new menu trigger | **NO** | M |
| Bell (notifications) trigger | **NO** | M |
| Saved / connection chip while popover open | **NO** | M |
| Row kebab "..." while row menu open | **NO** | M |
| Ctrl K quick-actions button while palette open | no (modal covers) | M |
| Help (i) toggles `.vs-info-btn[aria-expanded]` | yes, faint (bg .08) | C `vs/ui.css:307` |
| Video switcher trigger | yes (clay border .6 + chevron rotate) | C `frame.css:25,30` (my measurement selector missed it) |
| VS select button | border only (clay .6) | C `vs/ui.css:115` |
| Segmented option selected (e.g. Density Compact, Speed 1x) | yes (sliding thumb) but low contrast; the USER's img04 shows it is visible, yet he says all must change | S img04, C |
| Row-1 page tabs / row-2 step tabs | yes (colour + underline) | S |
| Voice filter chips (All / No audio / Stale / To hear) | yes (bg + border) | M f2 |
| Voice paragraph row / take row current / Look saved row / Scenes beat row | yes (tint + left bar) | S |
| Home list selected row | yes (left bar) | S img17 |
| Details/summary accordions (Inspector groups, Look "Advanced", Script "Details") | only a chevron rotation, **no background change** | C `inspector.css:88-89,130-131`, `look_page.css:38,50` |
| Popover/menu items hover/current (row menu in img07) | menu items look like native light buttons | S img07 |
| Drawers / dialogs | scrim only; no highlight of the control that opened them | C |
| Library, Styles, Settings pages (nav lists, rows) | N (not audited; Settings sections list visible in my run, current section not measured) | N |
Only 3 `aria-expanded` rules exist in all CSS (grep above).

## D2 One kit-level fix (tokens, `vs/ui.css`)
```css
:root{ --vs-on-bg:var(--vs-clay-soft);            /* rgba(208,138,92,.14) exists */
       --vs-on-bd:rgba(208,138,92,.6); --vs-on-ink:var(--vs-clay2); --vs-on-bar:var(--vs-clay) }
/* ONE rule for every control that is open / selected / current / pressed-on */
:is([aria-expanded="true"],[aria-pressed="true"],[aria-selected="true"],[aria-current="true"],[aria-current="page"],[aria-checked="true"]:not(input),[data-open],.is-open,.is-on,details[open]>summary):not(.vs-btn--primary,.vs-check,.vs-switch){
  background:var(--vs-on-bg); border-color:var(--vs-on-bd); color:var(--vs-on-ink); box-shadow:inset 0 -2px 0 var(--vs-on-bar) }
```
(inline controls use the bottom bar, menu rows the left bar). Hover stays the existing 0.07 white so hover != open. Test (generic, all pages, `Studio.idle()` waits): for every element in `[aria-expanded=true],[aria-pressed=true],[aria-selected=true],[aria-current],[data-open]` compare computed bg+border+colour with the same element after removing the attribute; require a luminance/colour difference >= a threshold (contrast >= 1.3:1 for filled, per R2) -> fails on any new component. Cost M (rule + 3 popover triggers get `aria-expanded` + audit of Library/Styles/Settings). Q3.

---
# E. Motion notes (RULES R4, R7)
Equaliser + ledger (generating) and head-and-glow (playing) are specified (RULES lines "Three concrete motion designs") but only the equaliser verb exists on Voice; the ledger bar, collapse-to-check, head scale and swap are missing or broken (V2-V4). Under reduced motion (`prefers-reduced-motion` + Settings "Reduce") durations <= 100 ms and loops stop; particles must be off there and when `document.hidden`. Test for `requestAnimationFrame` loops: stop on pause; no running animation after the page is left (`Studio.idle()`).

---
# F. What a Colab-connected Claude could automate
Premise (UNVERIFIED): a Colab MCP lets a session run cells in the USER's runtime and read outputs/files. Earlier findings: `notes/drafts/colab/REPORT.md` (C1-C15: share link vs FAQ, idle, Drive flush, pins, login over tunnel, logs, GPU check) and `notes/drafts/colabsheet/REPORT.md`.
Minimal changes to the notebook first (all small):
1. **Smoke-test cell** `colab_smoke.py` (new file in the zip, a cell that `exec`s it): imports; `nvidia-smi` + `torch.cuda.mem_get_info()`; loads the 3 models with timings (real `load_s`); one 2-paragraph video through the real engine (make, check, align); Drive write/read/sha; `drive.flush_and_unmount` dry check; prints one JSON line `SMOKE {...}` and writes `VoxCPM_Studio/smoke_<date>.json`.
2. **State dump** op `diag_dump` in `shell_api` (read-only): app version/commit, models info (`Models.info()`), idle monitor snapshot (`S.idle.last`, `snoozed`), `S.events`, hub status, open video id/step, last 200 log lines (`studio.log` exists, `make_app.py`), pip freeze. Written to `VoxCPM_Studio/diag.json` on demand and printed by a cell.
3. **Log capture**: `studio.log` already rotating (C7 fix in d4edb07); add `uvicorn`/`gradio` access log level, and a `/diag` view reachable only with the login.
4. **Screenshot of the share-link page from inside Colab**: Playwright + Chromium would have to be installed in the runtime (`pip install playwright && playwright install chromium`, ~300 MB; the runtime's network allows it, UNVERIFIED) and then `page.goto(share_url)` + login with the printed password -> PNG saved to Drive. This tests the real tunnel and the C6 login Origin question. Without Playwright: the cell only does `requests.get(share_url + '/healthz')` and `/login` (status codes) - cheap and enough for "is the tunnel up".
5. **Headless UI test mode**: expose `?test=1` so a Playwright run inside Colab can call `Studio.idle()` (already exists, v3-20).
6. **Checklist runner** reading `notes/COLAB_TEST_V3.md` items marked automatable; report PASS/FAIL as JSON.
Things Claude still cannot do: judge feel (animation smoothness, wording), real microphone, real browser clipboard/iframe permissions, Colab tab-visibility idle behaviour. Keep a 5-line manual list for the USER.
Also test the undocumented notebook-link tricks once (G12) and the idle-timeout theory (leave the blocking cell running 30 min with no browser activity).

---
# G. Fix plan (build sessions; browser checks sleep-free with `Studio.idle()`)
## v3-21 "Shell and kit hotfix" (S-M, do first; no decisions blocking)
- Next/busy fix (V1) + tests (after Start: no busy, label contrast, click, Alt+Right); remove the legacy `script_page.js` key handler (V1b) + test; `drawFoot` ownership rule.
- Kit: opened/selected token rule (D2, after Q3) + generic lint test; native spinner CSS (G4); search component hover/size (G6); button release without overshoot on wide buttons, "Copied" feedback (L2); play/pause `aria-pressed` swap (V2) for every play button.
- Stopped dialog + Settings wording (G12, G14, A7#2), idle-card honest times (B2 wording), G2 empty menu header, G3 rename (Q9), G8 (i) text.
- Placeholder rule R21 + grep test (C) for strings that are easy to fix now (#1 GPU row needs v3-22? no: do the Connection card here, G7).
Depends on: nothing. Tests: new `playwright_shell4.py` + extend voice/look/scenes suites. Decisions: Q3, Q9, Q12.
## v3-22 "Models and Colab honesty" (M)
- Pinned always-loaded model + idle prompt (B2), reload outside `Session.lock` with a progress state, measured seconds in the UI; Settings table locks.
- Connection card real data (GPU/uptime/Drive) and "My notebook link" field + Open Colab (G12), stopped dialog flow (G14), optional last-video hint (G15).
- Notebook: smoke cell, diag dump, `?test=1` (F); rebuild `colab_app.ipynb` with `make_app.py`.
Depends on: v3-21 (dialog). Tests: models lifecycle (pinned refused), idle monitor, `test_fix_7_notebooks`, connection op. Decisions: Q5(model), Q7, Q8.
## v3-23 "Voice page + voices" (L)
- Player: single audio element, take playback on the main player (V12), rAF waveform + head glow (V3), per-clip progress ledger using `gen`/`eta_s`, model-loading phase, overlap fix (V4); chips/messages (V5); keep-this-take model (V13); take duration flags.
- Drawer: no data loss + draft chip (V6), Whisper Transcribe/Accept/Edit/Remove/Re-transcribe + length rule (V8), clip-check wording (V7), Voices page polish (V9), back link from global pages (V10).
Depends on: v3-21 (aria-pressed swap, kit). Decisions: Q2 (unpinned takes), Q4 (thresholds), Q5 (immersive/particles), Q6 (outside click), Q10 (wording).
## v3-24 "Look and Scenes polish" (M-L)
- Look: paste flow card with one primary "Use this look" (L1), clickable thumbnails (test on that beat), footer reason, saved-looks list (L4).
- Scenes: contain media preview (S2), nested scrollers -> columns only (S3), panel padding (S4/S5), sticky header (S6), button groups/primary (S7-S9), wording unification (S11), AI/source one-click (S14), `user-select` (S10).
Depends on: v3-21. Decisions: Q11, S11 wording, S14.
## v3-25 "Script editor + Render stop-gap" (S-M, Render depends on Q9b)
- Shift+Enter split (A5) with all tests incl. 2000-paragraph perf; hint text.
- Render stop-gap (A6 option a) until session 16; Home Continue never lands on a dead page.
Sessions 12-18 continue as planned after v3-21; 16 replaces Render for good. Order: 21 -> 22 -> 23/24 in parallel -> 25.

---
# H. Questions for the USER (options, recommendation first)
1. **Ctrl+Enter = Next?** (a) No: Ctrl+Enter = page's primary action, Next = Alt+Right + button (recommended) (b) Yes on every step.
2. **Takes**: keep how many *unpinned* takes? (a) 5 + pin button "Keep this take" (recommended) (b) 1 + pins (c) unlimited until you delete. Also: pinned takes sync to Drive? (recommended yes).
3. **Open/selected colour**: (a) clay tint + clay border + bottom bar for every open/selected control (recommended, D2) (b) stronger filled clay for popover triggers only.
4. **Words-in-sample rule**: thresholds hard stop < 0.8 or > 5 words/s, warning < 1.5 or > 3.8 w/s (my defaults, no source), plus Whisper similarity warning < 60 %. OK, or stricter?
5. **Always-loaded model**: (a) Whisper 486 MB, reload 24 s (recommended) (b) aligner 361 MB, reload 6 s. And "immersive" motion: particles yes/no (recommend subtle dots, off in reduced motion)?
6. **New-voice drawer outside click**: (a) ignored, only X/Cancel close, draft kept (recommended) (b) closes but keeps the draft with a "Continue draft" chip.
7. **Open Colab**: (a) paste-your-notebook-link-once in Settings (recommended, only honest way) (b) try undocumented runtime tricks (not recommended).
8. **After a Colab restart**: (a) show last video as "Continue" on Home (recommended) (b) also auto-open it; and keep the "Check again" button only for blips?
9. **Names/stop-gap**: (a) rename "Open video home" -> "Open video overview" (recommended) (b) keep. And for Render now: (a) mark Render NOT_BUILT so Continue never points there (recommended) (b) thin real page (M cost).
10. **Wording**: Voice footer "Voice done: 2 of 2 clips ready (1 not listened to, optional)" and clip-check wording from V7. OK?
11. **Look paste**: explicit "Use this look" button (recommended) or auto-save a pasted look?
12. **Loading splash**: studio-owned splash (arc logo + "Starting Voice Studio", elapsed time) replacing Gradio's? And Shift+Enter in an *open* video: refuse with a message (recommended) or allow with a warning that clips go stale?

# I. Repro files
`notes/reviews/repro/*.py` (use `/tmp/gv/bin/python`, set `SA=<studio-app path>` to run against another checkout; they start the app on ports 7990-7992 with a fake engine; screenshots land in `shots/`). Screenshots: `shots/`.
