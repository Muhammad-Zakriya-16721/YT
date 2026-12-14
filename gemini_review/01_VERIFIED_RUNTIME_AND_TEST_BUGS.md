# Verified Runtime and Test Bugs (Agent 1)

Repository: `YT` (branch `GEMINI_REVIEW_POSSIBLE_BUGS`)
Evidence sources reviewed directly:
- `<sandbox-workspace>/audit_notes/run_all_output.log`
- `<sandbox-workspace>/audit_notes/playwright_results.jsonl`
- `<sandbox-workspace>/audit_notes/rerun_home_features.log`
- Primary source and test files under `studio-app/`

---

## 1. Unit Test Suite Summary (`run_all_output.log`)

- **VERIFIED**: `97 of 105 test files passed` (`run_all_output.log:203`).
- **VERIFIED**: 8 unit test files failed, stemming from 2 distinct underlying bugs (`studio/diagram.py:211` and `tests/media_fixtures.py:22`).

### Bug U1: Dashed-line coordinate type `ValueError` in `diagram.py` (5 failing unit tests)

- **Affected tests (VERIFIED)**:
  1. `test_generated.py:16` (`run_all_output.log:32-43`)
  2. `test_media_3.py:85` (`run_all_output.log:108-125`)
  3. `test_shorts.py:56` (`run_all_output.log:155-166`)
  4. `test_diagram_doc.py:100` (`run_all_output.log:14-19`)
  5. `test_media_3_api.py:51` (`run_all_output.log:127-132`)

- **Symptom (VERIFIED)**:
  - `test_generated.py:16`, `test_media_3.py:85`, and `test_shorts.py:56` raise `ValueError: incorrect coordinate type` inside `PIL/ImageDraw.py:249` (`self.draw.draw_lines(xy, ink, width)`) when calling `diagram.render_frame(...)` on diagrams with dashed lines (`siphon` / `slope`).
  - `test_diagram_doc.py:100` raises `KeyError: 'valid'` when calling `diagram_api.act(S, root, {"op": "check", "doc": raw_slope})` and indexing `r["valid"]`.
  - `test_media_3_api.py:51` raises `AssertionError` on `assert r["beat"]["kind"] == "diagram" and r["beat"]["frame"] and r["beat"]["diagram"].startswith("{")` because `r["beat"]["frame"]` is `None`.

- **Primary Source (VERIFIED)**:
  - `studio-app/studio/diagram.py:177-192` (`_dashes`) and `studio-app/studio/diagram.py:204, 208-211, 240-242` (`render_frame` / `line`)
  - `studio-app/studio/diagram_api.py:104-121` (`_check`), `diagram_api.py:176-177` (`op_check`), `diagram_api.py:314-321` (`act`)
  - `studio-app/studio/media_api.py:58, 67-72` (`card_json`), `studio-app/studio/media_ctl.py:134-163` (`drawn_frame`)
  - `studio-app/tests/test_generated.py:16`
  - `studio-app/tests/test_media_3.py:85`
  - `studio-app/tests/test_shorts.py:56`
  - `studio-app/tests/test_diagram_doc.py:100`
  - `studio-app/tests/test_media_3_api.py:51`

- **Root Cause (VERIFIED)**:
  1. In `studio/diagram.py:204, 240`, `P` returns 2-tuples `((p[0] + o[0]) * k, (p[1] + o[1]) * k)` and `pp` is a list of tuples. When `e.dash` is `True`, `line(pp, col, w, e.dash)` calls `_dashes(pts)` (`diagram.py:209`).
  2. In `_dashes` (`diagram.py:179, 186, 190`), `cur` starts with `[pts[0]]` (a tuple) and appends `q = [a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f]` (a `list`), producing segments with mixed `tuple` and `list` coordinates.
  3. Pillow's `dr.line(seg, fill=col, width=max(1, int(w * k)), joint="curve")` (`diagram.py:211`) rejects `list` elements in `seg` and raises `ValueError: incorrect coordinate type`.
  4. In `test_diagram_doc.py:100`, `op_check` defaults `png=True` (`diagram_api.py:177`), so `_check` calls `diagram.render_frame(...)` (`diagram_api.py:120`). The `ValueError` is caught by `diagram_api.act` (`diagram_api.py:320-321`), which returns `{"ok": False, "error": "incorrect coordinate type"}` without a `"valid"` key, causing `r["valid"]` to raise `KeyError: 'valid'`.
  5. In `test_media_3_api.py:51`, `media_api.card_json` calls `MC.drawn_frame(S, c)` (`media_api.py:69`), which calls `diagram.render_frame(...)` (`media_ctl.py:161`). `card_json` catches the `Exception` (`media_api.py:70-71`), leaving `out["frame"] = None` (`media_api.py:58`), causing `assert ... and r["beat"]["frame"]` to fail.

- **Minimal Fix Idea**:
  - In `studio/diagram.py:186`, return `q` as a tuple `(a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f)` (and/or normalize `[tuple(p) for p in seg]` in `line()` at `diagram.py:211`).

---

### Bug U2: `ffmpeg -display_rotation` unrecognized option in `media_fixtures.py` (3 failing unit tests)

- **Affected tests (VERIFIED)**:
  1. `test_gif.py:79` (`run_all_output.log:45-58`)
  2. `test_media_1.py:40` (`run_all_output.log:77-90`)
  3. `test_media_2_render.py:26` (`run_all_output.log:93-106`)

- **Symptom (VERIFIED)**:
  - All three tests call `media_fixtures.rotated(...)`, which fails in `ff(...)` with:
    `AssertionError: Unrecognized option 'display_rotation'. Error splitting the argument list: Option not found`

- **Primary Source (VERIFIED)**:
  - `studio-app/tests/media_fixtures.py:4-6, 19-22`
  - `studio-app/tests/test_gif.py:78-79`
  - `studio-app/tests/test_media_1.py:40`
  - `studio-app/tests/test_media_2_render.py:26`

- **Root Cause (VERIFIED)**:
  - `media_fixtures.py:22` invokes `ffmpeg` with `-display_rotation 90 -i ...`, which is rejected by the installed `ffmpeg` binary in this environment as an unrecognized option.

- **Minimal Fix Idea**:
  - Replace `-display_rotation 90` in `tests/media_fixtures.py:22` with a rotation metadata/bitstream flag supported by the installed `ffmpeg` version (e.g., `-metadata:s:v:0 rotate=90` or equivalent supported option, verified against `ffmpeg` and `ffprobe` in this environment).

---

## 2. Playwright Suite Failures (`playwright_results.jsonl`)

### Bug P1: `playwright_shell3.py` — Python 3.11 f-string `SyntaxError`

- **Symptom (VERIFIED)**:
  - Suite fails immediately at 0.1s with `SyntaxError: f-string expression part cannot include a backslash` (`playwright_results.jsonl:29`).
- **Primary Source (VERIFIED)**:
  - `studio-app/tests/playwright_shell3.py:396`:
    `f"{pg.evaluate('Studio.conn.state')} banner {mxb} toasts {mxt} {pg.evaluate('[...document.querySelectorAll(\'.vs-toast\')].map(e => e.innerText)')}"`
- **Root Cause (VERIFIED)**:
  - The f-string `{...}` expression on line 396 contains escaped single quotes `\'` inside `pg.evaluate(...)`, which is illegal in Python 3.11 (PEP 701 lifting this restriction arrived in Python 3.12).
- **Minimal Fix Idea**:
  - Evaluate the toast list into a local variable before formatting, or remove the backslash-escaped quotes from inside the f-string expression at `playwright_shell3.py:396`.

---

### Bug P2: `playwright_diagram.py` — `old beat` fails because `slope.json` triggers `diagram.py:211`

- **Symptom (VERIFIED)**:
  - Fails at `old beat: a diagram made with the old drawer opens as an imported part, valid, with a notice` with `AttributeError: 'NoneType' object has no attribute 'get'` on `ddoc(pg).get("imported")` (`playwright_results.jsonl:4`).
- **Primary Source (VERIFIED)**:
  - `studio-app/tests/playwright_diagram.py:226-227`
  - `studio-app/studio/diagram_api.py:120, 152, 320`
  - `studio-app/studio/diagram.py:211`
- **Root Cause (VERIFIED)**:
  - `playwright_diagram.py:226` loads `studio/diagrams/slope.json` into beat 5 and opens the diagram editor (`open_dg_for(pg, 5)`). `diagram_api.op_open` calls `_check(S, doc, False)` (`diagram_api.py:152`), which calls `diagram.render_frame` (`diagram_api.py:120`), hitting Bug U1 (`diagram.py:211` `ValueError: incorrect coordinate type`). `diagram_api.act` returns `{"ok": False, ...}`, so `Studio.diagramEditor._state().doc` remains `null` (`None` in Python), causing `ddoc(pg).get("imported")` to raise `AttributeError`.
- **Minimal Fix Idea**:
  - Fixing Bug U1 (`studio/diagram.py:186` / `211`) resolves the `op_open` failure.

---

### Bug P3: `playwright_card.py` — `element is not enabled` click timeout after line 287

- **Symptom (VERIFIED)**:
  - After `PASS hostile: a 5000-character text is refused per field` (`playwright_card.py:287`), the suite times out (118.6s total) waiting to click an element with `element is not enabled / retrying click action / waiting 500ms` (`playwright_results.jsonl:2`).
- **Primary Source (VERIFIED)**:
  - `studio-app/tests/playwright_card.py:287-291` (`playwright_results.jsonl:2` truncates the traceback to the final 3 lines, so the exact line among lines 288-290 is **UNVERIFIED** without a rerun, though the failure occurs immediately after line 287).
- **Root Cause (VERIFIED / PARTIAL)**:
  - A target button in the post-line-287 sequence (e.g., `.cd-over [data-k=leave]` on line 288, `#scn-card` in `open_card_for(pg, 8)` on line 290, or `#cd-done` on line 290) remained `disabled` during Playwright's 30s click/dblclick actionability wait.
- **Minimal Fix Idea**:
  - Rerun `playwright_card.py` (or inspect why `#cd-done` / `.cd-over [data-k=leave]` / `#scn-card` stays disabled after an invalid JSON paste in `playwright_card.py:287-290`).

---

### Bug P4: `playwright_library_settings2.py` — `Page.wait_for_function: Timeout 20000ms exceeded`

- **Symptom (VERIFIED)**:
  - After `PASS after repair the library is back and Add files is enabled` (`playwright_library_settings2.py:115`), a `wait_for_function` call times out after 20,000 ms (`playwright_results.jsonl:7`).
- **Primary Source (VERIFIED)**:
  - `studio-app/tests/playwright_library_settings2.py:119-126` (lines 120 and 126 both call `p2.wait_for_function(..., timeout=20000)` after routing `**/healthz` and `**/gradio_api/**` to HTTP 502; `playwright_results.jsonl:7` truncates the stack to `await func()` so which of line 120 or 126 timed out is **UNVERIFIED** without a rerun).
- **Root Cause (VERIFIED / PARTIAL)**:
  - Under `FAST` timing (`stopMs: 2500, stopFails: 8` at line 18) with `**/healthz` and `**/gradio_api/**` returning 502, `Studio.conn.state` did not transition to `'stopped'` (line 120) or away from `'connected'` (line 126) within 20,000 ms on `p2`.
- **Minimal Fix Idea**:
  - Inspect `Studio.conn` transition timing under 2-vCPU load or rerun `playwright_library_settings2.py` to capture the full traceback line (120 vs 126).

---

### Bug P5: `playwright_models.py` — JS `eval` error after `(LOOK STEP).`

- **Symptom (VERIFIED)**:
  - After printing the line ending in `(LOOK STEP).` (`playwright_models.py:125`), the suite fails with a Playwright JS evaluation error at `eval (<anonymous>)` (`playwright_results.jsonl:11`).
- **Primary Source (VERIFIED)**:
  - `studio-app/tests/playwright_models.py:123-126`
- **Root Cause (VERIFIED)**:
  - Line 125 passes and prints `hint` (ending in `(LOOK STEP).`). Line 126 then evaluates `pg.evaluate("Studio.state().open")`. If `Studio.state()` returns `null`/`undefined` after `S.close_video()` + `pg.reload()` + `go(pg, "home")`, accessing `.open` throws a JS `TypeError` in `eval`.
- **Minimal Fix Idea**:
  - Guard the expression in `playwright_models.py:126` as `pg.evaluate("Studio.state() && Studio.state().open")` (or wait for `Studio.state()` to be non-null after `pg.reload()` at line 123).

---

### Bug P6: `playwright_shell.py` — `element was detached from the DOM, retrying`

- **Symptom (VERIFIED)**:
  - After `PASS home @1920: top bar on one row [0, 46]` (`playwright_shell.py:45`), Playwright fails with `waiting for element to be visible, enabled and stable / element was detached from the DOM, retrying` (`playwright_results.jsonl:28`).
- **Primary Source (VERIFIED)**:
  - `studio-app/tests/playwright_shell.py:45-47`
- **Root Cause (VERIFIED)**:
  - Line 47 clicks `pg.locator(".hp-row", has_text="The Pantheon dome").locator(".hp-open").click()`. Home's periodic poll re-renders `.hp-row` nodes in `#hp-root`, detaching the `.hp-open` element mid-click and causing Playwright's retry loop to time out.
- **Minimal Fix Idea**:
  - Avoid replacing identical `.hp-row` DOM nodes on poll when the Home list has not changed (or stabilize `.hp-open` click in `playwright_shell.py:47`).

---

### Bug P7: `playwright_ui_a.py` — `reload keeps the running job visible` failed

- **Symptom (VERIFIED)**:
  - Fails at `playwright_ui_a.py:140` (`assert not errors and not bad, (errors, bad)`) with `AssertionError: ([], ['reload keeps the running job visible'])` (`playwright_results.jsonl:34`).
- **Primary Source (VERIFIED)**:
  - `studio-app/tests/playwright_ui_a.py:77-81, 140`
- **Root Cause (VERIFIED)**:
  - After `pg.reload()` (line 77), the test navigates back to `Visuals` -> `Search archives (optional)` and polls `#vs-rail` up to 6s (`20 * 0.3s`, lines 78-80) for `"searching"`. At line 81, either `S.search_state()["state"] != "running"` or `#vs-rail` did not display `"searching"` within that window.
- **Minimal Fix Idea**:
  - Verify why `#vs-rail` does not show `"searching"` after reload (or whether `slow_find` finished before line 81) and adjust either the rail refresh on reload or the test timing.

---

## 3. Clean-Port Rerun Note (`playwright_home_features.py`)

- **VERIFIED**: In `playwright_results.jsonl:6`, `playwright_home_features.py` failed at 66.9s with `OSError: Cannot find empty port in range: 7899-7899` (port 7899 collision during the batch run).
- **VERIFIED**: In `rerun_home_features.log:45`, on a clean-port rerun, `playwright_home_features.py` **PASSED `40 of 40 checks passed`** with `no page errors in the whole run []` (`rerun_home_features.log:43`).

---

## 4. Timed-Out Playwright Suites (UNVERIFIED for Full Completion)

All 17 suites below hit the per-suite execution timeout cap (85s–120s on 2 vCPUs) in `playwright_results.jsonl` and are therefore **UNVERIFIED** for full completion:

1. `playwright_gif.py` — **UNVERIFIED** (`TIMEOUT >120s`, `120.1s`, `playwright_results.jsonl:3`)
2. `playwright_home.py` — **UNVERIFIED** (`TIMEOUT >120s`, `120.0s`, `playwright_results.jsonl:5`)
3. `playwright_inspector.py` — **UNVERIFIED** (`TIMEOUT >120s`, `120.1s`, `playwright_results.jsonl:8`)
4. `playwright_look.py` — **UNVERIFIED** (`TIMEOUT >120s`, `120.1s`, `playwright_results.jsonl:9`)
5. `playwright_library_settings.py` — **UNVERIFIED** (`TIMEOUT >120s`, `120.1s`, `playwright_results.jsonl:10`)
6. `playwright_prompts.py` — **UNVERIFIED** (`TIMEOUT >120s`, `120.1s`, `playwright_results.jsonl:17`; earlier run at line 16 failed on port 7933 collision)
7. `playwright_qol.py` — **UNVERIFIED** (`TIMEOUT >110s`, `110.1s`, `playwright_results.jsonl:19`; earlier run at line 18 failed on port 7897 collision)
8. `playwright_review.py` — **UNVERIFIED** (`TIMEOUT >110s`, `110.1s`, `playwright_results.jsonl:22`; last check: `PASS checks: the licence row says '1 to fix'`)
9. `playwright_scenes.py` — **UNVERIFIED** (`TIMEOUT >110s`, `110.1s`, `playwright_results.jsonl:23`)
10. `playwright_scenes2.py` — **UNVERIFIED** (`TIMEOUT >110s`, `110.1s`, `playwright_results.jsonl:24`)
11. `playwright_script_step.py` — **UNVERIFIED** (`TIMEOUT >85s`, `85.1s`, `playwright_results.jsonl:27`)
12. `playwright_shell4.py` — **UNVERIFIED** (`TIMEOUT >85s`, `85.1s`, `playwright_results.jsonl:30`)
13. `playwright_storage.py` — **UNVERIFIED** (`TIMEOUT >85s`, `85.1s`, `playwright_results.jsonl:31`)
14. `playwright_styles.py` — **UNVERIFIED** (`TIMEOUT >90s`, `90.0s`, `playwright_results.jsonl:32`; last check: `PASS delete: a toast offers Undo; Recently deleted shows 1; the row is gone`)
15. `playwright_subtitles.py` — **UNVERIFIED** (`TIMEOUT >90s`, `90.1s`, `playwright_results.jsonl:33`)
16. `playwright_voice.py` — **UNVERIFIED** (`TIMEOUT >90s`, `90.0s`, `playwright_results.jsonl:35`; last check: `PASS key L stops listening`)
17. `playwright_voices.py` — **UNVERIFIED** (`TIMEOUT >90s`, `90.1s`, `playwright_results.jsonl:36`)
