# APP REFERENCE: Voice Studio (facts only; source in brackets)
Checked 2026-12-10 against repo main (design spec `design/ia_v3/spec/*.md`, code `studio-app/studio/`). **[code]** = read in code, **[spec]** = design spec (built behaviour may differ slightly: trust the app), **[UNVERIFIED]** = not confirmed on a real Colab run.

## 1. What it is
A Gradio web app (title: Voice Studio) run from a Google Colab notebook (`deliver/colab_app.ipynb`) with a GPU runtime; opened through a link printed by the notebook, behind a login (user `studio`, a new password printed each run) [COLAB_TEST_V3]. It turns a narration script into a video: text > voice audio > pictures per beat > subtitles > checked > rendered > upload package. Everything is saved to Google Drive folder `My Drive/VoxCPM_Studio/` (voices, channels/videos, settings) [COLAB_TEST_V3]. The last notebook cell finishes the Drive copy: run it before closing Colab.
Words: **paragraph** = blank-line block of the script (one voice clip). **Beat** = 1-2 sentences inside a paragraph, one picture/shot. **Look** = picture style. **Card** = text/quote/title picture made in the app. **Diagram** = JSON-drawn schematic. **Stale** = text/voice/look changed after something was made from it.

## 2. Global tabs (always visible, top row) [spec 00_shell]
Home (all videos, 8-step strip each, Continue card, start new video/short) · Voices (voice library: import/record a voice, confirm rights, test sentence, compare) · Styles (subtitle styles, looks, card styles, diagram designs, each previewed) · Library (reusable pictures/clips/GIFs/cards/diagrams with licence + used-in) · Settings (appearance, motion, notifications, shortcuts, connection, Wikimedia contact asked again each session and never shown, backup).
Also in the top row: video switcher, **+** menu, **Ctrl K** quick-actions palette, Saved/connection chip (click: last save, last contact, GPU, Drive, Retry), bell (notification history), gear (quick settings), **Paste JSON**, Help.
Inside a video, a second row: Back to Home + title (opens Video home), the 8 step tabs with counts, "n/8 done", **Advanced** (the Inspector for the current step).
Video home = dashboard of one video: "Next best action", 8 steps with real counts and blockers.
Footer (inside a video): left = Done / Missing (links to what is missing); right = optional combo button, reason if blocked, Back, **Next** (shows Alt Right).

## 3. Keys [spec]
`Ctrl K` quick actions · `Alt .` Advanced/Inspector · `Alt Right` next step (if unlocked) · `Alt Left` back · `?` shortcut list · `Esc` close top overlay · `/` focus search. Script: `Ctrl Enter` Start process, `Ctrl Shift V` paste plain, `Alt Up/Down` move paragraph. Voice: `G` make clip, `H` heard, `R` redo, `N` next needing attention. Look: `1-9` choose look, `T` test prompt. Scenes: `J/K` next/prev beat, `Shift J` next needing media, `C` copy prompt, `U` upload, `S` search, `T` tag, `Ctrl V` paste picture. Subtitles: `B` compare. Review: `A` approve, `F` flag, `W` watch, `J/K`, `Space`.

## 4. Step gates (strict forward) [code: studio/steps.py]
A step opens only when every earlier built step is done. Locked tabs say what unlocks them. Going back to a done step is free.
- Script done = the video exists (after **Start process**).
- Voice done = every paragraph has non-stale audio and nothing is generating. (Hearing it back is optional.)
- Look done = a look is chosen and saved on the video.
- Scenes done = every beat has a visual and none is blocked. (Archive search is on hold and NOT required.)
- Subtitles done = the user applied or saved a style (the default does not count).
- Review done = every beat approved, no open flag, no blocker, whole video watched once. A video rendered before Review existed, or one where the user chose **Skip Review**, is never gated.
- Render done = a draft/final video file exists on disk (`draft.mp4`, `final.mp4`, `draft_vertical.mp4`, `final_vertical.mp4`).
- Package done = all 5 AI-use reminders ticked + a title saved + a FINAL video exists + the person pressed **Mark done** [code steps.py/package_api; merged 2026-12-10, tests pass, UNVERIFIED on Colab]. A draft alone gives only a draft package.
- Render page is built (v3-16). A rendered file makes Render done and opens Render + Package even if earlier steps are still open (so nobody is locked out of an already-rendered video). A video counts as 'finished' on Home only when Package is done (v3-17 decision, overrulable).
- A video made before Look existed never blocks on Look. Never tell the user to edit files to get around a gate.
- Changing something upstream (script text, voice, look) marks downstream work **stale**; the app shows a chip and a way to redo it.

## 5. Files of one video (Drive, inside the video folder) [code docstrings]
`script.txt`, `project.json` (written by Start process; do NOT hand-edit), audio per paragraph + takes, `look.json` (chosen look snapshot: editing a saved look later never changes a video), `scene_plan.json` (beat > media), `review_state.json` + `ai_report.json`, SRT/VTT subtitles (written by the voice job), `captions_<kind>.ass`, outputs `draft.mp4` / `final.mp4` / vertical variants. Shared (all videos): `styles/looks/*.json`, `styles/subtitles/*.json`, `voices/<name>/` (voice.json + sample clip). Nothing is stored in the repo.

## 6. JSON sections the app accepts (Paste JSON, Inspector JSON tab) [code: studio/spec.py]
Sections: `script`, `scene_plan`, `visual_plan`, `subtitle_style`, `channel_look`, `render`, `package`. Shape always `{"section": "<name>", "name": "<short preset name>", "data": {...}}`; unknown fields are rejected; colours `#RRGGBB`. Full field docs: `schemas/` (generated from code by `tools/build_schemas.py`; re-run it after any app update). The **Look** step uses its own look object (fields in `schemas/look.md`). Every Inspector (Advanced) has tabs Form / JSON / Docs / Ask AI (copies exact AI instructions for that section) + presets, history, diff.

## 7. Built-in AI helpers (no API key needed: copy and paste) [spec]
Look: "Copy AI instructions" and "AI proposes 3" work by copying instructions to an outside AI and pasting its answer back. Scenes: **Copy prompt** (includes hidden preamble + look + tool rules the person does not see: never print or explain the hidden part unless they open it in Inspector Advanced) for an outside image AI; "Paste a prompt from another AI" per beat. Review: packet copy/paste with an outside AI. Package: "Fill everything from script". Nothing calls a paid tool automatically.

## 8. Rules the app enforces (explain these instead of fighting them)
- Unknown or missing licence = blocked. CC BY needs a credit line. Share-alike (CC BY-SA) not supported. [code: channel_look docs]
- Realistic AI pictures need an on-screen label (None / AI-made / Legend / Disputed / Reconstruction) before Review. [spec scenes]
- Script: `[pause N]` markers (0-60 s) go in the text; `[CHECK]` would be spoken aloud: never leave it in. [skills/01]
- Voice model loads on first clip (about 2 minutes) and is never auto-unloaded. [spec voice, code idle.py]
- Package: 3+ chapters, first at 0:00, each 10 s+ apart, title max 100 chars, description max 5000. [code spec.Package; skills/06]
- Render: loudness default -14 LUFS (YouTube's exact figure not confirmed from an official page); 9:16 over 3 minutes is not a Short. [code spec.Render, check_ready]
- Wikimedia contact email: asked each session by the app; never put it in chat. 

## 9. Other tools inside the app
Card editor (layers, save as style; from Scenes "Make a card" or Package thumbnail) · Diagram editor (nodes/pipes/arrows, reveal order; from Scenes) · GIF studio (clip/card/diagram/pictures > GIF with size estimate; GIF is for sharing, YouTube upload needs MP4) · Help/Docs tab (per-control pages from `studio-app/studio/docs/*.md`) · first-run guide when there are no videos.
