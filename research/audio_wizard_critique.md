# Audio wizard and screens: critique before the video wizard (2026-12-01)

Evidence tags: **P:n** = proto/src.html line (prototype.html differs only by the inlined splitter); **N:n** = yt-history-channel-notes.md line; **J/S/V:n** = jobs.py / store.py / voices.py line; **M:file** = mockup PNG seen. All labels are my reading of our own files; nothing here was run on a GPU. Facts from notes keep the notes' own labels (n=1 results stay n=1).

## 1. What the design gets right (keep)

1. Paragraph rail with 3 stage segments + dock with honest "dotted baseline, no fake bars" for unfinished audio (N:57, P:127-132, P:434). Matches the engine's per-paragraph, per-stage state (J:87-100).
2. Stage switches read just before each stage, with a "This paragraph / Whole script" scope and a hint saying so (P:389-395, J:78-85, N:59). Late-binding was tested (N:77).
3. Accessibility base: axe 0 violations, 33 keyboard checks, contrast 5.6:1, reduced-motion, wizard focus trap (N:88, N:64, P:224, P:543). Strong; carry over.

## 2. What is wrong or missing, against what we learned since

### A. Voice: the biggest gap (prompt-continuation made the clip+transcript the core of quality)
- **A1. No transcript confirmation anywhere.** Prototype shows a "Transcript: saved/missing" tag (P:505-506) but no way to see, edit or confirm the text. Engine: voice is unusable without `prompt_text_confirmed` (V:52, V:86-93); Whisper's text is only a suggestion (V:76-78). Result: dead end at Start (`make_tts` raises ValueError).
- **A2. The wizard lets you pick a voice that will fail.** Step 4 hard-codes two voices; "Story Testing 1" says "check consent" but is still selectable (P:567-569). Needs a gate, not a tag.
- **A3. No import path for the old voice** (voices/<id>/ref.wav + meta.json with transcript, N:195). "+ Add a voice" just jumps to the Voice tab (P:397, P:357). See section 3.
- **A4. Several clips per voice contradicts the engine.** Prototype lists 3 clips with a radio (P:505-508); `voices.py` stores ONE `ref.wav` + one transcript per voice (V:1, V:37-41). Either one voice = one clip (a "variant" is a new voice) or the engine changes. Decide before video wizard reuses the picker.
- **A5. Consent.** Engine requires a note, not a checkbox (V:29-30); prototype has a pre-ticked checkbox (P:362, P:508). Pre-ticked consent is meaningless; Colab FAQ lists deepfakes as disallowed (N:242). Note must be typed per voice, no default.
- **A6. Clip-quality chips read backwards.** Green chips named "length", "clipping" (P:506) look like "has clipping". Show verdict words ("length ok", "no clipping"), and amber only for problems (`clip_issues`, V:41).

### B. Settings that no longer match decisions
- **B1. Whisper model select offers tiny/small/medium** (P:575). Decision: small.en for everyone; bigger models did not help (N:229-234). Remove the control; "Redo once on fail" (P:575) is also unsupported (QC cannot judge robotic words, N:185). Keep "flag".
- **B2. Subtitle options are Format + max chars only** (P:575). Required: named saved presets (N:93; store has presets S:278-303), 42 chars/2 lines/20 cps defaults (N:93), start shift default **0**, range **0-0.3** (N:171, S:22), separate end shift (N:127). Preview slider belongs in the Subtitles settings, with the preview.html highlight that the user confirmed by ear (N:244).
- **B3. Stale copy:** "How word timing is produced is not decided yet" (P:576); "Measured on your T4" (P:398); estimate table is a T4 table (P:322). GPU may be L4 (N:179, 1.12-1.20x vs ~2x on T4, N:184). Wording should say "on this GPU (L4)" and read the engine's calibrated factor (N:99, N:125).
- **B4. Chunk size is invisible and conflicts with the splitter.** Wizard asks "suggest cuts for blocks over 80/120/160 words" (P:559) but the engine cuts at 380 chars inside a paragraph (S:27, N:182). Users will think a paragraph is the generation unit. Explain once: "paragraphs are for editing and redo; the voice engine cuts at ~380 characters inside them". A long paragraph also makes Redo and pause granularity coarse (82 s paragraph worked, N:217).
- **B5. Steps do not stale audio.** Fingerprint covers text, voice sig, cfg, chunk size (J:162-169), not steps or pause. The steps slider (P:399) must say "applies to new audio only"; otherwise users think old paragraphs improved.
- **B6. Pronunciations are project-only** with example respellings (P:372-374). Engine has shared list + per-video overrides + "/ipa/" entries (N:100, N:121). Auto-lookup stays OFF by default, optional "suggest" (N:129). The "Add to pronunciations" link (P:386) is not wired and a soft Whisper note ("Fergana") should not suggest an error (soft vs hard, N:231).
- **B7. Takes tab still present** with placeholder data (P:330, P:364-367), though skipped for v1 (N:123). Remove; replace with Redo + one-step "restore previous take" (see C4).

### C. Hidden UX problems
- **C1. Check = green = good is a false promise.** Pace/pitch QC flagged nothing in a run where the user heard ~5 robotic words (N:185); ASR misses rare names (N:207). A fully green rail will read as "approved". Add a human state per paragraph ("Listened" mark) and call the check segment "Heard back", not "Check".
- **C2. Ambiguous states.** Rail uses grey for both "waiting in line" and "not started" (P:380-384); "off" is a 1 px dashed line (P:132). Engine run states are idle/running/paused/done/halted (J:36) but UI has no `halted` view in code (grep: no failure/reconnect rendering in src.html; the error screen exists only as M:s_err.png). Needs: text + icon per state, not color alone.
- **C3. Error recovery.** Mockup has Retry/Skip (M:s_err.png) but engine has no Skip; the nearest is `set_flag(i,"audio",False)` (J:78). "Nothing else was lost" is only true because saves are per paragraph (J:228, J:133-138). Error text must be translated from `"{type}: {msg}"` (J:250) and offer "Copy details".
- **C4. Destructive actions with no undo.** `redo()` wipes the audio record and bumps the seed (J:178-196); editing text silently re-queues and discards audio (J:171-188). Stop-now discards the running paragraph (disclosed, P:354). Propose: keep the previous take file until the new one finishes; text edits to a finished paragraph show "Audio will be regenerated (~40 s)" before leaving the field.
- **C5. Long waits have no design.** Model load 103 s + warm-up 31 s once per session (N:125) are absent from estimates ("≈ 6 min", P:401) and from the Start button. First Start after a reset needs a "Loading voice model, about 2 min" phase with a step list, not a spinner. Pause waits for the paragraph end (J:230-237), up to minutes for long ones: show "will pause in ~40 s".
- **C6. Reconnect after Colab disconnect.** Resume banner is a static example (P:524); no disconnected/reconnecting page state, no "reload and your work is on Drive" text. Browser state (P:319) would vanish on reload; server must own state (reload mid-job kept progress locally, N:238). "Resume from 4" mislabels: start() also re-runs unfinished check/subs for earlier paragraphs (J:51-60, J:205-217). Label "Continue: 3 of 5 saved".
- **C7. Colab units and limits invisible.** Balance must stay > 0, T4 ~1.87/h, L4 ~2.33/h, session cap 12 h, public share link expires/avoid (N:44, N:179, N:89, N:154, N:168). A user who forgets the tab open burns units (N:242: resources panel, disconnect when idle). Add a small "Session" panel: GPU, units/h, "Disconnect when done" and a finished-run hint. Note: units balance may not be readable from inside Colab: **unverified**.
- **C9. Drive layout vs. picker.** Chosen layout is VoxCPM_Studio/channels/<Channel>/<EPxx_Title> (N:121); wizard shows "Drive / History / EP01…" and offers three paused channels (P:534, P:548, N:4). A free Drive picker (P:529, M:s_project.png) lets users store projects where voices/presets/restore do not look. Show the real path read-only.
- **C10. JSON import/export is two dead buttons** (P:375). Engine validates hostile files and exports portable-by-default (S:93-160). UI needs: file choose, plain-language rejection (messages exist), preview "5 paragraphs, voice 'narrator_v2' not found on this Drive", choice replace/new video, and a voice remap.
- **C12. Wizard cost.** Six steps for a single known channel; channel step lists channels with no use (P:547-549). Estimate on step 3 uses "134 wpm placeholder" because voice comes after script (P:564, order P:535). Wizard state persists across openings (WZ is never reset except step, P:541), so a second new video starts with the demo script.

## 3. Revised wizard and screen list (small enough to mock)

**Screens (5, was 5 with Takes):** Script · Voices · Activity · Project · Settings-in-Project (subtitle presets, pronunciations, reduce motion). Takes removed. Voices is global (a library), not per-video.

**First run (no voice):** the app opens to *Add your voice*, not to the empty script.

**Voice import/creation flow (3 steps, reused in the video wizard):**
1. *Clip*: choose file, or "Import an existing voice" (reads ref.wav + meta.json; old folder untouched, N:195). Clip check shows verdicts with play.
2. *Words in the clip*: side-by-side editable text, prefilled from meta.json transcript or a Whisper suggestion (Whisper needs the model; if not loaded say "about 2 min"). Button "I checked it against the audio" = confirm. Numbers shown as the user would write them; spoken form is handled by the adapter (N:176).
3. *Consent*: typed note required, no default; confirm voice. Offer "use clip only (may drift)" as an explicit, warned choice (V:86-88).

**New video wizard, 5 steps:**
1. *Video*: channel (remembered; add-channel link), number, title, read-only Drive path.
2. *Voice*: only voices ready for use; others listed with the reason and a "Fix" button (open step 2 or 3 of the voice flow).
3. *Script*: paste, split suggestions, real estimate using the voice pace and "on this GPU" factor; plain note about 380-char engine chunks.
4. *Tasks*: audio (required), heard-back check (no model choice), subtitles (preset dropdown + shift 0-0.3 + preview link), export (what it writes). Pronunciations: shared list link, "suggest names" optional OFF.
5. *Review and start*: includes "first run needs ~2 min to load the model", units/h estimate, Start now toggle.

**Script screen additions:** per-paragraph *Listened* mark; Redo with "restore previous take"; state words not colors; failure banner with Retry / Skip-for-now / Copy details; **Session strip** under the top bar (GPU, "loading model", "connected", "disconnected, your files are on Drive", units).

## 4. Five decisions for the user (recommendation first)

1. **One clip per voice or several?** Recommend one clip + one transcript per voice (a second clip = a second voice). Why: engine stores one (V:37-41), consistency was measured only with one fixed prompt (N:182). Objection: you asked for several samples per voice (N:37); this drops that. Alternative: allow several clips but one "active", needs engine change.
2. **Keep the previous take on Redo (single undo slot)?** Recommend yes, replacing the Takes tab. Why: redo currently destroys audio (J:178-196) and QC cannot tell a better take (N:185). Objection: adds files to Drive sync and a small engine change; compare UI is not coming back.
3. **Human "Listened" mark per paragraph, and rename Check to "Heard back"?** Recommend yes. Why: the only reliable robotic-word detector so far was the user's ear (N:181, N:185). Objection: more clicks per paragraph; make it optional with a "mark all listened" action.
4. **Voice before Script in the wizard, channel merged with name (5 steps)?** Recommend yes. Why: the estimate and pace need the voice; the one active channel should be remembered (N:4). Objection: the video wizard may want script first for a different reason (scenes), so this order may need to change there.
5. **Fixed Drive layout, no free folder picker?** Recommend fixed layout, shown read-only, root changeable in Settings. Why: voices, presets, restore and the video side all assume it (N:121, S:259). Objection: you asked to choose new/existing folders (N:37); fixed layout reduces that to Settings.

## 5. Design rules to carry to the video side

**Tokens (P:5-15):** warm graphite surfaces, one `--clay` accent, `--ok/--warn/--bad` only for state, faint text at 5.6:1, serif content / sans UI / mono tabular numbers, radii 6-12, hairline borders, two easings. Dark only (N:56).
**States:** every state = text + shape + color (never color alone): waiting, running (animated), done, needs-attention (amber), failed (red, with action), off (dashed), disconnected. A state is always named in words in the panel and in the accessible name. Estimates always show "≈" and their basis; calibrated numbers say so.
**Motion:** 180-450 ms, ease-out for movement, spring only for small press/toggle feedback; progress eases toward the polled value; everything off with reduce-motion (P:224-225); no looping animation except true running work.
**Interaction rules:** one primary button per view; destructive buttons say what is discarded; nothing runs before an explicit Start; each control = one server verb with one object argument; the server owns state, the page renders `snapshot()`; polling 1 s; "late-binding" switches stay.

**Reusable prototype components (keyboard + ARIA done, N:88):** Switch P:251, Check P:255, radio group P:259, Seg P:262, Slider P:269, Select P:283, Help P:303, PlayBtn P:308, tabs P:331-336, rail item P:381, waveform dock P:405-441, banner/tag/table styles, wizard shell + focus trap P:195-208/543, stop popover P:496-499, `say()` P:452. Not reusable as is: Takes table, mini-player canvases (P:510-517), hard-coded wizard steps.

## 6. Objections to my own critique
- Much of this is my reading of a simulated prototype; the engine may already answer some items (e.g., failure text, session strip) in code not read (adapters, align, estimate, check were not opened).
- "Remove model choice" overrides a stated user wish for a model option only if the user wants one; the benchmark was n=1 narrator (N:234).
- Fixed Drive layout and one-clip-per-voice remove flexibility the user asked for earlier.

## 7. Open questions
1. Can the app read the Colab unit balance or GPU name from inside the runtime? (not checked)
2. After a Colab reset, does the user prefer auto-resume on reconnect or an explicit Continue (I recommend explicit)?
3. What should happen to a hard difference: block export or just flag? (engine only flags, N:113)
