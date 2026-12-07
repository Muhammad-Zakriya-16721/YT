# BUILD_V3_21_SHELL_HOTFIX: first of the Colab-feedback fix sessions (v3-21..v3-25). Branch `v3-21-shell-hotfix` off CURRENT `origin/main`. Self-contained.

## 0. HARD RULE 0b (USER)
Never guess/assume/silently pick. Verify from files/tests/sources or ask via AskUserQuestion (max 4 per call, recommendation first); if you have no such tool: `notes/questions/shell_hotfix.md` + message MAIN (parent) and continue other work. Label claims VERIFIED / UNVERIFIED. Today is December 2026: check docs online for browser/Gradio/Colab behaviour you rely on. Never read/print/commit the Wikimedia contact email.

## 1. Source of truth
- USER's verbatim real-Colab feedback: `notes/COLAB_FEEDBACK_2026-12-08.md` + `notes/colab_feedback/img*.png`.
- Verified review with causes, code lines, fix plan and repro scripts: `notes/reviews/colab_feedback_review.md` (+ `notes/reviews/repro/`, `shots/`). Section G "v3-21" is YOUR scope. Re-check each VERIFIED line against current main before relying on it (main moves).

## 2. Scope (all of it; log BUILT / NOT BUILT with reason)
1. Next/busy bug: after Start process `aria-busy=true` stays on footer `#ft-next` (script_step.js ~342/361, shell.js drawFoot, vs/ui.css:72, vs/ui.js:429). Fix + drawFoot ownership rule + test (after Start: not busy, label visible with contrast, click works, Alt+Right works).
2. Remove the legacy `script_page.js` Ctrl+Enter handler (zombie handler regenerated beat 1 on beat 2 page) + test. Ctrl+Enter = page primary action only; Next = Alt+Right + button.
3. Kit "open/selected" rule (review D2): one token rule for aria-expanded/pressed/selected/current/data-open/.is-open/.is-on; give gear, "+", bell, connection chip, row kebab, Ctrl K an aria-expanded; generic lint test over all pages (computed bg/border/colour differs when attribute removed; thresholds as in D2).
4. Native number spinner arrows removed everywhere (kit CSS) and `.vs-stepper` where a number is the main control (idle minutes, beat, seconds, Start at, Compare beat); plain no-arrow field for pixel values. Replace legacy native `<select>` in media_cards.js if it is still reachable.
5. Search component (`.vs-search`): min 280px, 40px at >=1440, hover/focus states, clear button, used by Home, Voices, Library, switcher, palette.
6. Play/pause icon swap: CSS keys off aria-pressed, code sets data-state (fix for every play button); button release without overshoot on wide buttons; "Copied" feedback.
7. Wording/honesty: stopped dialog ("Run the last cell" is wrong: the launch cell is the 3rd and blocks), Settings wording, idle card real times from `Models.load_s` (never "a few seconds"), empty row-menu header (G2: hide "Open at step (i)" when no steps, show one disabled line with the reason), "Open video home" -> "Open video overview" (also Ctrl K, docs), (i) text for channel + episode number (review G8 text), Connection card with real data (GPU name/mem/util via torch/nvidia-smi, uptime, Drive free; "No GPU in this runtime" when absent).
8. Placeholder rule R21 + grep test: no shipped string "not reported / coming later / built in a later session / not built yet / on hold"; each is hidden, shown with the real reason, or built. Exceptions only for items owned by sessions 12/14-17 (list them in your report).
9. Loading splash: studio-owned (arc logo + "Starting Voice Studio" + elapsed seconds, role=status, reduced-motion variant) in the page head; hide Gradio's loader.
10. Tests: new `tests/playwright_shell4.py`; extend existing suites only where needed. Use `Studio.idle()`, no fixed sleeps. Add every new server call to vidguard/Studio.guard checks.

## 8. ADDENDUM by MAIN (night run; the USER may overrule at wake-up)
- Token budget lifted. Run suites in the FOREGROUND, one at a time, each command <= 590 s; never background jobs; push after each green chunk. Chromium: `launch(executable_path="/opt/pw-browsers/chromium", args=["--no-sandbox"])`.
- Decisions, MAIN-decided from the review's recommendations: Q3 open/selected = clay tint + clay border + bottom bar (D2 as written); Q9 rename to "Open video overview"; Q12 studio-owned splash; Ctrl+Enter = primary action, Next = Alt+Right (Q1a); Q7 "Open Colab" is session v3-22, NOT yours (only remove the misleading behaviour if trivial, else leave).
- Session 20 rules apply (vidguard, read_json damaged="aside", toasts max 2).
- Do not touch Voice page internals, Look, Scenes, Script Shift+Enter (v3-23..25). Add ideas to `notes/suggestions/shell_hotfix.md`; small safe QoL is welcome.
- Commits end with `Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>` and `Claude-Session: <your session url>`. No PRs. Report: `notes/reports/v3-21.md` listing BUILT/NOT BUILT, test counts, screenshots at 3 widths.
