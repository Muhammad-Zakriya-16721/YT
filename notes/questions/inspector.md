# Questions asked in build session 2 (Inspector), all answered via AskUserQuestion on 2026-12-04
AskUserQuestion WAS in this session's tool list and reached the user.
1. Default scope ("Applies to: Default"): user chose "Build it: shared/defaults/<section>.json". Built: file per section on the shared (Drive) folder; a video without its own value uses it; new videos copy the voice default at creation (pronunciations excluded: they are per video); chip "Overrides the channel default". Beat settings: This video only.
2. Voice fields: user chose "All real options incl. caption shifts". Built: steps, cfg, max_chunk_chars, pause, chunk_gap, sub_shift, sub_end_shift, pronunciations (mockup fields speed/seed/pause_after_s do not exist in the code and were NOT built).
3. Beat choice: user chose "Beat picker inside the inspector". Built: header select "Beat N" (opens on beat 1, or the beat given by ctx.beat); Scenes can pre-select later.
4. Hidden preamble wording: user chose "I write conservative defaults". Built in studio/preambles.py (4 variants), read-only in Ask AI > Preamble variants, labelled untested; editing = session 9.
