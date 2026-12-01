# Readiness audit: can the Gradio UI build start? (2026-11-29)

Labels: CONFIRMED = I read the code/note line or ran it (14/14 test files pass, my run with PYTHONDONTWRITEBYTECODE). SUSPECTED = inference, not run. Line refs: `jobs.py:N`, `store.py:N` etc. are in /home/user/voice-studio-core/studio/; `notes:N` = /home/user/yt-history-channel-notes.md; `proto:N` = prototype.html; `gradio:N` = research/colab_gradio.md. Research reports are treated as leads (rule 15).

## Verdict: NOT READY (close). The engine is solid on CPU and on three real-model runs, but five things the UI depends on are untested or missing. Cheapest route: one 2-hour "UI spike" notebook plus ~4 small core additions, then build.

## 1. Requirement trace

| Requirement | Status | Evidence |
|---|---|---|
| Clone-only voices | PARTIAL | Engine needs a reference clip + exact transcript (notes:142,182), but `store.new_project` (store.py:75-86) holds only `voice_id`; no reference path, no `prompt_text`, no voice.json (name, consent, chosen clip, per-voice speed notes). `voice_dir` (store.py:190) is a path helper only. `make_voxcpm_tts(prompt_text=None)` default (adapters.py:34) silently falls back to the old inconsistent mode (adapters.py:45). CONFIRMED |
| Transcript of the ref clip (needed for prompt continuation) | MISSING | No code transcribes the clip with Whisper or lets the user edit it (grep `prompt_text` in jobs/store: no hits). CONFIRMED |
| Voice clip quality check | UNTESTED-ON-REAL-MODEL for UI; core done | clipcheck.py:17; real clip passed (notes:130). Thresholds are "MY defaults" (clipcheck.py:3). CONFIRMED |
| New Video wizard | PARTIAL | Prototype only (proto:569); steps 2 and 4 never designed (notes:68). Core: `new_project`, `folder_name`. No code applies wizard output to Drive folders. CONFIRMED |
| Script paste + safe auto-split | DONE (CPU tests) | splitter.py, tests/test_splitter.py pass; JS port cross-checked (notes:74). |
| Duration estimates | DONE, calibration caveat | estimate.py:161; table is T4-only (estimate.py:112) while real runs were L4 (notes:179,184); `speed_factor` compensates (estimate.py:149). Prototype says "Measured on your T4" (proto:432). SUSPECTED mismatch on L4. |
| Pause markers | DONE | textprep.py:98,306-323; pause-only paragraph = silence (notes:163). Not heard on real audio (silence is inserted by the engine, so low risk). |
| Whisper check | DONE on real model | adapters.py:58, check.py; real run all ok (notes:128). `hard_word_diffs=1` unexplained (notes:186). |
| Subtitles, word timing | DONE on real model, n=1-2 clips | align.py, subtitles.py; shift 0 chosen by user (notes:171). Start-late bias measured on ONE clip (notes:127). |
| Named subtitle presets | PARTIAL | Generic `save_preset/list/load/delete` tested (store.py:161-180, tests/test_estimate_hook_store.py:85-88). Nothing maps presets to `settings["sub_options"]` (jobs.py:407) or the highlight style layer. UI box not built (notes:93). |
| Drive save (name + folder) | PARTIAL | Layout helpers exist (store.py:190-202). `SyncQueue` is only exercised in notebooks via a manual `run_once()` loop (make_acceptance2.py:~246-257); no background runner, no restore-from-Drive (see R4). |
| Per-paragraph and whole-script stage switches re-read before each stage | PARTIAL | audio/check read per paragraph just before running (jobs.py:253, 331). Subtitles do NOT: targets are chosen once and all marked "running" up front (jobs.py:372-376); a deselect during the subs stage is ignored. Export has no switch re-read except `settings["export"]`. CONFIRMED |
| Cancel while running | PARTIAL | "now" cancels only the TTS loop (jobs.py:74-75, progress_hook.py). Real model: abort stops in 0.15 s, GPU memory unchanged, n=1 on L4 (notes:183; T4 n=1 notes:99). During check/subs/export the stop flag is not polled until the paragraph ends (jobs.py:219-227); subs and export have no stop checks at all. CONFIRMED |
| Pronunciation list | DONE | textprep, pronounce.py (IPA -> ARPABET), tested on real model (notes:100). "Wu" robotic case not added (notes:185). Auto lookup OFF by default (notes:129). |
| Project JSON import/export | MISSING (core) | Only `load_project` (store.py:67-72), which checks schema number only. No export function, no validation of imported paragraphs/flags/paths (notes:166 lists it open). Prototype has buttons (proto:409). CONFIRMED |
| Hyperframes/video later | MISSING by design | Renderer undecided (notes:168,172). Core has no ASS/word-highlight output. Not a UI blocker. |
| No AI-slop UI / accessibility | Prototype only | axe 0 violations, 42+33 checks (notes:87); Chromium only (notes:79); not re-tested inside gr.HTML/Colab iframe. |
| Runs from Colab notebook | PARTIAL | Acceptance notebooks ran (notes:99,125,180). Gradio-on-Colab test G half-passed (notes:128). No launcher notebook exists. |

## 2. Contradictions: notes/decisions vs code/prototype

1. Takes. notes:123 "Takes skipped in v1 (use Redo)" but the prototype still has a Takes tab with a compare table (proto:398-400). CONFIRMED.
2. Stale "untested" claims. adapters.py:1 "UNTESTED ON REAL MODELS" and README ("adapters ... UNTESTED") vs notes:99-100,125,180 (VoxCPM2 + Whisper + wav2vec2 ran on a real GPU). progress_hook.py:5-7 says GPU cleanliness after abort is untested and "stop now" is experimental; notes:99,183 show it was tested (n=1 each on T4 and L4). Harmless but misleads the UI author. CONFIRMED.
3. Prompt continuation is "required" (store.py:26 comment; notes:182) but is optional in code (adapters.py:34,45) and the project has nowhere to store the transcript. CONFIRMED.
4. Fingerprint omits what notes:142 says matters: it hashes spoken text, pauses and `voice_id` only (jobs.py:158). Changing steps, cfg, chunk cap, reference clip or prompt text does not mark audio stale (also notes:166, still open). Switching to prompt-continuation mode would not regenerate old paragraphs. CONFIRMED.
5. Speed table and wording. estimate.py:112 and proto:432 present T4 numbers as "your" speed; the user's current runs are L4 at ~1.15x (notes:179,184). Calibration learns the factor only after the first paragraph (estimate.py:143-151), so the wizard's pre-run estimate (proto:612) will be off by ~1.7x on L4. SUSPECTED.
6. DEFAULT_CPS = 16.0 "measured ... on narrator voice" (estimate.py:113) vs notes:140 spoken cps ~12.2 on the reference clip. Different measurements, not reconciled; prototype uses 134 wpm (proto:612). SUSPECTED: pre-run estimates disagree by ~25%.
7. Gradio assumption. notes:52 "server functions always get one positional arg" vs docs showing multiple positional args (gradio:21, agent report, UNVERIFIED by me). Test G also showed Ping text missing on Colab (notes:128, unresolved).
8. Account. Research assumed AI Pro 200 units (gradio:13-16, notes:145); the user's screenshot says Colab Pro, 177 units, L4 2.33 u/h (notes:179). Policy advice about "positive unit balance" still applies; the 200-unit plan does not. CONFIRMED mismatch in the research, not the code.
9. Stale header comment: store.py:19-21 still describes the 0.20-0.25 shift reasoning; value is 0.0 (store.py:22, notes:171). Minor. Research suggests clamping starts >= previous end when shift > 0 (notes:147); `global_words` does not (jobs.py:364), only words.json ends are clamped (jobs.py:418-419). SUSPECTED, only matters if shift > 0.
10. Tests pass for the right reason? `or callable`/`hasattr` hits: none remain in tests (my grep). CONFIRMED. Wrong-reason risk remains where tests use a uniform fake aligner (notes:158); not re-checked.

## 3. Top 10 UI-phase risks and cheapest early tests

R1. Engine/UI thread safety. `_save` (jobs.py:133-137) serialises `self.p` and is called from the worker without the lock (jobs.py:218, 230) while UI callbacks mutate it under the lock; `q["seed"] = seed0` (jobs.py:271) and `_say` appends (jobs.py:130) are also lock-free. A concurrent edit can raise "dictionary changed size" or save a torn state. Listed open in notes:166. CONFIRMED by reading; race not reproduced. Test: 200 `update_text`/`set_flag` calls from a second thread during a fake run, assert project.json always loads.

R2. Gradio 6.32 `gr.HTML` + `server_functions` on real Colab. Only partly passed: tone button worked, Ping text did not render (notes:128). Multi-arg and no-arg conventions unresolved (R7 above). Test: 30-line spike with a function taking 0, 1 and 2 args and returning a dict; run through `serve_kernel_port_as_iframe`; read the result in the page.

R3. Polling a 10-15 min job through the Colab proxy. The 150 ms polling proof was local with a fake model (notes:51); queue/concurrency behaviour of `server_functions` is undocumented (gradio:24). Default `default_concurrency_limit=1` could block polls behind a running call (SUSPECTED). Test: background thread job 10 min, poll every 1-2 s, from the iframe, with a real 60 s TTS call running in the same process; assert poll latency < 1 s throughout.

R4. Colab reset / disconnect and resume. `SyncQueue.pending` lives in memory (store.py:117), nothing runs it in a thread, and there is no "restore local from Drive" function; `scan_resume` only reads local disk (store.py:100-109). After a VM reset the notes' resume banner (notes:66) has nothing to read from. CONFIRMED gap. Test: run 3 paragraphs, kill the runtime, new VM, point the engine at the Drive copy, count paragraphs recovered; also kill during a copy to see a half-written file (size check at store.py:137 only catches size).

R5. Drive-mounted path latency. Local-first design is in place (store.py:1-5) but real mount behaviour is unmeasured; research on small-file rate is 2020 and REPORTED (gradio:30). Test: time `SyncQueue.run_once` for 20 paragraph wavs + project.json on the real mount.

R6. Long jobs on a 15-min script. All real runs were 22 s to ~2 min (notes:99,125,180). Untested: 5-min paragraph alignment memory (notes:166), 700-char comma-free sentence, GPU memory over many chunks, `_TTS_LOCK` plus Whisper/wav2vec2 co-residency over time. Test: 10-min script (~30 paragraphs) end-to-end on L4, log peak VRAM and per-paragraph speed drift.

R7. Cancel semantics beyond TTS. Stop during check/subs/export is not honoured (see table); a `Cancelled` swallowed by the model's own retry loop is still open (notes:166). Test: click stop during Whisper and during subs on a 10-paragraph fake run, assert it stops within one paragraph; real-model: stop 5 times in a row, VRAM flat.

R8. Colab policy and tab lifetime. FAQ bans "connecting to remote proxies" and web-service offerings (notes:154, re-checked by me); iframe proxy is Colab's own mechanism but not blessed; share link is riskier. No background execution on Pro (gradio:14, inference), so closing the tab kills a long job. Test: one real 2-h session with the iframe, note units and any warnings; close the tab for 5 min and see whether the job survives.

R9. Page state lost on tab reload. The prototype keeps state in JS (proto S object, only reduced-motion in localStorage, proto:274). A reload mid-job must rebuild from `snapshot()` (jobs.py:87). Not tested (notes:53). Test: reload during the spike job, page must re-attach and show correct progress.

R10. Input and file safety through a public-ish port. Imported project.json is unvalidated (notes:166; `audio_file` paths go through `safe_join`, store.py:42, which helps), `allowed_paths` must exclude voices (notes:89), share link makes server functions callable by anyone (gradio:23). Test: import a project with `../../` audio paths, huge paragraph counts and wrong types; call each server function from outside with junk.

## 4. Minimal ordered to-do before UI work

1. Fix R1 (lock around `_save`/`seed`/`_say`) plus a threaded regression test that fails without it. Small.
2. Add voice record to the project/store: reference clip path, exact transcript (Whisper-suggested, user-editable, stored), consent note; make `prompt_text` mandatory in the real factory; include ref clip, transcript, steps, cfg, chunk cap in the fingerprint (jobs.py:158). Test each fails without the fix.
3. Add `export_project` / `import_project` with validation (types, counts, flag keys, safe paths) and tests with hostile input.
4. Add Drive restore + background sync runner (thread, retry, pending persisted to a small file), then run the kill-and-resume test (R4) on the real Colab.
5. Honour stop and per-paragraph switch re-read in subs/export (jobs.py:372-376, 219-227).
6. Run the Gradio spike on real Colab (R2, R3, R9) with a real 60 s generation running; settle the server-function argument convention from the result.
7. Run one 10-minute end-to-end script (R6) and a 2-hour session unit-balance check (R8). These can run while step 8 starts.
8. Cosmetic cleanup: remove Takes from the prototype or put it back in scope; fix stale "untested" docstrings (contradiction 2); make estimate text say which GPU the table came from; re-measure the subtitle start bias on 3+ clips if shift > 0 ever matters.

## What I did not check
Rule 15 applies to the research files: Gradio multi-arg claim, Colab MCP claims, units figures are agent leads, not re-fetched by me. I did not run any real model, did not open Colab, and did not read every test body or the lookup/textprep internals line by line. Notes about wizard steps 2 and 4 and keyboard shortcuts (notes:68) are design gaps, not code defects.
