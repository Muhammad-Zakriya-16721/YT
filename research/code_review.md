# Code review: voice-studio-core/studio (2026-11-29)

Method: read all of studio/*.py and tests, ran `python3 tests/run_all.py` (13/13 pass), wrote repros under /tmp/review_scratch/ (t1..t5.py). No project files edited. Real VoxCPM, Whisper and wav2vec2 were NOT available, so everything model-related is SUSPECTED.

## CONFIRMED (reproduced)

### 1. HIGH - stale audio gets a fresh fingerprint if text is edited while its paragraph is generating (jobs.py:241, 265)
The worker reads `q["text"]` at 241 outside the lock, generates, then at 265 stores `fingerprint=self.fingerprint(pi)` computed from the CURRENT text. An `update_text` (or pronunciation/voice change) during generation produces audio for old text labelled as matching new text. `_refresh_stale` never catches it. Silent wrong narration.
Repro (t4.py R1):
```
synth text: ['Alpha beta gamma.'] | project text: Completely different text now.
calls after second start (expect regenerate => 2): 1
```
Fix: compute `fp = self.fingerprint(pi)` under the lock at the same moment `parts` is built (line 241), store that value at 265, and if the fingerprint at completion differs, discard the result and re-queue.

### 2. HIGH - one paragraph with no alignable words halts the whole run before export (jobs.py:347-350, align.py:100-101)
A paragraph such as "12:30", "1,5", "10s" or a lone symbol has `words == []`. The aligner raises `AlignmentError`, the run halts after ALL audio is generated, `episode.wav`, SRT and preview are never written, and subs stay "running".
Repro (t4.py R3, real CTCAligner with fake emissions):
```
halted AlignmentError: none of the words contain characters the model knows episode.wav exists: False
[{'audio':'done',...,'subs':'done'}, {... 'subs':'running'}, {... 'subs':'running'}]
```
Fix: skip the aligner when `words` is empty (give the paragraph `words=[]`/interpolated), catch `AlignmentError` per paragraph, mark that paragraph "failed" and continue; always run export.

### 3. HIGH - marker-only paragraph crashes; leading [pause] marker silently dropped (jobs.py:243-261, textprep.py:262-267)
- `"[pause 2s]"` alone gives no chunks, `sr` stays None, `len(wav)/sr` fails: `halted Error: sampling rate not specified` (R2).
- `"[pause 2s] Hello there."`: duration 0.923 s = speech only. `lead_pause()` exists but is never called by jobs.py (grep: only defined). The user's pause is lost with no warning.
Fix: in `_audio_stage` prepend `audio.silence(lead_pause(text), sr)`; refuse or warn on empty chunk list; guard `sr is None`.

### 4. HIGH - diacritics and curly apostrophes break alignment words and Whisper check (textprep.py:120-123, align.py:164)
`_clean_words` keeps only `[a-z' ]`, so non-ASCII letters become word separators:
```
'Nāgārjuna and Dvořák' -> align ['n','g','rjuna'], ['and'], ['dvo','k']
'Ægyptus' -> ['gyptus']      'Zoë' -> ['zo']      'don’t' -> ['don','t']
```
Effects: (a) aligner is given wrong letters, so word times for names drift; (b) curly apostrophe (what Word/Docs/ChatGPT paste produce) splits every contraction and possessive into two words; Whisper returns ASCII `don't`, which gives soft/hard diffs: `check.compare(['didn','t'],"didn't")` is only "soft" here, but a one-letter Whisper variation makes it hard; (c) wav2vec2 vocab is A-Z and `'` only. Real history text (Ægyptus, Nāgārjuna, Dvořák, Ōtomo) hits this constantly.
Fix: before cleaning, `unicodedata.normalize('NFKD')`, strip combining marks, map Æ->ae, Œ->oe, ß->ss, ’->'. Apply identically in textprep, check.heard_words and align.normalize_script_words (same bug in align.py:164).

### 5. MED - abbreviations create forced subtitle cue breaks (subtitles.py:59-60, 125-134)
Display tokens such as "St.", "Dr.", "Mt.", "c.", "U.S." satisfy `_is_sentence_end`, so `_segments` hard-splits there and names are cut across cues (name-protection never runs across a segment boundary).
Repro (t5.py S1):
```
[['The envoy met Dr.'], ['Zhang Qian near Mt.'], ['Etna']]
[['He lived near St.'], ["Peter's church for many years"]]
```
Fix: reuse `splitter.ABBR`/ERA in `_is_sentence_end` (skip when the token is a known abbreviation followed by a capitalised word or digit).

### 6. MED - abbreviation expansion fails when punctuation follows (textprep.py:216-221)
Exact-match works only for the bare token. `(c. 500)`, `etc.),`, `St.,`, `Dr.,` are not expanded (`_split_punct` strips the trailing "." so core is "c"/"etc"/"St", not in the table):
```
'(c. 500)' -> ('(c.', '(c.', ['c'])   'etc.),' -> unchanged   'St.,' -> unchanged
```
The model then reads "c" / "S T". `c.500`, `AD476` also untouched. Also "St." is always "Saint" ("Fleet St." -> "Fleet Saint").
Fix: try raw, then lead+core+"."+rest variants; make "St." context-sensitive (Saint before a capitalised name, Street after one).

### 7. MED - numbers adjacent to dashes/commas/hyphens are not converted (textprep.py:130-172)
Tokenising on whitespace only: `Rome—476—fell` and `500—450 BCE` (em dash, very common in history prose) and `1,000-year` pass digits straight to the model while align words are empty/missing, so Whisper compare reports "hard" diffs and the digits are merged onto the previous subtitle word (jobs.py:358).
```
'between 500—450 BCE' -> ('500—450','500—450',[])      '1,000-year' -> align ['year']
```
Fix: split on em/en dashes and "/" before tokenising (keeping display), and handle `\d{1,3}(,\d{3})+-word`.

### 8. MED - quantity vs year heuristic: 3-digit counts after "in/after/from/by..." are read as years (textprep.py:164-171)
`QUANTITY_NOUNS` is only consulted for 4-digit year-like numbers.
```
'in 250 ships, after 120 days' -> 'in two fifty ships, after one twenty days'
```
Also any 4-digit number is a year unless followed by a listed noun: "1234 Greeks" -> "twelve thirty-four Greeks". Fix: check the quantity-noun list in the context branch as well; broaden the list or require era/context for 4-digit numbers not followed by a capitalised/era token.

### 9. MED - roman numerals untouched (textprep.py, none)
"Louis XIV", "Henry VIII's", "World War II", "Vol. II", "Pius XII" are passed raw. Align word becomes "xiv"/"viii's"; the model may say "ex eye vee"; Whisper will hear "fourteenth", so the check flags a false hard difference. Fix: convert after a capitalised name/"War"/"Vol" to ordinals ("the fourteenth") and to cardinals for "World War II".

### 10. MED - `[pause .5]` and malformed markers are read aloud (textprep.py:94)
`'[pause .5]' -> [('[pause .5]', 0.0)]`: the literal text goes to the TTS. Regex needs a digit before the dot. Fix: `(\d*\.?\d+)` and warn on any leftover `[pause`.

### 11. MED - huge digit strings crash text prep (textprep.py:37-43)
`int_to_words(10**12)` indexes `_ONES[q]` with q>=1000: `IndexError: list index out of range` (e.g. an ID or a 16-digit figure). In `_run` this halts the engine; in `fingerprint()` (called from `__init__` via `_refresh_stale`) it can stop a project from loading. Fix: fall back to digit-by-digit reading above 10^12.

### 12. MED - redo is not a reroll: seed is persisted and reused (jobs.py:249-250, 158)
`q["seed"]` is kept across `_reset`, so "redo audio" calls the model with the same seed (seed0+k). Seeding is best effort, so output may or may not repeat, but the UI promise of "try again" is weak. Fix: clear or bump `seed` in `redo(stage="audio")`.

### 13. MED - edits made while the engine is idle are never persisted (jobs.py:76-81, 162-178)
`update_text`, `set_flag`, `redo`, `set_auto_pronunciations` change memory only; `_save()` is private and called only by the worker. A Colab disconnect loses the edit.
```
project.json text on disk: Hello world.   (after update_text(0,"Changed text.") and set_flag)
```
Fix: call `_save()` (under the lock) at the end of each mutator, or expose `save()`.

### 14. MED - progress/ETA use WRITTEN characters (rule 14 repeat) (jobs.py:99-100 vs 267)
`_expected_audio` uses `len(q["text"])` (digits count 1 each, `[pause 2s]` markers count 10 chars, pronunciation entries ignored) while calibration is fed `len(text)` of the SPOKEN chunk. The units differ, so overall% and ETA skew for number-heavy paragraphs; same bug family as the voicecheck lesson. Fix: use the prepared spoken length (sum of `len(pt.tts_text)` + pauses) in `_expected_audio`.

### 15. MED - `hook_tqdm` patches a module global; concurrent use leaves it patched forever (progress_hook.py:310-314)
Two overlapping `tts` calls (worker plus a UI warm-up or preview) restore in the wrong order:
```
module tqdm restored to original? False
```
After that every later generate call goes through a stale wrapper with dead callbacks, and `should_cancel` from the wrong run can abort it. Fix: a module-level lock around the whole `tts` call (also needed because VoxCPM/torch calls are not documented thread-safe).

### 16. LOW-MED - `write_wav` does not reject NaN/inf or non-1D audio (audio.py:137-139)
```
NaN/inf -> [0.0999, 0.0, 1.0, -1.0, 0.1999]  warning: invalid value encountered in cast
```
NaN becomes 0 (silent hole), inf becomes full-scale click, undetected. A model returning shape (1,N) gives `len(samples)==1` so `speech_s` and `duration` are ~0 (jobs.py:287, adapters.py:232). Fix: `np.nan_to_num` is wrong (hides it); instead raise on non-finite, `np.squeeze` and assert ndim==1 in the adapter, raise on empty output.

### 17. LOW - splitter cuts "See p. 5." into "See p." / "5." (splitter.py:36-39,66)
`p` is not in ABBR (only `pp`). Other cuts tested were correct (decimals, c. 500, Dr., St., U.S., quotes, Mt., B.C., initials). Safe-by-design misses (no cut after "A.D. 476", "In 1066. 1067") are harmless. Fix: add "p","pt","bk","sec","art","fl","ca".

### 18. LOW - slug collisions for non-ASCII names (store.py:22-24)
`slug("日本語") == ""` so `voice_dir` falls back to "voice" (all such voices share one folder); `slug("Ægyptus") == "gyptus"`; `preset_path(...,"Æ")` raises. Fix: NFKD fold first, and on empty slug use a hash of the name.

### 19. Tests that pass for the wrong reason (tests/)
- test_adapters.py: `assert loop.tqdm is orig or callable(loop.tqdm)` is always true; it does not prove the hook is restored. No test of restore after `Cancelled`.
- test_jobs.py: the fake aligner returns uniform 0.3 s steps independent of audio, so offset/pause/chunk-gap correctness of subtitle timing is never checked against real audio positions; fake TTS returns a pure sine, fake checker is a lookup table.
- test_jobs scenario 11 only checks total duration, not that the pause lands between the right words.
- Scenario 6 (stop now) is tested only against a fake that polls `should_cancel`; the real tqdm path is untested.
- No test uses diacritics, curly quotes, roman numerals, em dashes, huge numbers, empty paragraph, marker-only paragraph, or two threads.

## SUSPECTED (not reproduced; needs real T4 or more evidence)

S1. HIGH - `Cancelled` raised inside VoxCPM's loop may be swallowed if the model wraps the loop in `try/except Exception` (the ProgressModel comment mentions "bad-take retry"), or may leave KV caches / CUDA state dirty (progress_hook.py header already admits it). Test: cancel mid-paragraph on the T4, then generate again and compare memory (`torch.cuda.memory_allocated`) and output.
S2. MED - `CTCAligner` on a long paragraph: wav2vec2-base attention is O(T^2) and `ctc_viterbi` allocates (T x 2L+1) float64 twice. 5 min audio is T=15000, L~4000 gives about 2 GB RAM for dp+em and a big GPU attention matrix; OOM on T4/12 GB Colab possible. `suggest_cuts` is advisory only, there is no hard limit. Test: align a 120 s and 300 s paragraph, record peak memory.
S3. MED - `gen_parts` can emit one chunk far over `max_chunk_chars` when a long sentence has no `,;:` (splitter.py:121-125); real model behaviour on 600+ char input (truncation, drift) is unknown. Test: one 700-char comma-free sentence.
S4. MED - fingerprint ignores steps/cfg/max_chunk_chars/chunk_gap/prompt_text/reference clip contents (jobs.py:146). Replacing the reference file under the same voice_id, or toggling prompt-continuation, will not mark audio stale. May be intended; decide.
S5. LOW - `pause` markers or settings with huge values (e.g. `[pause 99999999s]`) allocate `np.zeros(seconds*sr)`; imported project.json `settings` are unvalidated (`Options(**sub_options)` TypeError on unknown key, `flags` missing -> KeyError). Path traversal itself is well handled (`safe_join` on every audio/file path; a `../` in `audio_file` raises ValueError in `scan_resume`, which stops loading rather than writing outside).
S6. LOW - `_save` serialises `self.p` without the lock while other threads mutate dicts (jobs.py:200 vs set_flag): a concurrent size change can raise "dictionary changed size during iteration"; low odds but real on Colab with a polling UI.
S7. LOW - `halted` path calls `_save()` after releasing the lock (jobs.py:224) so `start()` can launch a second worker while the first is still saving.
S8. LOW - lookup `http_fetcher`: `KeyError`/`JSONDecodeError` on an API error body are not OSError, so they escape `resolve`'s offline handling (lookup.py:129, 144).
S9. LOW - preview `voicecheck._active_bounds` uses `np.convolve` with a 25 ms window on the whole clip: O(N*win), slow for minute-long clips (not measured).

## What is NOT tested but should be
1. update_text / redo / set_flag / pronunciation change while a paragraph is running (finding 1), and cancel racing redo.
2. Two threads calling `tts` / `hook_tqdm` (finding 15); restore of `tqdm` after `Cancelled` and after any exception.
3. Subtitle timing end-to-end: synthetic audio with known word onsets, pauses, chunk gaps and a pause marker, then check global word times land on the true onsets within tolerance; offsets across 3+ paragraphs with a skipped one.
4. Text prep corpus: diacritics, curly quotes/apostrophes, em dashes, roman numerals, "St."/"Dr." followed by punctuation, quantity after "in/after", 10^12+, `[pause .5]`, leading and marker-only paragraphs.
5. Empty/NaN/2-D/sample-rate-mismatch outputs from tts; empty Whisper text; zero-word alignment.
6. Resume after crash between wav write and project.json save; leftover `.part`/`.tmp_*.json`.
7. Imported project.json with hostile or incomplete fields.
8. Real-model smoke test on the T4 for cancel-then-regenerate, a 5-minute paragraph aligned, 700-char sentence.

## Strongest objections to this review
- Findings 4 and 9 rest on how wav2vec2 and VoxCPM treat odd characters; the text-prep outputs are confirmed, the audible impact is not (rule 10: confirm on the real model first).
- Findings 1, 13, 15 depend on the (not-in-repo) UI calling these methods from other threads; the engine, not the UI, is where the guard belongs, but I could not see the UI.
- Not checked: colab_*.ipynb and make_*.py glue, and anything outside studio/.
