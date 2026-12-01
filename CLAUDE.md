# Project: faceless YouTube history/engineering channel + "Voice Studio"

Read first: `notes/yt-history-channel-notes.md` (running record), `notes/WORKING_RULES.md`, `research/visual_pipeline_plan.md` (v2 plan).

## User preferences
- No guessing/hallucination; verify facts; direct answers, no fluff; save important info in notes (before and after compaction).
- Decisions delegated to Claude for now ("choose good options, tell me"); user may change later.
- Goal now: use Claude for the first few videos to write full skills/pipelines as .md (in `skills/`) so any later AI gives good results.

## Layout
- `studio-app/` Voice Studio (Colab-hosted Gradio app; `python3 tests/run_all.py` runs all tests (plain scripts, NOT pytest); `make_full.py` builds `colab_full_test.ipynb`).
- `research/` evidence reports. `notes/` running notes + rules. `deliver/` notebooks + demo JSON.
- `skills/` AI-facing pipelines (script -> visuals -> package). 
- Not in repo: voices (Drive `VoxCPM_Studio/voices/narrator_v2`), videos, zips.

## Status
Colab full test (`deliver/colab_full_test.ipynb`) awaiting user run on 2nd Google account; polished UI starts after it. Colab MCP postponed.
