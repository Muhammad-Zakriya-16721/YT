# Suggestions, Script step (v3-04). Nothing here is built; MAIN triages.
Format: what / why / cost / risk / where.
1. **Insert, delete, merge, reorder paragraphs after Start.** Why: today the count is fixed after creation; people will want to fix structure. Cost: large (engine needs index mapping of audio, stale marks, beats, visual_plan). Risk: loses clips. Where: jobs.py Engine + Session.
2. **Draft list UI** (restore any of the last 5 stashed drafts, not only the newest right after New video). Cost small. Where: script_step_api.stash_latest exists; add a menu.
3. **Mirror re-render only for the edited paragraph.** Today every key rebuilds the whole mirror: 200 paragraphs ~50 ms, 2000 ~130 ms, 10 000 (1 MB) ~550 ms per key. Cost medium. Risk: alignment bugs.
4. **Title rename after creation** (needs folder rename + Drive manifest; Storage session 19 owns folder names).
5. **Per-paragraph "read aloud" preview of the spoken form** (full spoken text popover, not only the first change). Small.
6. **Find and replace** in the editor (names, spelling) with count. Small/medium.
7. **Word-count target** (e.g. 8-10 min) shown against the estimate. Small; needs a user-chosen target.
8. **Import from Google Docs / URL** (public text). Medium; network + licence questions.
9. **Home drop overlay shows the file name and paragraph count before drop** (needs reading on dragenter, not possible in browsers: only on drop). Not feasible; listed so it is not retried.
10. `tests/smoke_app.py` still drives the pre-v3 header (`+ New video`); it is not part of run_all and was already stale. Delete or rewrite.
