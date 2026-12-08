# BUILD_V3_24_LOOK_SCENES: fourth Colab-feedback fix session (Look + Scenes polish). Branch `v3-24-look-scenes` off CURRENT `origin/main` (must contain v3-21, v3-22, v3-23). Self-contained.

## 0. HARD RULE 0b (USER)
Never guess/assume/silently pick. Verify from files/tests/sources or ask via AskUserQuestion (max 4, recommendation first); no such tool: `notes/questions/look_scenes.md` + `send_message` to parent (MAIN), keep working. Label VERIFIED / UNVERIFIED. Today is December 2026: check official docs online for browser/CSS behaviour you rely on. Never read/print/commit the Wikimedia contact email. Park irreversible/destructive/cost/licence/new-dependency decisions.

## 1. Source of truth
`notes/COLAB_FEEDBACK_2026-12-08.md` (USER verbatim, Look + Scenes sections + images), `notes/reviews/colab_feedback_review.md` sections A3 (L1-L4), A4 (S1-S14), D, C, G "v3-24"; `design/ia_v3/` spec (look.md, scenes.md) and RULES (R1 only columns scroll, R6 margins, R8 anti-slop, R10 one primary per view, R18 reasons). Reports notes/reports/v3-21.md..v3-23.md (kit rules already built: open/selected, spinners, search, play swap, no-bounce release, "Copied", R21): do not redo. Re-check every VERIFIED line on current main first.

## 2. Scope (build all; log BUILT / NOT BUILT with reason)
### Look
1. **L1 paste flow (high)**: after "Check and fill fields" show a sticky card at the top of the form: "Look '<name>' is filled in. Step 1: check the fields. Step 2: [Use this look]" (primary = save as new look with editable name inline + choose + toast with Next). MAIN-decided Q11a: explicit "Use this look" button, NOT auto-save on paste. Old buttons stay under Advanced. One primary in view (R10). Footer Next while unsaved says the real reason "Press Use this look first". The "not saved yet" hint must no longer sit below the fold or under the footer.
2. **Thumbnails**: the three look thumbnails become interactive (keyboard focusable): click = enlarge / "Test on that beat" and the prompt panel switches to that beat.
3. **L2 motion**: verify v3-21's kit fix covers Look buttons (Copy test prompt etc.); no overshoot on wide buttons; "Copied" feedback.
4. **L4**: footer on Look shows ONE reason line (not duplicated); the left list shows all looks (starters + saved) with the chosen one marked (not only the chosen one).
### Scenes
5. **S2 (high)**: the dropped picture is contained in its zone (object-fit, fixed aspect), never overlapping the "All beats" row.
6. **S3 (high)**: only columns scroll (R1): remove the nested scrollers (vs-layer / gradio-container / scn-main / scn-side) at 1100x700 and 1440x900 and 1920x1080; extend the existing R1 lint in shell3 to Scenes at 1100x700 if not covered.
7. S4/S5 panel padding + spacing (Source select / Label text inside the panel; "Use as this beat's prompt" not on the divider); S6 sticky beat header + status; S7 button groups (All-beats row as a menu or 2-column grid, one reason line when disabled instead of tooltip-only); S8 progress-bar current segment no longer reads like a focus box; S9 group the 8 media buttons by intent (Get media | Make it here | Prompt) with one primary; S10 `user-select:none` on non-text labels and clear text when "Picture type"/tag explanations are clipped; S11 unify wording of Source/Licence/On-screen tag/Picture type (MAIN-decided: pick ONE term per concept, log the table in notes/reports/v3-24.md; "Source" for where it comes from, "Licence" for rights, drop the duplicated "drawn in the app" sentence); S12 footer/keys hint for Copy prompt; S13 toast must not cover the side panel (toasts max 2 already); S14 after adding media the "Blocked: say where it comes from and whether it is AI" bar offers a one-click row "AI-made / My own / Public domain / Other" in the bar itself.
8. R21: any remaining "coming later / not built" strings on these two pages must be hidden or given a real reason (the Search buttons "Search comes later" were removed or reasoned by v3-21: check, and list R21 exceptions for 14-17 in your report).
9. Tests: extend `playwright_look.py`, `playwright_scenes.py`, `playwright_scenes2.py`, `playwright_shell3.py` (R1 for Scenes), new unit tests for any new server op. Foreground, one at a time, each command <= 590 s. Chromium `launch(executable_path="/opt/pw-browsers/chromium", args=["--no-sandbox"])`. Every server call through vidguard/Studio.guard. Screenshots at 1100/1440/1920 in `design_shots/v3-24/`.

## 8. ADDENDUM by MAIN
- Token budget lifted. COMMIT AND PUSH after each green chunk. Never use short test timeouts (85 s gives false failures); do not background jobs or poll.
- Sessions 20-23 rules apply (vidguard, read_json damaged="aside", toasts max 2, `Studio.idle()`, R21, kit open/selected rule).
- Do not touch Voice, Script editor (v3-25), Subtitles, Diagram, Card.
- Ideas go to `notes/suggestions/look_scenes.md`; small safe QoL welcome.
- Commits end with `Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>` and `Claude-Session: <your session url>`. No PRs. Report `notes/reports/v3-24.md` (BUILT/NOT BUILT, test counts, wording table, screenshots, a short Colab re-test checklist for the USER).
