# Suggestions: Prompt builder (v3-09). Cost S/M/L, risk L/M/H. Built = done in this session; others NOT built.
1. BUILT (S, low) Paste "Test" dry run before any write, per-beat table, one Undo for the whole apply (MAIN list 2/3).
2. BUILT (S, low) Avoid-list word warning, same-prompt-on-two-beats warning, look-name mismatch warning, character count per prompt (count only, no tool limits).
3. BUILT (S, low) Export all prompts as one Markdown file (Export button). The built prompts INCLUDE their hidden preamble (a clipboard-equivalent archive); MAIN-decided by me, overrule if the file should hold visible text only.
4. BUILT (S, low) Briefs in parts (5 / 10 / 15 / all beats), tool Image / Video / Both, beats Missing / All / a list; each part chip copies that part; the paste check can be tied to a part.
5. NOT BUILT (M, low) Per-beat prompt history (last 3 versions): needs a history list per beat:tool in scenes_ui.json plus a small UI; undo of the last apply covers the common slip.
6. NOT BUILT (M, med) Prompt length limits per tool (e.g. a tool's max characters) with a warning: needs verified numbers per tool; none verified, so only a count is shown.
7. NOT BUILT (S, low) A "Prompt trial log" per tool (which tool, date, a thumbs up/down on the result) so the user's real-tool trials leave a record in the video folder.
8. NOT BUILT (M, low) Copy/paste for a whole image-then-video pipeline: the answer of the chat AI for the image beats feeds the video brief (the video prompt refers to the image prompt). Needs a decision on wording.
9. NOT BUILT (S, low) Remember the last brief answer text between visits (draft of an unfinished paste in localStorage); skipped: a long text in localStorage and nothing proves it is wanted.
10. NOT BUILT (S, low) Package step could attach `prompts.md` automatically (ties to the export); needs the Package session.
11. NOT BUILT (S, low) The Scenes page could show a small "prompt: own / built / copied" chip per beat row (the data is in the builder state already).
12. NOT BUILT (M, med) Searching the beats' prompts (find a word across all prompts) once there are many own prompts.
