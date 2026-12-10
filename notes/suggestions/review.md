# Suggestions: Review step (v3-15). BUILT = in this branch; NOT BUILT = for a later session.
Format: what | why | cost S/M/L (estimate, UNVERIFIED) | risk | where.

## Brief 4.2 candidates
1. Deterministic checks as the first layer, severity + Why? naming the rule | BUILT | review_core.CHECKS
2. Copy a review packet for a chat AI, strict paste back | BUILT (one Copy button, one paste box, errors name the entry) | review_core.packet_text/check_paste
3. Approval key = hash(beat text, media + fit, subtitle words + clip fingerprint, style); both of the last two switchable | BUILT | review_core.beat_rows
4. "Changed" filter and count | BUILT (filter appears when n>0)
5. Low-resolution note, empty source note | BUILT (lowres, source)
6. Claim-tag check | BUILT (note; reminds the narration must say it aloud)
7. Subtitle-fit uses session 13 pacing flags and overlap check | BUILT
8. Export the review as Markdown | BUILT (includes closed flags and overrides)
9. Resume at the last beat | BUILT (`last`, also after Back to Review)

## MAIN additions (2026-12-10)
- Continue anyway with typed reason, kept in review_state.json, listed in the Markdown | BUILT
- Notes vs blockers distinct by glyph + word, counts in the card | BUILT
- Approve all clean beats with Undo | BUILT (clean = no notes, no blockers, no flag; "Approve all notes" NOT BUILT, see below)
- Fix jumps to Scenes / Voice / Subtitles at the beat with a Back to Review chip | BUILT for those three; a deep link to the Library licence form or the card label field is NOT BUILT (needs those pages to take a target)
- After a Fix the check re-runs | BUILT by signature: the report re-runs when the beat key changes
- Copyable plain-text summary for Package | NOT BUILT as a copy button; the Markdown download has the same content

## My ideas
- Rename the card to "Checks ran first": the spec says "AI checks" but nothing here is AI | BUILT (wording)
- Beat details carry decision state, so they reload on every new state | BUILT (found by test)
- Approve returns the new state in the same answer | BUILT (300 beats: 1.86 s -> 0.47 s)
- Page marks itself aria-busy during a decision chain so Studio.idle() is exact | BUILT
- Ctrl K actions for Review | BUILT
- Real vision check (CLIP-style) on the Colab GPU | NOT BUILT: new dependency, USER decision (notes/questions/review.md)
- "Approve all notes" bulk action with Undo | NOT BUILT (cost S): approving a note you have not read defeats the point; ask the USER
- Per-note "Fine as is" dismissal that survives re-runs | NOT BUILT (S)
- Watch player: playback speed, clip video sync to the narration, loading of the next picture ahead | NOT BUILT (M); clips play from their start when the beat starts
- Whisper check run from Review for paragraphs without a result | NOT BUILT (M): needs the voice model loaded
- Overrides listed in Package credits step | NOT BUILT (depends on session 17)
- Review state is not in Backup zip lists explicitly; it lives in the video folder so folder copies carry it | note only
