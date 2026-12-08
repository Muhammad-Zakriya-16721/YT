# Suggestions / honesty notes, v3-23
- Word-rate and similarity thresholds are the review's own defaults with NO source (clipcheck.WPS_*, SIMILARITY_WARN). The UI shows the numbers. If the real default 64-word sample text is read in under ~13 s the save is refused ("too many words"): the person must shorten the text. Consider a shorter default reading text.
- Word count = whitespace tokens containing a letter/digit, [pause] marks ignored (not textprep's tokenizer, which counts characters).
- "Probably cut off" = take < 40 % of the expected length (my default).
- Unpinned limit 5 (MAIN Q2a). Deleting a take (pinned or not) removes the file; no trash for takes. Park: a take trash with undo like voices.
- Voice delete semantics unchanged (Drive _trash); only the wording changed.
- Ideas: per-take A/B switch while playing; show peak of each take as a mini wave; draft clip survives a reload (needs server-side storage).
