# Project: faceless YouTube history/engineering channel + "Voice Studio"

CURRENT WORK = IA v3 build orchestration: read `notes/HANDOFF_MAIN.md` (hard rule 0b: no guessing, ask via AskUserQuestion), `notes/ORCHESTRATION_V3.md` (plan + corrected waves), `design/ia_v3/` (BUILD_PLAN, RULES, spec/, png/). Build sessions start only on the user's "start build". `BUILD_UI1/UI2/UI3_*.md`, `BUILD_SLICE1.md` and `research/roadmap_v4.md` (old stage flow A..I, M4/M5) are HISTORY: v3 replaces them; `research/` stays untouched. Otherwise read: `research/master_plan_v3.md` (CURRENT plan + build order), `notes/yt-history-channel-notes.md` (running record; last section = user answers, authoritative), `notes/WORKING_RULES.md`. Older plans (`visual_pipeline_plan.md`, `phase1_plan_v2.md`, `user_media_plan.md`) are inputs; master_plan_v3 wins where they differ. Skills drafts: `skills/`.

User is token-limited: short replies. Build sessions work on the branch named in their brief (v3: `v3-NN-name`), push it, and do not edit `research/` or `notes/` except appending to notes.

## User preferences
- No guessing/hallucination; verify facts; direct answers, no fluff; save important info in notes (before and after compaction).
- SUPERSEDED 2026-12-03 for v3 work: old delegation ("choose good options, tell me") is replaced by HANDOFF_MAIN hard rule 0b: never silently pick; ask via AskUserQuestion.
- Goal now: use Claude for the first few videos to write full skills/pipelines as .md (in `skills/`) so any later AI gives good results.

## Layout
- `studio-app/` Voice Studio (Colab-hosted Gradio app; `python3 tests/run_all.py` runs all tests (plain scripts, NOT pytest); `make_full.py` builds `colab_full_test.ipynb`).
- `research/` evidence reports. `notes/` running notes + rules. `deliver/` notebooks + demo JSON.
- `skills/` AI-facing pipelines (script -> visuals -> package). 
- Not in repo: voices (Drive `VoxCPM_Studio/voices/narrator_v2`), videos, zips.

## Settings
`studio-app/settings.json` (gitignored, NOT in the repo) holds `wikimedia_contact`: a throwaway email the user gave 2026-12-02. Ask the user for it again in a new session; the code reads it from that file or from Drive `VoxCPM_Studio/settings.json`, never hard-coded, never logged.

## Status
Colab full test PASSED 2026-12-02. Slice 1 (beats -> visual_plan -> scene_plan, search, CLI) done. IA v3.1 design pack merged (`design/ia_v3/`, 8 steps incl. Look); as of 2026-12-03 PLANNING ONLY (18 build sessions, none started). Video 1 visual_plan round + skills 02-05 still pending. Colab MCP postponed.
