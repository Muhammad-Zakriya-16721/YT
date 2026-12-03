# Spec: App shell (frame, step flow, switcher, footer, toasts, empty states)
Mockups: every `V3_*` page shows the shell. Built first (see BUILD_PLAN session 1).
## Row 1 (global, same everywhere)
Brand, video switcher, + menu, Home/Voices/Styles/Library/Settings tabs (sliding indicator), **Quick actions (Ctrl K)** button, Saved/connection chip (click = popover: last save, last contact, GPU, Drive, Retry), notifications bell (history, unread dot), quick settings gear (motion, density, quiet mode), Paste JSON, Help. Below 1250 px: labels collapse to icons (kcmd, brand), no clipping.
## Row 2 (only inside a video)
Back to Home + title (click = video home), 8 step tabs (Script, Voice, **Look**, Scenes, Subtitles, Review, Render, Package) with glyph (done/in progress/attention/locked/todo) + small count ("Voice 11/12", "Scenes 9/14") + sliding indicator, steps done "n/8", **Advanced** button (inspector of the step). Strict forward: locked tabs are `aria-disabled`, tooltip names what unlocks them; free return to done steps; "Preview" on locked shows read-only what-it-needs.
## Footer
Left: Done / Missing derived from the same function as Video home. Missing items are links. Right: optional combo button (secondary), reason when blocked, Back, Next (primary, shows `Alt Right`). On an unstarted step the left reads Ready/Next, never a green Done. Disabled Next stays legible (tinted, not 40 % opacity).
## Toasts / notifications
From `BUILD_UI3_QOL.md` A: close button, Esc newest, pause on hover, merge duplicates with count, history in the bell, quiet mode. Errors persist; undo toast 8 s for destructive actions.
## Empty states
One sentence on what the area is for, one primary action, no illustrations. Skeletons for loading.
## Palette (Ctrl K)
Jump to step/paragraph/beat, run actions (make clip, search missing, copy prompt), open inspector section, switch video, toggle quiet mode.
## Responsive
1100: three-column pages reduce side columns (250/300) and centre keeps >= 480 px. 1920: stage max 1920 centred, equal margins (R6).
## Acceptance
Shell identical on every page (DOM diff of rows); indicator transitions; locked tab not focusable by click but readable by keyboard with tooltip; no page scroll (R1).

## Step order decision: Look is its own step, not a gate inside Scenes
Why: (1) it is a per-video decision with its own form, hidden preambles, history and presets, which needs a full page and inspector; (2) a gate inside Scenes would hide it, make the strict-forward rule inconsistent and bury "changing the look marks prompts stale"; (3) the step row then shows it as done/in progress like everything else and Video home can list it; (4) Subtitles and Package/thumbnail can read the look palette. Cost: one more step; mitigated because a saved look makes it a 10-second step (one click on a saved look, then Next).
## "What is next" hint bar
A 34 px bar under row 2 on every step: one sentence, "Why this order?" link, close X. Hidden per video when closed; belongs only to the opened video (R14). Not shown on offline/banner pages.
## First run and palette
See `spec/palette_firstrun.md`.
