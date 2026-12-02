# Project: faceless YouTube history/engineering channel + "Voice Studio"

Building UI v1? Read `BUILD_UI1.md` FIRST (self-contained brief). (Slice 1 is done: `BUILD_SLICE1.md`.) Otherwise read: `research/master_plan_v3.md` (CURRENT plan + build order), `notes/yt-history-channel-notes.md` (running record; last section = user answers, authoritative), `notes/WORKING_RULES.md`. Older plans (`visual_pipeline_plan.md`, `phase1_plan_v2.md`, `user_media_plan.md`) are inputs; master_plan_v3 wins where they differ. Skills drafts: `skills/`.

User is token-limited: short replies. Build sessions work on the branch named in their brief (Stage A: `ui-a`), push it, and do not edit `research/` or `notes/` except appending to notes.

## User preferences
- No guessing/hallucination; verify facts; direct answers, no fluff; save important info in notes (before and after compaction).
- Decisions delegated to Claude for now ("choose good options, tell me"); user may change later.
- Goal now: use Claude for the first few videos to write full skills/pipelines as .md (in `skills/`) so any later AI gives good results.

## Layout
- `studio-app/` Voice Studio (Colab-hosted Gradio app; `python3 tests/run_all.py` runs all tests (plain scripts, NOT pytest); `make_full.py` builds `colab_full_test.ipynb`).
- `research/` evidence reports. `notes/` running notes + rules. `deliver/` notebooks + demo JSON.
- `skills/` AI-facing pipelines (script -> visuals -> package). 
- Not in repo: voices (Drive `VoxCPM_Studio/voices/narrator_v2`), videos, zips.

## Settings
`studio-app/settings.json` (gitignored, NOT in the repo) holds `wikimedia_contact`: a throwaway email the user gave 2026-12-02. Ask the user for it again in a new session; the code reads it from that file or from Drive `VoxCPM_Studio/settings.json`, never hard-coded, never logged.

## Status
Colab full test PASSED 2026-12-02. Slice 1 (beats -> visual_plan -> scene_plan, search, CLI `python3 -m studio.visual.cli`) done on branch `slice1`; next: video 1 visual_plan round with Claude, then polished UI. Colab MCP postponed.
