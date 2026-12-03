# User feedback after the first real Colab run of Script page + QoL (2026-12-03) — AUTHORITATIVE, do not lose
Run: Demo 2 (Pantheon script, 12 paragraphs); voices generated fine and sound good; Drive files all correct.
## Process / architecture (biggest point)
- Tabs are mixed up. Voices/Subtitles tabs are global tools (voice library/audio upload, subtitle styles), Preview/Package are per-video. User wants: **paste script -> click "Start process" -> guided per-video wizard**: generate voices 1-by-1 or all at once -> check them -> "what is next" -> **Next step button** -> next page ... each step has its own selectors (audio step: choose an existing voice or make a new one, etc.).
- **Two tab rows**: top row (red box 1) = main/global tabs (current main tabs go here); second row below (red box 2) = per-video STEP tabs with check marks and progress shown as you go. Rename first tab "Script" -> "Video" (we make the main video there). Rename "Visuals" to something better. Steps in the user's words: audio -> upload images/GIF/videos -> animations (made by Claude) -> subtitles (saved or new) -> a list/row/column for review -> final -> done.
- Home page already shows next steps, but they want to see them as they go (step row). Suggestions/next-step hints must belong to the OPENED video only, never another.
- Top-bar video switching: dropdown+Open is bad. Wanted: Back step, Home buttons, better switcher; switching videos keeps the same page type (on Home -> new video's Home; in the Scenes/editing page -> same page of the new video); default = video home. A "+" button in the top bar to make a new video/short directly. BUG: Home -> "New video" opened Demo 2 (the video left half done) instead of a blank new video.
## Bugs reported
1. Page scrolls as a whole because left/right sidebars are too long -> only the overflowing section (rail, panel, main) should scroll, not the page, WITHOUT making small elements (like a single title) scroll.
2. Play button: hover turns white on a white background -> fix colours.
3. Audio play/generation animations are too simple: want immersive, beautiful, smooth/clean animations; good click/hover animations everywhere.
4. First "Make audio" click: button went blank and an Error toast "Could not parse server response: SyntaxError: JSON.parse: unexpected character at line 2 column 1" appeared; later the button showed "Making..." and the audio was made fine. 2nd paragraph started instantly (first call = model load). Find out what the error was and fix.
5. Same error toast kept appearing for no reason when the server had stopped (10-15 min after idle/GPU terminated; app looked alive though Colab was gone). Also "Connection lost" appeared after internet disconnected. Need a real connection manager: single clear state (reconnecting / server stopped, what to do), stop polling when dead.
6. Visuals cards: prompt area cramped; upload zone shifted left; Adjust / "Use a title card..." chevron spins around its tip like a clock hand -> must rotate 90 deg around its own centre; the "n of N beats have your media" bar is a plain bar -> make it a nicely animated progress.
7. On-screen tag dropdown is the default Gradio/browser one -> custom + an (i) explanation.
8. Prompts to copy are bad: the image/video AI knows nothing about our app. Prompts must carry: the video's chosen style/look/design, and HIDDEN AI instructions copied with each prompt (not shown in the app). Also a place to paste prompts/JSON produced by Claude. Per-video look chosen first and injected.
9. Cards (title card, diagram): open full-screen editors, fully custom, or paste JSON from another AI, still editable, savable as style/design presets for later. Same for diagrams; each with its own tab/functions.
10. GIF making: option to make a whole GIF (details to clarify; research it).
11. Notebook: the big-screen cell does not work; ONLY share=True works -> from now on share=True is the way. The LOGIN PAGE (Gradio auth page) is too plain/at the top: make it really good, animated, immersive, with props.
12. Video selection by dropdown+Open works but the Open button looks bad.
## Decisions by the user (process)
- Start NEW sessions for each major task, with all results saved (repo notes) so tokens stay low.
- User asks for deep thinking, critique/orchestration against my own decisions, questions via AskUserQuestion, no slop.
- "Now that all voices are generated, what is next?" -> the guided next step does not exist yet (answered in chat).

## ANSWERS (AskUserQuestion, 2026-12-03)
- Per-video steps CONFIRMED: **Script -> Voice -> Scenes -> Subtitles -> Review -> Render -> Package**. Tab formerly "Visuals" is now **"Scenes"**. Each step gets its own very detailed/thorough editing areas, lots of QoL, "one button does a combo" features; to be researched/expanded step by step as they are built.
- Global (top row) tabs: **Home, Voices, Styles, Library** (+ "there could be more, think carefully" -> candidates: Docs, Activity (jobs), Settings).
- From inside ANY step the user must be able to open a detailed/advanced panel for every small and big thing (e.g. on Voice: all advanced voice options). EVERY section/thing gets: its own JSON editor/paste area, full detailed docs to understand it, and AI instructions to copy to another AI. ("If there is anything better than JSON we can switch.")
- Subtitles: full live review/editing (colours, style, pacing, words, everything), saveable as presets, paste JSON.
- GIF: turn any clip/card/diagram/anything into a GIF via a live dashboard/window with JSON + tools/kits/options (editable), not just an export button.
- Process: new session per major task; results saved in repo notes.
- IA v2 mockups (design/ia_v2/IA1..IA13, README) APPROVED as the target structure. Step order: **strict forward, free return**. Hearing every voice before Next: **optional, shown as a warning**. User wants a NEW design sub-session to orchestrate/critique each mockup and improve/add QoL little-to-big; user then reviews; THEN each page is built one at a time, each in its own new sub-session.

## Answers after IA v3 review (2026-12-03, later)
- No extra Docs/Activity tabs (Docs in inspectors, Activity = bell history). Login: "Server reachable" only after sign-in.
- NEW STEP "Look": chosen at start of Scenes; pick saved Look or define via JSON/form; own page with docs, prompts, AI instructions, inspector. Sent to design session (design-v3).
- Not approved yet: user wants one more deep full pass (inspect all mockups, fix, more QoL/additions, new Look page) before build starts. Build session 1 waits.

## Answers on v3.1 open items (2026-12-03, evening)
- Look AI proposals: Copy-instructions + paste-answer path first (no API). First run: create deletable demo video from public-domain text: yes. Settings: backup/export all projects zip: yes (Drive limits checked later). Look change after prompts copied: mark stale + bulk "Copy again", never auto-regenerate: yes.
- USER ORDER: PLANNING PHASE ONLY. Do NOT start building without explicit permission. Keep asking open questions via AskUserQuestion.

## Answer: archive/auto search in v3 (2026-12-03)
Archive/auto image search stays ON HOLD (do not edit its backend). Scenes (session 8) builds the search UI (buttons, candidate panels) but DISABLED with a "coming later" note; upload + paste + AI prompts are the live paths. Any other page that shows search (Look test, palette actions, hints, Review) follows the same rule.
