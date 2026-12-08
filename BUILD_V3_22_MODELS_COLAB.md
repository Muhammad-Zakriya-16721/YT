# BUILD_V3_22_MODELS_COLAB: second Colab-feedback fix session. Branch `v3-22-models-colab` off CURRENT `origin/main` (must contain v3-21). Self-contained.

## 0. HARD RULE 0b (USER)
Never guess/assume/silently pick. Verify from files/tests/sources or ask via AskUserQuestion (max 4, recommendation first); no such tool: `notes/questions/models_colab.md` + `send_message` to parent (MAIN), keep working. Label VERIFIED / UNVERIFIED. Today is December 2026: check official docs online for Colab/Gradio/torch behaviour; save links in `notes/research/models_colab_2026.md`. Never read/print/commit the Wikimedia contact email. Park irreversible/destructive/cost/licence/new-dependency decisions.

## 1. Source of truth
`notes/COLAB_FEEDBACK_2026-12-08.md` (USER verbatim), `notes/reviews/colab_feedback_review.md`: section B2 (idle/unload), G7, G12, G14, G15, section F (Colab-automation list), section G "v3-22". Re-check every VERIFIED line on current main first.

## 2. Scope (build all; log BUILT / NOT BUILT with reason)
1. **Pinned always-loaded model** (USER: a small model must always stay loaded and can never be unloaded). MAIN-decided Q5: Whisper (486 MB, reload 24 s). Server-side `PINNED` in `idle.py`; `unload_model` refuses it ("Always loaded: the app needs it for every check"); `idle.due()` never lists it; Settings > AI models shows it with lock + "Always on", no policy/minutes/Unload; "Unload all" renamed "Free GPU memory" and only unloads the big model(s). If the pinned model is not yet loaded at start, load it at app start. UI docs must NOT claim it prevents a Colab stop (no evidence).
2. **Idle prompt honesty**: only unloadable models; real seconds from `Models.load_s` (e.g. "about 100 s to load again, 97.6 s last time"), never "a few seconds".
3. **No reload inside `Session.lock`**: load first, then attach, or run the load as a job with progress "Loading the voice model, about N s"; `open` returns immediately with a loading state; the page never shows "Reconnecting" for a legitimate load. Keep `test_models_lifecycle` green; add tests (pinned refused via API and UI, idle card never offers it, open during load stays responsive with the fake loader).
4. **Connection card real data** if v3-21 has not done it (check main first; if done, only extend): GPU name/mem/util via torch/nvidia-smi, uptime, Drive free; "No GPU in this runtime" when absent.
5. **"My notebook link" field** in Settings > Connection (stored in `VoxCPM_Studio/settings.json` on Drive next to the contact; never logged) and "Open Colab" uses it, else opens colab.research.google.com/ with a dialog line saying why (MAIN-decided Q7a). Notebook launch cell prints one line telling the user to paste the link once; try nothing undocumented.
6. **Stopped dialog flow** (G14): text "A restarted notebook always has a NEW link. Open the notebook, run it, open the new link."; buttons Open Colab, Copy steps (fix: "Run the notebook (Runtime > Run all); the 3rd cell prints the new link and password"), "Try this link again" (for blips only).
7. **Last-video hint** (G15, MAIN-decided Q8a): fresh server with a last-opened video shows on Home "Last time you worked on <title> (<step> step). [Continue]"; no auto-open.
8. **Notebook automation items from section F** that are small: smoke-test cell `colab_smoke.py` (new file in the zip, a cell that execs it; prints one `SMOKE {...}` JSON line and writes `VoxCPM_Studio/smoke_<date>.json`), `diag_dump` read-only op (+ cell), `?test=1` hook if absent. Rebuild `colab_app.ipynb` with `make_app.py`; `test_fix_7_notebooks` green; the notebook constraints mechanism (session 20) must still work. Do NOT add dependencies.
9. Tests: new `tests/playwright_models.py` where UI is touched; unit tests for the rest. Foreground, one at a time, each command <= 590 s; Chromium `launch(executable_path="/opt/pw-browsers/chromium", args=["--no-sandbox"])`. Every new server call through vidguard/Studio.guard (reads are not refused).

## 8. ADDENDUM by MAIN
- Token budget lifted. Push after each green chunk. Session 20/21 rules apply (vidguard, read_json damaged="aside", toasts max 2, `Studio.idle()`, no placeholder strings R21).
- Do not touch Voice page internals, Look, Scenes, Script editor (v3-23..25).
- Ideas go to `notes/suggestions/models_colab.md`; small safe QoL welcome.
- Commits end with `Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>` and `Claude-Session: <your session url>`. No PRs. Report in `notes/reports/v3-22.md` (BUILT/NOT BUILT, test counts, a short Colab re-test checklist for the USER: start, login, backup cell, idle card, Open Colab with a pasted link).
