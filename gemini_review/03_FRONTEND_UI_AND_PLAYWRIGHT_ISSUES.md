# 03 — Frontend UI, JS/CSS, State-Sync & Playwright Issues

- **Auditor:** Agent 3 (Frontend UI, JS & Playwright Auditor)
- **Repository / Branch:** `<sandbox-workspace>/YT` (`GEMINI_REVIEW_POSSIBLE_BUGS`)
- **Primary Sources Verified:** `studio-app/studio/static/*`, `studio-app/tests/playwright_*.py`, `studio-app/tests/shots_*.py`, `design/ia_v3/RULES.md`
- **Lead Sources Consulted:** `audit_notes/pass1/P1-16.md`, `P1-20.md`, `P1-04.md`, `P1-06.md`; `audit_notes/pass2/P2-16.md`, `P2-20.md`
- **Epistemic Labels:** Every claim is tagged **`VERIFIED`** (observed directly in an opened primary source or command output), **`REPORTED`** (from pass1/pass2 notes or repo reports, not re-run), or **`UNVERIFIED`** (not executed live, e.g., runtime browser execution).

---

## 1. Scope & Path Discrepancy

- **Missing `studio-app/ui/` (`VERIFIED`):** `studio-app/ui/` does **not** exist in the repository (`ls: cannot access 'studio-app/ui': No such file or directory`). All frontend JS/CSS assets live in `studio-app/studio/static/` (50 files: 24 CSS, 26 JS), alongside Python UI modules (`studio-app/studio/*_ui.py`) and JSON schemas (`studio-app/studio/schemas/*.json`).
- **Playwright & Shot Suite Inventory (`VERIFIED`):** `32` `studio-app/tests/playwright_*.py` files (`24` IA v3 E2E, `8` legacy `shell_compat` E2E) plus `3` `studio-app/tests/shots_*.py` screenshot harnesses (`35` files total).
- **Live Browser Execution (`UNVERIFIED`):** None of the 35 Playwright/shot suites were executed live in Chromium during this static audit.

---

## 2. Verified Frontend UI / JS / CSS Bugs (`studio-app/studio/static/`)

### 2.1 Runtime Crashes, Logic Bugs & CSS Syntax Defects
1. **Crash + `window` `'online'` listener leak (`VERIFIED` — `studio-app/studio/static/gif_page.js:438`):**
   `on(window, 'online', () => paintAll())` is registered inside `wire()` on every `open()` without cleanup in `close()`. Reopening the GIF studio stacks duplicate listeners; if `'online'` fires after `close()` sets `G = null`, `paintAll()` dereferences `G.tab` and throws `TypeError`.
2. **Unconditional `"Failed"` tab title (`VERIFIED` — `studio-app/studio/static/script_page.js:324`):**
   In legacy `script_page.js`, `if (was && was !== 'failed' && p.status === 'failed') toast(...); setDoneTitle('Failed');` lacks `{ ... }`, so `setDoneTitle('Failed')` runs unconditionally on every `transitions()` tick.
3. **Invalid CSS gradient color-stop (`VERIFIED` — `studio-app/studio/static/storage.css:75`):**
   `.pg .oc` uses `repeating-linear-gradient(135deg,rgba(214,90,74,.14) 0 4px,transparent 4 8px)` — missing the `px` unit on `4`, causing browsers to drop the background gradient.
4. **Older-video banner skips Step 7 (`render`) (`VERIFIED` — `studio-app/studio/static/review_page.js:282`):**
   In the pre-Review `older` video banner, `#rv-bnext` computes `const s = (Studio.state() || {}).steps;` (unused) and hardcodes `Studio.go('video', 'package')`, skipping Step 7 (`render`).
5. **Keybinding label mismatch (`VERIFIED` — `studio-app/studio/static/scenes_page.js:60` vs `594, 602`):**
   `#scn-next` displays `<kbd>J</kbd>` for "Next beat that needs media", whereas `HELP_KEYS` (`594`) and `keys()` (`602`) bind `Shift+J` (`k === 'J'`) to `jumpNeeding()` and lowercase `j` (`603`) to `step(1)`.
6. **Deprecated `ScriptProcessorNode` (`VERIFIED` — `studio-app/studio/static/voice_page.js:601`):**
   Mic capture uses deprecated `ctx.createScriptProcessor(4096, 1, 1)` rather than `AudioWorkletNode`.
7. **Unhandled clipboard promise rejection (`VERIFIED` — `studio-app/studio/static/voices_page.js:233`):**
   Uses `navigator.clipboard.writeText(...)` without a `try/catch` or `execCommand` fallback (unlike `editor_kit.js`).
8. **Dead / tautological frontend statements (`REPORTED` `P2-16.md:220-227`, partially `VERIFIED`):**
   Verified `card_page.js:290` (`&& false` dead branch in `#cd-all` disabled check) and `review_page.js:282` (unused `const s`); additional tautologies/no-ops reported in `P2-16.md` (`card_page.js:177,179`, `diagram_page.js:187`, `scenes_page.js:66,230,331`).

---

## 3. DOM Detachment, Listener Leaks & Disabled-Control Issues

### 3.1 DOM Detachment & Listener / Timer Leaks
1. **Re-render breaks Video Overview `#vp-look` button (`VERIFIED` — `studio-app/studio/static/home.js:149, 223-242` vs `shell.js:304`):**
   `#vp-look` ("Not chosen") renders with `data-go-step="look"` (`home.js:149`). `home.js` click delegation (`223-242`) handles `[data-go]`, not `[data-go-step]`. `shell.js:304` binds `[data-go-step]` only once on initial `wireLayer()`; when `home.js` later re-renders `#vp-look` via `drawVideo()`, the newly inserted button has no click handler.
2. **Leaked `.vs-list` DOM nodes in Look Compare modal (`VERIFIED` — `studio-app/studio/static/look_page.js:349, 363`):**
   `closeCompare()` (`363`) removes `[data-lp-list]`, but `openCompare()` (`349`) renders `.vs-list` elements (which `VS.init` moves into `.vs-layer`) without setting `data-lp-list`, leaking dropdown DOM nodes on every open/close cycle.
3. **Duplicate `vs:change` listener stacking (`VERIFIED` — `studio-app/studio/static/subtitle_page.js:428`):**
   `p.addEventListener('vs:change', ...)` inside `wirePanel()` lacks an idempotency guard and is re-attached on every `drawPanel()` call (tab switches, box toggle, colour role change).
4. **Duplicate `document` `visibilitychange` listener stacking (`VERIFIED` — `studio-app/studio/static/voice_page.js:678`):**
   `on(document, 'visibilitychange', ...)` is registered inside `wire()` and never removed in `lv()`.
5. **Bare `setInterval` violating R11 (`VERIFIED` — `studio-app/studio/static/voice_page.js:686`):**
   `setInterval(..., 1000)` runs outside `Studio.conn.every()` and `__mine`, continuing to tick after navigation or server stop. (`media_cards.js:228` also has a legacy `setInterval(mcPoll, 1500)` fallback.)
6. **Undisconnected `ResizeObserver` / global listeners (`VERIFIED`):**
   - `shell.js:443`: `new ResizeObserver(fitTop).observe(shell)` with `__mine.push(() => { })` no-op; `shell.js:308` (`studio:voicecount`) outside `__mine`.
   - `voice_page.js:679`: `new ResizeObserver(...)` never disconnected.
   - `home.js:87, 203`: `studio:voicecount` and `studio:storage-changed` listeners with `__mine.push(() => { })` no-op.
   - `inspector.js:124`: `window.addEventListener('resize', ...)` never removed.
   - `card_page.js:484`: `ResizeObserver` cleaned up via `__mine`, not `close()`.

### 3.2 Disabled-Control & Stale Build-Drift Issues (IA v3 R18 / R21)
1. **Hardcoded disabled `#sb-manage` (`VERIFIED` — `studio-app/studio/static/subtitle_page.js:95`):**
   `Manage` is hardcoded `disabled data-vs-tip="Styles opens in a later step of this build"` even though `styles_page.js` is built and wired in `look_page.js:376`.
2. **Hardcoded disabled `"Coming later"` button (`VERIFIED` — `studio-app/studio/static/diagram_page.js:262`):**
   `"Coming later: reuse in other videos"` remains disabled with a stale tooltip claiming Styles > Diagrams does not exist yet.
3. **Disabled controls missing `data-vs-tip` / `aria-describedby` (R18) (`VERIFIED`):**
   - `render_page.js:69, 74`: `.rn-card` and `.rn-fb` radio buttons get `disabled` while `running()` without a `data-vs-tip` explaining why.
   - `card_page.js:290`: `#cd-all` gets `disabled` when offline (`off || ...`) without a separate offline reason (the static tip describes the action, not why it is disabled).
4. **Additional stale build-drift copy (`VERIFIED`):**
   - `shell.js:132`: `#why-pop` states `"Review is built in a later session and never blocks you."`
   - `shell.js:334`: Diagnostics modal hardcodes `['GPU', 'not reported by this build']` despite live GPU reporting in `settings.js:68`.
   - `shell.js:107`: `PAGE_NOTE` retains `"will be here"` placeholders for `library` and `settings`.
   - `inspector.js:415`: `"Editing them arrives with the prompt builder."` & `inspector.js:550`: `NO_SECTION_WHY = {package: 'Coming later'}`.
   - `look_page.js:17`: `TOOLS` still includes `['search', 'Search']` while Scenes/Prompts dropped Search.

---

## 4. State-Sync Bugs (Guard Bypasses, Unload & Reload Mid-Job)

1. **`Studio.guard` bypass (`VERIFIED` — `studio-app/studio/static/script_step.js:31-34` & `voices_page.js:36`):**
   Both `call()` helpers invoke `server.act(a)` directly instead of `Studio.guard(...)`, bypassing `_vid` stale-video protection and `Studio.inflight` tracking.
2. **Silent data loss on `beforeunload` (`VERIFIED` — `studio-app/studio/static/package_page.js:149`):**
   `on(window, 'beforeunload', () => { if (alive() && fieldsDirty().size) flush(); })` calls async `flush()` without `e.preventDefault(); e.returnValue = ''`, allowing the browser to tear down the page before the save completes.
3. **Reload mid-job in `playwright_ui_a.py` (`VERIFIED` — `studio-app/tests/playwright_ui_a.py:70-86`):**
   - Archive search is switched off in the UI (`#vs-search` disabled with `"switched off in this version"`), so the test forcibly mutates the DOM (`document.querySelector('#vs-search').disabled = false`) to trigger a background search.
   - After `pg.reload()`, the UI does not immediately reflect the running job; the test polls `#vs-rail` up to `6 s` (`20 × 0.3 s`) because the first state refresh comes from the shell poll (`~2 s`) rather than immediate state hydration.
4. **Colab runtime / iframe state-sync (`UNVERIFIED`):**
   Real Colab proxy latency, reload mid-job under real GPU/network conditions, and `beforeunload` inside Colab's iframe remain `UNVERIFIED` (`REPORTED` as unverified in `P1-06.md` and `RULES.md` R20).

---

## 5. Responsive & Accessibility Gaps (`design/ia_v3/RULES.md`)

1. **R10 (Single primary button per view) violations (`VERIFIED`):**
   - `package_page.js:48, 52`: `#pk-zip` (`Download zip`) and `#pk-done` (`Mark done`) both use `.vs-btn--primary` simultaneously in the content column.
   - `gif_page.js:230, 315`: `#gf-play` and `#gf-make` both use `.vs-btn--primary` simultaneously inside the modal.
   - `card_page.js:219, 368`: `#cd-done` and `#cd-aicopy` both use `.vs-btn--primary` in the Ask AI tab.
   - `voice_page.js:523, 535`: `#vp-saveuse` and `[data-w="accept"]` both use `.vs-btn--primary` when a Whisper guess is shown.
2. **R7 (`prefers-reduced-motion` + `[data-vs-motion=reduce]` override) gaps (`REPORTED` `P2-16.md:117`):**
   `vs/ui.js` sets `data-vs-motion="reduce"` because Gradio rewrites `@media` selectors, yet 12 CSS files (`splash.css`, `studio.css`, `shell.css`, `library_settings.css`, `storage.css`, `voices_page.css`, `styles_page.css`, `script_page.css`, `package_page.css`, `render_page.css`, `prompts_page.css`, `review_page.css`) are reported to lack `[data-vs-motion=reduce]` rules.
3. **R5 native `<select>` in legacy UI (`VERIFIED` — `studio-app/studio/static/media_cards.js:28`):**
   Legacy pre-v3 `media_cards.js` renders a native `<select data-f="...">` instead of `VS.select`. (All IA v3 pages use `VS.select`.)
4. **R6 / R12 mobile & focus gaps (`VERIFIED`):**
   - `playwright_render.py` and `playwright_package.py` only test at `1440` px, leaving `1100` and `1920` responsive layouts unverified for Steps 7 and 8.
   - `playwright_subtitles.py:357` allows `document.activeElement.tagName === 'BODY'` to pass its R12 focus-ring check.

---

## 6. Playwright & Shot Harness Issues (`studio-app/tests/playwright_*.py`, `shots_*.py`)

### 6.1 Environment & Harness Hazards
1. **Hardcoded Chromium binary (`VERIFIED` — `35 / 35` files):**
   Every `playwright_*.py` (32) and `shots_*.py` (3) file hardcodes `executable_path="/opt/pw-browsers/chromium"` and `args=["--no-sandbox"]`, failing on any machine without that exact binary path.
2. **Hardcoded ports & parallel-run collisions (`VERIFIED`):**
   Suites use `24` distinct default ports (`26` including `playwright_shell3.py` secondary ports `7882`, `7883`), with **6 port-collision groups** across 17 files:
   - `7893`: `playwright_inspector.py`, `playwright_media.py`
   - `7895`: `playwright_fix.py`, `playwright_home.py`, `shots_inspector.py`
   - `7897`: `playwright_home_features.py`, `playwright_library_settings.py`, `playwright_qol.py`, `playwright_storage.py`
   - `7898`: `playwright_qol_import.py`, `playwright_ui_a.py`
   - `7930`: `playwright_scenes.py`, `playwright_subtitles.py`, `playwright_voices.py`, `shots_v324.py`
   - `7940`: `playwright_card.py`, `playwright_script_step.py`
3. **`2,419` `time.sleep(` calls (`VERIFIED`):**
   `2,362` `time.sleep(` calls across the `32` `playwright_*.py` files plus `57` across the `3` `shots_*.py` files (`2,419` total), driving timing flakes instead of deterministic DOM/network waits.
4. **Writing into git-tracked `studio-app/design_shots/` (`VERIFIED`):**
   `studio-app/design_shots/` contains **`763` git-tracked files** (`git ls-files studio-app/design_shots | wc -l`). Eight scripts (`playwright_home.py:10`, `playwright_inspector.py:10`, `playwright_library_settings.py:11`, `playwright_script_step.py:14`, `playwright_shell3.py:17`, `playwright_storage.py:14`, `shots_inspector.py:7`, `shots_v324.py:87`) default their screenshot output directory into `studio-app/design_shots/<version>/`, dirtying tracked repo files whenever run without an explicit `OUTDIR` argument.

### 6.2 Critical Broken / Tautological Assertions (`VERIFIED`)
1. **`playwright_shell3.py:452` (R19 / 401 session-expiry check commented out):**
   An inline `#` comment (`# Gradio logs its own 401 noise...; check(...)`) swallows both `check("health ok but the session is gone (401)...", ...)` and `ctx.close()` on the same line. Also has duplicate `ctx.close()` at `L354, L356`.
2. **`playwright_library_settings2.py:28-29, 129, 132-139`:**
   Collects `pageerror` and console errors into `errors`, but `sys.exit(1 if bad else 0)` never checks `errors`; `L129` passes if `#bk-go` is missing (`bk is None`); `L132-136` claims to check `"contact"` in the DOM while its loop tuple omits `("settings", "contact")`.
3. **`playwright_scenes.py:138, 219, 257, 258, 262`:**
   `L257` hardcodes `True` for R2; `L258` appends `and True`; `L262` disables R7 with `or True`; `L219` appends `and True`; `L138` has an unparenthesized `A and B or C` precedence bug.
4. **`playwright_card.py:190, 202, 234, 278, 309, 324`:**
   `L190, L202, L324` hardcode `True`; `L234` computes `diff = pixel_diff(...)` then passes `True`; `L278` checks `typeof Studio.cardEditor.isOpen === 'function'` instead of `beforeunload`; `L309` uses `.count() >= 0`.
5. **`playwright_diagram.py:1-2, 150, 166, 283, 293`:**
   `L150, L293` hardcode `True`; `L166` uses `or True`; `L283` mislabels R18 as `R11`; `L1-2` copy-paste `playwright_card` docstring.
6. **`playwright_gif.py:322, 430, 434`:**
   `L322` has an impossible predicate (`r.media_mode == "loop" and r.beat == 1 ... if r.beat == 4`), always `True`; `L430` mislabels R18 as `R11`; `L434` mislabels R5 `(i)` docs check as `R9`.
7. **`playwright_look.py:160, 185, 278, 320`:**
   `L160, L278` hardcode `True`; `L185` uses `or True`; `L320` bypasses R10 when `#lp-flow` is hidden.
8. **`playwright_storage.py:120, 196-197, 223`:**
   `L196` hardcodes `True` for Settings Storage `(i)` docs while `L197` initializes `bad = []` without ever looping; `L223` uses `or True`; `L120` uses `else True`.
9. **`playwright_subtitles.py:76, 239, 265, 306, 357`:**
   `L76` uses `or True`; `L239` uses `else True` if `subtitle_words.json` is absent; `L265` hardcodes `True`; `L306` has `A and B or C` precedence; `L357` allows `BODY` with no focus ring.
10. **`playwright_styles.py:168, 284` & `playwright_review.py:201, 321, 377`:**
    `playwright_styles.py:168` (`A and B or A`) makes the detail-panel assertion dead; `L284` hardcodes `True` (real check at `L298`). `playwright_review.py:201` only checks `transformOrigin` exists (no centre math); `L321, L377` use `else True`.

### 6.3 Coverage Gaps & Reported Runtime Flakes
- **Minimal Step 7 & 8 suites (`VERIFIED`):** `playwright_render.py` (145 L) and `playwright_package.py` (98 L) only test at `1440` px and omit R1–R9, R11–R12, R18, and R20.
- **Undocumented `R21` (`VERIFIED`):** Placeholder-copy ban is enforced in `playwright_scenes.py` and `playwright_shell4.py` (`R21`), but `design/ia_v3/RULES.md` only defines `R1`–`R20`.
- **Reported runtime failures & flakes (`REPORTED` — `P1-04.md:152,218,220`, `P1-06.md:255-258`):**
  - `playwright_shell4.py` reportedly failed on Colab CPU (`getComputedStyle(null)` on `.sp-arc` inside `#vs-splash` on slow load — not fixed).
  - Flakes reported in `playwright_review` (3/5 runs), `playwright_script_step` (2000-para 50 ms budget hitting 57–65 ms), `playwright_voice` (headless listen-through `"could not be played"`), `playwright_gif`, `playwright_home`, `playwright_scenes2` (`"Studio is not defined"`).
