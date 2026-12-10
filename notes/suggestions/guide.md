# Guide suggestions (from the first real guide run, video 1 Inana, 2026-12-10)
Format: problem | where | suggested fix.

1. START_HERE has no path for "the person already has a finished story/retelling from another AI" (steps/01_script.md assumes the guide researches and writes from scratch). | START_HERE s3, steps/01 | Add a branch: import story, run claim check vs primary text, licence check, rewrite for R21, adapt headers/pauses.
2. No rule about the licence of a TRANSLATION used as a source (ETCSL is copyrighted; no open licence found on its credits page). | skills/01 R21 only covers copying | Add: "check source/translation licence before commercial use; paraphrase, never reuse translation wording beyond names/short quotes".
3. START_HERE s3 first-round questions (new/continue, used app before, channel brief) overlap with a hand-off that already decided them; minimum questions are not marked "skip if the brief answers". | START_HERE s3 | Say: skip any question the handoff already answers; log as USER-decided.
4. PROJECT_NOTES.md: START_HERE says keep it but not WHERE to save it in the repo. | START_HERE rule 10, templates/ | Add path convention (e.g. stories/<slug>/video<N>/PROJECT_NOTES.md).
5. steps/01_script.md says default 8-12 min / 20-32 paragraphs; a 12-14 min chapter needs more; also 52 story paragraphs exceed the range. | steps/01 | Add rule for longer lengths (word and paragraph ranges per minute).
6. skills/01 check command needs cwd `studio-app` and python path; guide gives no hint that spoken-length estimate (13.6 chars/s) excludes pauses. | skills/01 s3 | Mention pauses added on top.
7. The guide says nothing about proper-noun spelling policy (ETCSL "Nincubura" vs common "Ninshubur"). | skills/01 R17 | Add: choose one spelling, list in pronunciation sheet.
8. repo was in detached HEAD on start; no instruction on branch. (Environment, not guide.)
