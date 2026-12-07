# Suggestions from the hardening session (v3-20). Ideas only; nothing here is built.

1. B5 archive as a background job (same job class as restore, progress UI). Medium risk: storage was hardened in 4 rounds. Ask the USER before starting.
2. B9 sleep removal: ~1,000 fixed sleeps in browser suites; one `Studio.idle()` test hook + `wait_for_function` per suite. Only done in suites touched by v3-20.
3. B20/B21 refactors (split storage.py/session.py/scenes_api.py, one JS format pass after v3-11 merges, remove legacy Gradio tabs `visuals_ui.py`, `spike.py`).
4. C8 persistent Home banner for "some Drive videos could not be listed". v3-20 only shows a toast and an entry in Settings > Storage > automatic actions (S.log_event).
5. `read_json` is used by the per-video read-modify-write files. Not converted (display-only reads or already safe): steps._read_json, library prefs, looks.py (own damaged handling).
6. Reads that `read_json` moves aside on damage: a damaged file is moved to `<name>.damaged` at the first read, so later reads see "missing" and use defaults (except media.json, which keeps refusing). A small "Repair / restore" UI for `.damaged` files would help.
7. B13 (Wikimedia redirect keeps contact in User-Agent), B14, B15, B11, B18 from notes/drafts/bugs/REPORT.md were not touched.
