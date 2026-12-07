# Track ideas: features, QoL and automation per finished page (2026-12-07)
Checked: origin/main `a0fe532` (merged pages: Home + Video home, Script, Voice, Voices, Look, Scenes 8.1+8.2, Prompt builder). Unmerged branches (v3-10-card etc.) not read.
Read-only. Proposals only: nothing is built until the user approves. Labels: VERIFIED = seen in code at the cited line; UNVERIFIED = reasoning only.
Not repeated here: the ~150 items already in `notes/suggestions/*.md` and `notes/ui_ideas.md`. Where an idea extends one of them, it says so. Nothing below uses search (on hold), an API key (AI = copy/paste only), auto-assigned looks, or Drive deletes (all ruled out by the user).

## TOP 10 (best value per cost first)
| # | Idea | Page | Cost | Risk |
|---|---|---|---|---|
| 1 | Show the Whisper check result on the Voice page: "Heard differently" filter + the differing words | Voice | S | low |
| 2 | COMBO: from a Whisper difference, "Fix how this word is read" -> adds a pronunciation -> remakes only the clips that use the word | Voice | M | med |
| 3 | Sources box on the Script page (the data field already exists and feeds the description) + fix pasted `sources` being dropped | Script | S | low |
| 4 | COMBO "Start process and make all clips" (Voice opens with the queue already running) | Script -> Voice | S | med (GPU time) |
| 5 | Seconds-on-screen per beat + "long still" warning in Scenes | Scenes | M | low |
| 6 | COMBO "assembly line" in Scenes: paste image -> next missing beat -> its prompt copied, one key | Scenes | S | low |
| 7 | "Make a Short from this video": pick paragraphs, live 3:00 total, reuse voice/look (+ clips if safe) | Home / Video home | M | med |
| 8 | Recurring subjects list (people/buildings described once, added to every prompt that names them) | Prompt builder / Look | M | med |
| 9 | Palette from a reference picture (in-browser colour pick) + "describe this picture as a look" AI instructions | Look | S | low |
| 10 | "First 30 seconds" line in the Script editor (hook check) | Script | S | low |

## Findings met while checking (gaps, ranked)
| id | sev | proof | evidence / failure scenario | fix | cost |
|---|---|---|---|---|---|
| F1 | medium | `studio/jobs.py:422-428` stores `check_result` (Whisper vs script, hard differences); `grep check_result` finds it only in jobs.py, session.py:992 (old info card), store.py; not in `voice_api.py` or `static/voice_page.js` (VERIFIED) | The v3 Voice page never shows that Whisper heard a word differently. A misread name ("Agrippa" -> "a grip a") passes unless the user listens to every clip. Filters are only All / No audio / Stale / To hear (`voice_page.js:122`). | Idea 1 | S |
| F2 | low | `static/script_step.js:273` accepts `sources` (and `look`) as known keys; `jsonFill` (`:274-281`) returns only text, title, channel, number, aspect, voice (VERIFIED) | A user pastes a script JSON from a chat AI with a `sources` list: no error, the sources are silently dropped. The error text on `:273` also omits `look`/`sources` from the "Known" list. | Keep sources (idea 3) or reject the key with a message | S |
| F3 | low | `spec.py:90` script `sources` "Strongly recommended: wrong dates and names are the main brand risk", used by the description (`session.py:258`, `:970`); not in `schemas/script.json`, no v3 page reads it (grep, VERIFIED) | Only the global Paste JSON can set sources, so most videos will ship with an empty Sources block. | Idea 3 | S |

## Ideas per page (numbered; cost S/M/L; risk)
### Home / Video home
1. **Make a Short from this video** (Video home + row menu). Tick paragraphs, see the running total against the 3:00 limit (`session.py:21`, YouTube Help 15424877 per that comment), creates a 9:16 video with that text, voice and look via `storage.duplicate_blank` (`storage.py:949`, copies text, voice, settings, pronunciations). Reusing the already-made WAVs would save GPU time, but only if the engine fingerprint stays valid after a copy (UNVERIFIED; check before promising). Cost M (S without clip reuse). Risk med: a copied clip that is wrongly treated as fresh. Extends: home suggestion 1 (duplicate).
2. **"Ready to publish" lane** on Home: videos whose built steps are all done float to a separate short group with the remaining manual items (Review/Package once built). Cost S. Risk low. Partly overlaps "Needs work first" sort; only worth it once Package exists.

### Script
3. **Sources box** (see F2, F3): a list under the title fields, one URL/citation per line, saved in the existing script `sources` field, with a count chip ("0 sources" hatched as a warning, never a block). Cost S. Risk low.
4. **First 30 seconds line**: a thin marker in the editor mirror where the estimated narration passes 0:30 (the per-paragraph seconds estimate already exists). Helps the hook. Cost S. Risk low (estimate only; label it "about").
5. **Add pronunciation from a selection**: select a word in the editor -> "How should this be read?" -> writes to the video's `pronunciations` (schema `schemas/voice.json:110`; today editable only in the Inspector). Cost S-M. Risk low before audio exists; after audio it makes clips stale (say so in the dialog).
6. **COMBO Start process and make all clips** (Script settings switch, default off): after create, the Voice step opens with "Make all" already queued, so the ~2 min model load runs while the user checks the first paragraphs. Cost S (calls the existing make-all path). Risk med: GPU time spent on a script that still changes; mitigated by the switch and the existing Stop queue.

### Voice
7. **Show the Whisper result** (F1): filter chip "Heard differently (n)", and on the selected paragraph a line "Whisper heard: ... " with the differing words marked. Listen-through gets "only the flagged ones". Cost S (data exists; add to `voice_api` state + one filter). Risk low.
8. **COMBO fix a misread word**: from a flagged word, "Fix how this is read" -> pronunciation dialog (idea 5) -> marks stale and offers "Remake the n clips that contain this word". Cost M. Risk med (touches stale logic; voice_api.py:187 already detects pronunciation-caused resets).
9. **Auto-retry flagged clips (opt-in, max 1 extra take)**: when Whisper flags hard differences, queue one more take with a new seed and keep both (takes exist, max 3). Cost S-M. Risk med: GPU time, and Whisper can be wrong on names; never replaces the current take by itself.

### Voices
10. **Trim the sample in the New voice drawer**: drag start/end on the real waveform, so a 45 s or silence-padded WAV becomes a 5-30 s clip instead of a warning (`clipcheck.py:27-30` only warns). Cost M. Risk med: the confirmed transcript must be re-confirmed after a trim (VoxCPM needs the words of the exact clip; Whisper guess can refill it).
11. **Test with the hardest paragraph of the open video**: the test sentence menu offers the paragraph with the most numbers/names. Cost S. Risk low. Extends voices suggestion 10 (presets).

### Look
12. **Palette from a reference picture**: drop or paste an image in the Look page, the browser reads it on a canvas and proposes 5 colours as hex chips (no server, no library; grep shows no canvas code in `look_page.js` today). User confirms. Cost S. Risk low (image stays in the browser).
13. **"Describe this picture as a look" instructions**: a second Copy-instructions text that asks the chat AI to turn an attached reference picture into look JSON; the answer goes in the existing paste-in. Cost S. Risk low (fits the copy/paste-only rule).

### Scenes
14. **Seconds on screen per beat** in the beat list and centre, from the narration timing (engine `paragraph_spans` + the beat's phrase anchors, `timeline.py:117 resolve`), with a soft "12 s on one still: add a second picture or a clip" note (ui_ideas M2 raised this risk; nothing shows it: no duration field in `scenes_api.py`, VERIFIED by grep). Only after audio exists. Cost M. Risk low (display only).
15. **COMBO assembly line**: with a switch on, Ctrl V on a beat saves the picture, moves to the next beat that needs media and copies that beat's prompt in the same key press (clipboard write is allowed inside a user gesture; in the Colab iframe UNVERIFIED, falls back to the Copy button). Extends scenes suggestions 1/9 (advance after upload) with the auto-copy. Cost S. Risk low.
16. **Video AI clip counter**: "Flow clips: 2 of 5" next to the Video AI tab (user plan: 3-5 Flow clips per video, HANDOFF_MAIN.md section 2). Data: media `ORIGINS` has `ai_flow`, `KINDS` has `video` (`media.py:27-28`). Target number editable in the `scenes` Inspector section. Cost S. Risk low.
17. **Storyboard view**: one screen grid of all beats (thumbnail, 1-line text, seconds from idea 14) to judge look consistency and pacing at a glance; click opens the beat. Cost M. Risk low (R1 scroll rules; reuse list thumbnails).

### Prompt builder
18. **Recurring subjects**: a per-video list "Name -> how it looks" (e.g. "the Pantheon dome: unpainted concrete coffers, oculus"). The builder adds the description to every beat prompt whose text names it, so the image AI draws the same thing each time. Cost M (store in `look.json` or `scenes_ui.json`, `looks.build` hook, warning on prompt length). Risk med: longer prompts; needs real-tool trials (look suggestion 6).
19. **Shot variety line in the brief**: the task brief asks the chat AI to vary wide / medium / close-up across neighbouring beats and gives it the previous and next beat text as context (no neighbour context exists in `prompts_api.py`, grep). Cost S. Risk low (brief wording only).

## Combos that remove steps (summary)
- Script -> Voice: idea 6 (create + queue all clips in one click).
- Voice: ideas 7 + 8 (find misread words without listening to everything, fix once, remake only affected clips).
- Look: ideas 12 + 13 (reference picture -> palette + look JSON without typing).
- Scenes: idea 15 (paste + next + copy in one key), idea 14 + 17 (pacing check without rendering).
- Home: idea 1 (Short without re-pasting the script or re-choosing voice/look).

## Existing suggestions I would rank highest (not repeated, only ranked)
home #6 (Continue to first item needing attention, spec COMBO), voice #12 (why stale), voice #5 (A/B takes), scenes #6 (low-res warning at drop), scenes #13 + library_settings #3 (structured credit, Package needs it), prompts #7 (prompt trial log), inspector #3 / storage #1 (sync Inspector history, 1 line).

## Questions for the user (not findings)
- Q1 Idea 1: should a Short reuse the long video's clips (saves GPU, needs a fingerprint check) or always make new audio?
- Q2 Idea 6/9: is spending GPU time automatically acceptable when a switch turns it on, or must every generation stay a manual click?
- Q3 Idea 18: store recurring subjects per video or per channel (a series reuses the same buildings/people)?
