# UX/UI review (track ux), 2026-12-07

Checked: origin/main **a0fe532**. Read-only. Sources: `studio-app/design_shots/` (v3-04..v3-09, v3-18, v3-19, 1100/1440) vs `design/ia_v3/png/` mockups, plus the code behind each observation.

**Limits (read first)**
- Screenshots were taken by each build session at its own commit (e.g. v3-05 at 8cbf51c, v3-08 at 508b537). Later merges may have changed a page. Every finding below was re-checked in the code on a0fe532; where only a screenshot supports it, it says UNVERIFIED.
- I could not take fresh screenshots: gradio is not installed here and project rule 9 forbids heavy installs.
- docs.python.org is blocked by this environment's proxy (HTTP 403), so UX-06's `shutil.disk_usage` semantics are not checked against the official docs.
- Not reviewed: GIF, card/diagram editors (v3-10 unmerged), Subtitles/Review/Render/Package (not built).

## TOP 10

| id | sev | finding | cost |
|---|---|---|---|
| UX-01 | high | Toasts stack bottom-left on top of the content and its controls | S |
| UX-02 | medium | Script start form says the Look step is "not built" and disables Starting look and "Propose 3 looks", but Look shipped in session 7 | S |
| UX-03 | medium | Wording from the build process shows in the app: "built in a later session", "One primary action:" | S |
| UX-04 | medium | Header Advanced (Alt+.) is disabled on Look with an out-of-date reason, but a Look inspector exists | S |
| UX-05 | medium | A disabled footer Next looks almost the same as the enabled Back beside it | S |
| UX-06 | medium | The disk bar uses used/total, so the bar, "used" and "free" figures don't agree | S |
| UX-07 | medium | Prompt builder footer always says "Done" and labels a "Missing" line "(optional)" | S |
| UX-08 | medium | At 1100 px, Scenes cuts the beat text in the main heading to 3 lines | S |
| UX-09 | medium | At 1100 px, the Voice paragraph list shows about 2 words per paragraph | S |
| UX-10 | medium | Prompt builder footer has two "back" buttons going to different steps | S |

## Full ranked list

**UX-01 · high · Toasts cover content and controls** (cost S)
- Proof (VERIFIED): `studio/static/vs/ui.css:226` (`.vs-toasts{position:fixed;left:20px;bottom:20px;width:340px}`), `studio/static/frame.css:157` (raised above the footer), `studio/static/shell.js:194` (up to 4 at once), `shell.js:462-465` (a "<step> is done" toast with its own Continue button).
- Evidence: `design_shots/v3-07/07_proposals_1440.png`: three toasts hide the whole proposals list and the form's Palette/Lighting labels, and the "Clear all" button sits on top of "New look". Also `v3-07/02_chosen_1440.png` (the "Look is done" toast covers the Avoid field), `v3-09/41_builder_full_1440.png` (covers the table's last row), `v3-08/08_offline_1440.png`.
- Failure scenario: the user pastes AI proposals, gets 3 toasts, and can't see or click the proposals they just added for about 5 seconds, or longer while hovering.
- Fix: move the stack over the right column (bottom-right, which is the inspector or side panel) or shift it right of the left rail. Cap visible toasts at 2. Show success messages that are already written inline ("3 looks added to the proposals.") only inline, with no toast.

**UX-02 · medium · Script start form treats Look as unbuilt** (cost S)
- Proof (VERIFIED): `studio/static/script_step.js:83-84` ("Starting look: Not built yet", disabled "Propose 3 looks", "It is built in a later session."), `script_step.js:453` (always disables the select). The Look step merged 2026-12-06 (`notes/ORCHESTRATION_V3.md`, "v3-07 Look ... merged").
- Evidence: `v3-04/blank_1440.png`, `v3-04/open_video_1440.png`.
- Failure scenario: a new user believes looks don't exist yet, and there's a dead control on the first screen.
- Fix: either wire the select to the saved looks (sets `project.look` at create) or remove the row. Which one is a user decision, so it's listed under Questions.

**UX-03 · medium · Build-process wording in the UI** (cost S)
- Proof (VERIFIED):
  - `studio/static/voices_page.js:47` "One primary action: New voice opens a chooser…" (a design note shown as body text; it is also in the mockup V3_13a)
  - `library.js:4` "Cards arrive with the Card editor session"
  - `library.js:83` "The GIF studio arrives in a later session"
  - `inspector.js:549` "Look settings arrive with the Look session" (Look is built)
  - `scenes_page.js:12` "Built in the next session"
  - `shell.js:129`, `shell.js:274`, `shell.js:366`
  - `steps.py:78`, `steps.py:142`, `steps.py:144`
- Failure scenario: "session" means nothing to the user, and some of these lines are now false.
- Fix: one string table. Unbuilt features say "Coming later" (or hide), and the leaked design notes go.

**UX-04 · medium · Advanced (Alt+.) disabled on Look** (cost S)
- Proof (VERIFIED): `studio/static/inspector.js:548` (`SECTION_OF_STEP` has no `look`), `inspector.js:549` (reason "arrive with the Look session"). The Look section does exist: `look_page.js:331` opens `Studio.openInspector('look')`.
- Evidence: `v3-07/02_chosen_1440.png` (header Advanced is greyed out).
- Fix: add `look: 'look'` to `SECTION_OF_STEP`.

**UX-05 · medium · Disabled footer Next looks enabled** (cost S)
- Proof (VERIFIED): `studio/static/frame.css:92` (a disabled footer button gets `opacity:1`, a faint fill and the line2 border, the same look as the secondary Back).
- Evidence: `v3-05/voice_idle_1440.png`, `v3-08/10_ready_3_1440.png`: "Next: Look" / "Next: Subtitles" look clickable. Only the separate lock line explains.
- Fix: make the disabled Next clearly inert (dashed border or a lock glyph inside the button, muted label). Keep R18 contrast ≥3:1 on the label.

**UX-06 · medium · Disk bar and numbers disagree** (cost S)
- Proof (VERIFIED): `studio/storage_api.py:108-109` passes `used`, `total` and `free` from `shutil.disk_usage`. `studio/static/storage.js:178` draws the bar as `used/total` and prints all three.
- Evidence: `v3-19/settings-storage-1440.png`: "10.79 GB of 251.97 GB used · 57.96 GB free". The bar shows about 4 % full, but only about 23 % is free.
- UNVERIFIED: that Colab shows the same gap. The official Python docs were not reachable here.
- Failure scenario: the runtime disk fills during render while the bar still looks almost empty.
- Fix: bar = `(total-free)/total`, text "X GB free of Y", and warn below a threshold.

**UX-07 · medium · Prompt builder footer lies** (cost S)
- Proof (VERIFIED): `studio/static/prompts_page.js:289-290`: lead is hard-coded `'Done'`, text is "Look: <name>", and line 2 is "**Missing** N beats without a prompt not yet copied (optional)". That breaks the shell's own rule that optional items never appear under Missing (`shell.js:385` comment).
- Evidence: `v3-09/41_builder_full_1440.png` shows "Done · Look: Marble daylight" while Scenes is 0/8.
- Fix: lead = prompts state ("4 of 8 beats have a prompt"), use "Optional" instead of "Missing", and reword the line.

**UX-08 · medium · Scenes heading cuts the beat text** (cost S)
- Proof (VERIFIED): `studio/static/scenes_page.css:36` (`.scn-h1` with `-webkit-line-clamp:3`). The full text is only in the `title` tooltip (`scenes_page.js:164`).
- Evidence: `v3-08/10_ready_3_1100.png`: "…where does the water come…".
- Failure scenario: the user picks a picture without seeing the whole sentence it must match.
- Fix: a smaller font from 3 lines up, or click to expand. Don't truncate the text the page is about.

**UX-09 · medium · Voice paragraph list unreadable at 1100** (cost S)
- Proof (VERIFIED): `studio/static/voice_page.css:2` (rail `clamp(256px,20vw,320px)`), `voice_page.css:16` (the chip column is `auto`), `voice_page.css:20` (2-line clamp).
- Evidence: `v3-05/voice_idle_1100.png`: "Introduction . Every cit…", "Gradients and…". The chip words take about half the row.
- Fix: below 1280, show icon-only chips with a tooltip and aria-label (R9 still met), which gives the text the width.

**UX-10 · medium · Two "back" buttons on Prompt builder** (cost S)
- Proof (VERIFIED): `studio/static/shell.js:391` (the sub page sets Next = "Back to Scenes"), `shell.js:398-399` (Back still targets the previous step, Look).
- Evidence: `v3-09/41_builder_full_1440.png`: "Back" next to "Back to Scenes". The mockup V3_16 has only "Back to Scenes".
- Fix: hide the step Back on sub pages.

**UX-11 · low · Look shows two names for one look** (cost S)
- Evidence (screenshot; code path UNVERIFIED): `v3-07/07_proposals_1440.png`. The H1 says "Look: Roman fresco", but the saved-looks card says "Marble daylight · Chosen" and the footer says "Look chosen: Marble daylight". The per-video edit renamed the look but the "chosen" labels didn't follow.
- Fix: when the video differs from its saved look, show "Marble daylight (edited for this video)" in the card and footer, and keep the H1 as the edited name with a "differs in 7 fields" chip next to it.

**UX-12 · low · Step-done toast repeats the footer Next** (cost S)
- Proof (VERIFIED): `shell.js:462-465`.
- Evidence: `v3-07/02_chosen_1440.png` has three "continue to Scenes" calls to action at once (the toast button, footer "Next Continue to Scenes.", and the primary Next).
- Fix: drop the toast and pulse the Next button once (respecting R7).

**UX-13 · low · Library "Used in 0" vs "Use in…"** (cost S)
- Proof (VERIFIED): `studio/static/library.js:48-49`: a bordered chip that looks like a button, then a button with almost the same words.
- Evidence: `v3-18/library_1440.png`.
- Fix: make it plain text "Not used" / "In 2 videos", and make the button "Add to a beat…".

**UX-14 · low · Scenes: many greyed controls at once** (cost M)
- Evidence: `v3-08/10_ready_3_1440.png` and `08_offline_1440.png`. About 9 disabled buttons per beat: search ×3, Variants, Beat settings, Use as this beat's prompt, and more. Some may be enabled on current main (Prompt builder was session 9), so this is UNVERIFIED for a0fe532.
- Each has a reason tip (`scenes_page.js`, R18 met). The problem is visual noise.
- Fix: collapse the on-hold search controls into one "Archive search: on hold" line instead of three disabled buttons.

**UX-15 · low · Each page has its own input and heading sizes** (cost S)
- Proof (VERIFIED):
  - inputs: `look_page.css:31` `.lp-in` 36px, `scenes_page.css:58` `.scn-in` 34px, `prompts_page.css:32` `.pb-in2` 32px
  - H1: `look_page.css:26` clamp(26,2.2vw,34), `scenes_page.css:36` clamp(22,1.9vw,30), `prompts_page.css:7` clamp(26,2.3vw,36)
- Fix: kit tokens `--vs-h1` and `.vs-field__ctl` heights. This is house rule R8 territory.

**UX-16 · low · Inspector inputs: no 2 px focus ring** (cost S)
- Proof (VERIFIED): `studio/static/inspector.css:69` `.fin:focus{outline:none;border-color:rgba(208,138,92,.6)}` against R12 (2 px visible focus ring, `design/ia_v3/RULES.md` R12).
- Fix: add `.fin:focus-visible{outline:var(--vs-focus);outline-offset:1px}`.

**UX-17 · low · Mixed label styles in one panel** (cost S)
- Proof (VERIFIED): `studio/static/script_step.js:79`: "Number" uses `vs-cap` (all caps) next to plain "Channel", "Narrator voice" and "Starting look".
- Evidence: `v3-04/blank_1440.png`.
- Fix: one label style for form fields.

**UX-18 · low · Hidden-instructions block moves around** (cost S)
- Evidence (screenshots): it is the first item on Look (`v3-07/02_chosen`) and Prompt builder (`v3-09/41`), but the last item on Scenes (`v3-08/10_ready_3`).
- Fix: same position everywhere (top, as in the mockups).

**UX-19 · low · Scenes rows are icon-only while Voice rows use word chips** (cost S)
- Proof (VERIFIED): `scenes_page.js:103` (state only in aria-label) vs Voice chips with words.
- Evidence: `v3-08/10_ready_3_1440.png`.
- R9 is met for screen readers, but sighted users must learn the glyphs.
- Fix: tooltip on the glyph, or a short word on hover or focus.

**UX-20 · low · Look palette chips show raw hex only** (cost S)
- Evidence: `v3-07/02_chosen_1440.png` (#ece3cc…). The prompt already has names ("ivory #ece3cc") and mockup V3_21 shows names.
- Fix: show the name and put the hex in a tooltip.

**UX-21 · low · Mixed date formats** (cost S)
- Evidence: `v3-06/voices_list_1440.png` "Confirmed 2026-12-07" vs "Imported 28 Nov" style in the mockups and the Home rows "Today 02:37".
- Fix: one date helper.

**UX-22 · low · Script blank footer mixed message** (cost S)
- Evidence: `v3-04/blank_1440.png` shows "Ready · Nothing is created yet" next to the lock line "Paste a script first".
- Fix: lead "Not started" until the text is non-empty.

Already known and not repeated here (`notes/ORCHESTRATION_V3.md`): Voice queue shows 0:00 under the fake engine; Look subtitle and Scenes Source select truncate at 1100; header labels collapse below 1400 (accepted by the user).

## Questions for the user (not findings)
- Q1 (UX-02): Should "Starting look" on the Script start form pick a saved look at create time (one less step for repeat videos), or should the row be removed so Look is only chosen on the Look step?
- Q2 (UX-14): For features on hold (archive search, GIF), do you want disabled buttons with a reason (the current rule R18), or hide them until built?

## Ideas (proposals only, nothing built)
| # | idea | cost | risk |
|---|---|---|---|
| I1 | Starting look on Script start = last used look by default (repeat channel videos skip the Look step) | S | low; needs Q1 |
| I2 | Scenes: edit beat text inline (Edit beat text now jumps to Script and leaves the page) | M | medium; re-split and stale prompt rules |
| I3 | Toasts: success toasts off by default (an inline status line already exists), errors keep toasts | S | low |
| I4 | Voice + Scenes: "Next that needs attention" (N / J) as a footer button too, not only a key | S | low |
| I5 | Prompt builder: "Copy all missing, then open the paste box" in one action | S | low |
| I6 | Storage: warn when runtime free disk < 5 GB before Render starts | S | low |
| I7 | Library row: drag a row onto a Scenes beat (Library is global; needs the open video) | M | medium |
| I8 | Look: "Apply to next video too" tick when editing per-video fields (saves the re-edit) | S | low |
| I9 | Home: show the open video's next action in the header chip ("Scenes: 3 need media") so Home isn't needed to resume | S | low |
| I10 | A kit sweep for UX-15 and UX-16 (one input height, one H1 scale, focus rings) as a polish session | M | low; touches many CSS files |
